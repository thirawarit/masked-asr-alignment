"""Span scores and the digit-leak detector, 0001 §5.3-§7 (owner: alignment-engineer).

All emissions are small hand-built log-prob tensors; no model is needed.

Interface (docs/quality/catalog.md):
    masked_asr_alignment.scoring.span_score.window_stats(
        log_probs: Tensor, path: Sequence[int], window: tuple[int, int], blank: int = 0
    ) -> tuple[float, int, int]
        (sum over t in W of log_probs[t, path[t]], number of frames in W, number of blank frames in W)
    @dataclass(frozen=True) class CandidateScore:
        reading: str; main: bool; window: tuple[int, int]
        sum_logprob: float; n_frames: int; n_blank: int; n_chars: int
        span_score: float     # sum_logprob / n_frames  (main measure)
        per_char: float       # sum_logprob / n_chars   (sensitivity check)
        sentence_loss: float  # full-transcript all-paths CTC loss
        # decoder fields (0002), None until attach_decoder() fills them:
        dec_span_ce: float | None = None; dec_n_tokens: int | None = None
        dec_mean_ce: float | None = None; dec_sentence_ce: float | None = None
        dec_prior_subtracted: float | None = None; bpe_cross: bool = False
    score_span(log_probs: Tensor, candidates: Sequence[Candidate], symbols: Sequence[str], blank: int = 0)
        -> list[CandidateScore]   # same order as `candidates`
        Aligns every candidate, computes W as the union of the two main
        candidates' windows, and scores every candidate on that W. Raises
        ValueError unless there is exactly one main "digit" and one main
        "cardinal"; raises VocabError for an out-of-vocabulary target.
    digit_leak(log_probs: Tensor, window: tuple[int, int], symbols: Sequence[str],
               threshold: float = constants.LEAK_THRESHOLD) -> tuple[float, bool]
        Max posterior of any digit symbol over the frames of W; flagged if > threshold.
"""

from __future__ import annotations

import math

import pytest
import torch

from _helpers import (
    BLANK,
    TINY_SYMBOLS,
    VOCAB_SYMBOLS,
    ids,
    log_probs_from_probs,
    mod,
    peaked_log_probs,
)

LOG09 = math.log(0.9)
REST = 0.1 / (len(TINY_SYMBOLS) - 1)


def sc():
    return mod("scoring.span_score")


def cand(reading: str, text: str, span_start: int, span_end: int, main: bool = True):
    Candidate = mod("numbers.candidates").Candidate
    return Candidate(reading=reading, main=main, text=text, span_start=span_start, span_end=span_end)


def pair():
    # left context "ab", right context "e"; digit span "cd", cardinal span "d"
    return [cand("digit", "abcde", 2, 4), cand("cardinal", "abde", 2, 3)]


def by_reading(scores):
    return {s.reading: s for s in scores}


def peaked_row(symbol_probs: dict[str, float]) -> list[float]:
    rest_mass = 1.0 - sum(symbol_probs.values())
    others = [s for s in TINY_SYMBOLS if s not in symbol_probs]
    row = []
    for s in TINY_SYMBOLS:
        row.append(symbol_probs.get(s, rest_mass / len(others)))
    return row


def peak(s: str) -> list[float]:
    return peaked_row({"<blank>" if s == "-" else s: 0.9})


# ---- window_stats: the mask -----------------------------------------------------
def test_window_stats_hand_computed():
    # SCO-01
    lp = peaked_log_probs(["a", "a", "b", "-", "c", "d", "d", "-", "e", "-"])
    path = ids("aab") + [BLANK] + ids("cdd") + [BLANK] + ids("e") + [BLANK]
    total, n_frames, n_blank = sc().window_stats(lp, path, (3, 8))
    assert total == pytest.approx(5 * LOG09, abs=1e-5)
    assert n_frames == 5
    assert n_blank == 2


def test_window_stats_ignores_frames_outside_w():
    # SCO-02: the mask keeps only span frames
    lp = peaked_log_probs(["a", "a", "b", "-", "c", "d", "d", "-", "e", "-"])
    path = ids("aab") + [BLANK] + ids("cdd") + [BLANK] + ids("e") + [BLANK]
    base = sc().window_stats(lp, path, (3, 8))[0]
    lp2 = lp.clone()
    for t in (0, 1, 2, 8, 9):
        lp2[t] = torch.log_softmax(torch.randn(lp.shape[1], generator=torch.Generator().manual_seed(t)), 0)
    assert sc().window_stats(lp2, path, (3, 8))[0] == pytest.approx(base, abs=1e-6)
    lp3 = lp.clone()
    lp3[5] = torch.log_softmax(torch.zeros(lp.shape[1]), 0)
    assert sc().window_stats(lp3, path, (3, 8))[0] != pytest.approx(base, abs=1e-6)


def test_mean_score_has_no_length_advantage_from_padding():
    # SCO-03: padding W with frames of identical score leaves the per-frame mean
    # unchanged, while the sum changes
    short_frames = ["a", "b", "-", "d", "d", "-", "e"]
    long_frames = ["a", "b", "-", "d", "d", "d", "d", "d", "d", "-", "e"]
    s = sc()
    out = []
    for frames in (short_frames, long_frames):
        lp = peaked_log_probs(frames)
        path = [BLANK if f == "-" else ids(f)[0] for f in frames]
        total, n, _ = s.window_stats(lp, path, (2, len(frames) - 1))
        out.append((total, n))
    (t1, n1), (t2, n2) = out
    assert n2 == n1 + 4
    assert t1 / n1 == pytest.approx(t2 / n2, abs=1e-6)
    assert t1 != pytest.approx(t2, abs=1e-3)


# ---- score_span ---------------------------------------------------------------------
# ---- digit_leak (§7) -------------------------------------------------------------
def leak_rows(inside: dict[str, float], outside: dict[str, float] | None = None):
    rows = [peak("a"), peak("b"), peaked_row(inside), peak("-"), peak("e")]
    if outside is not None:
        rows[0] = peaked_row(outside)
    return log_probs_from_probs(rows)


