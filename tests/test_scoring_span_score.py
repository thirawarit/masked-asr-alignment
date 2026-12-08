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
def test_spoken_reading_wins_on_synthetic_emissions():
    # SCO-04: emissions "spoken" with the cardinal span "d"; the digit candidate
    # must squeeze an extra "c" into W and pays exactly one low-probability frame.
    lp = peaked_log_probs(["a", "a", "b", "-", "d", "d", "d", "-", "e", "-"])
    r = by_reading(sc().score_span(lp, pair(), TINY_SYMBOLS))
    d, c = r["digit"], r["cardinal"]
    assert d.window == c.window == (3, 8)
    assert d.n_frames == c.n_frames == 5
    assert c.sum_logprob == pytest.approx(5 * LOG09, abs=1e-4)
    assert c.span_score == pytest.approx(LOG09, abs=1e-5)
    assert d.sum_logprob == pytest.approx(4 * LOG09 + math.log(REST), abs=1e-4)
    assert d.span_score == pytest.approx(d.sum_logprob / 5, abs=1e-6)
    assert c.span_score > d.span_score
    assert c.n_blank == 2
    assert d.n_chars == 2 and c.n_chars == 1
    assert c.per_char == pytest.approx(c.sum_logprob / 1, abs=1e-6)
    assert d.per_char == pytest.approx(d.sum_logprob / 2, abs=1e-6)


def test_both_candidates_scored_on_identical_frames_when_their_own_windows_differ():
    # SCO-05: per-candidate windows are (2, 5) for digit and (3, 5) for cardinal;
    # both must be scored on the union (2, 5) (§5.3, the [47,73) vs [47,69) fix)
    rows = [
        peak("a"),
        peak("b"),
        peaked_row({"c": 0.5, "b": 0.3}),
        peak("d"),
        peak("-"),
        peak("e"),
    ]
    lp = log_probs_from_probs(rows)
    r = by_reading(sc().score_span(lp, pair(), TINY_SYMBOLS))
    d, c = r["digit"], r["cardinal"]
    assert d.window == c.window == (2, 5)
    assert d.n_frames == c.n_frames == 3
    assert d.sum_logprob == pytest.approx(math.log(0.5) + 2 * LOG09, abs=1e-4)
    assert c.sum_logprob == pytest.approx(math.log(0.3) + 2 * LOG09, abs=1e-4)
    assert d.span_score == pytest.approx(d.sum_logprob / 3, abs=1e-6)
    assert c.span_score == pytest.approx(c.sum_logprob / 3, abs=1e-6)


def test_score_span_mean_is_padding_invariant_end_to_end():
    # SCO-06: lengthening the spoken span with identical frames does not change
    # the spoken candidate's main score
    short = peaked_log_probs(["a", "b", "-", "d", "-", "e"])
    long = peaked_log_probs(["a", "b", "-", "d", "d", "d", "d", "-", "e"])
    s = sc()
    c_short = by_reading(s.score_span(short, pair(), TINY_SYMBOLS))["cardinal"]
    c_long = by_reading(s.score_span(long, pair(), TINY_SYMBOLS))["cardinal"]
    assert c_short.span_score == pytest.approx(c_long.span_score, abs=1e-5)
    assert c_long.n_frames == c_short.n_frames + 3


def test_window_stays_inside_the_clip():
    # SCO-07: span frames stay inside the clip; window ordered
    lp = peaked_log_probs(["a", "a", "b", "-", "d", "d", "d", "-", "e", "-"])
    for s in sc().score_span(lp, pair(), TINY_SYMBOLS):
        start, end = s.window
        assert 0 <= start < end <= lp.shape[0]
        assert s.n_frames == end - start
        assert 0 <= s.n_blank <= s.n_frames


def test_span_at_end_of_transcript_window_reaches_last_clip_frame():
    # SCO-08: no right context -> W ends at the clip's last frame, not beyond
    lp = peaked_log_probs(["a", "b", "-", "d", "d", "-"])
    cands = [cand("digit", "abcd", 2, 4), cand("cardinal", "abd", 2, 3)]
    for s in sc().score_span(lp, cands, TINY_SYMBOLS):
        assert s.window == (2, 6)


def test_sentence_loss_matches_full_transcript_ctc():
    # SCO-09
    lp = peaked_log_probs(["a", "a", "b", "-", "d", "d", "d", "-", "e", "-"])
    ctc = mod("align.ctc")
    r = by_reading(sc().score_span(lp, pair(), TINY_SYMBOLS))
    assert r["digit"].sentence_loss == pytest.approx(ctc.sentence_ctc_loss(lp, ids("abcde")), abs=1e-4)
    assert r["cardinal"].sentence_loss == pytest.approx(ctc.sentence_ctc_loss(lp, ids("abde")), abs=1e-4)
    assert r["cardinal"].sentence_loss < r["digit"].sentence_loss


def test_variants_are_scored_too():
    # SCO-10: variants are generated and scored (§4); they come back with main=False
    lp = peaked_log_probs(["a", "a", "b", "-", "d", "d", "d", "-", "e", "-"])
    cands = pair() + [cand("cardinal_variant", "abdde", 2, 4, main=False)]
    scores = sc().score_span(lp, cands, TINY_SYMBOLS)
    assert [s.reading for s in scores] == ["digit", "cardinal", "cardinal_variant"]
    assert scores[2].main is False
    assert scores[0].main and scores[1].main


def test_variants_are_scored_on_the_main_pairs_window():
    # SCO-18 (0002 clarification 5): a variant's own window would be (3, 5) on
    # these emissions; it is scored on the main pair's W (2, 5) instead, and it
    # does not widen W.
    rows = [peak("a"), peak("b"), peaked_row({"c": 0.5, "b": 0.3}), peak("d"), peak("-"), peak("e")]
    lp = log_probs_from_probs(rows)
    variant = cand("cardinal_variant", "abde", 2, 3, main=False)
    scores = sc().score_span(lp, pair() + [variant], TINY_SYMBOLS)
    assert scores[2].window == scores[0].window == (2, 5)
    assert scores[2].n_frames == 3
    assert scores[2].sum_logprob == pytest.approx(math.log(0.3) + 2 * LOG09, abs=1e-4)


def test_variant_does_not_change_the_main_window():
    # SCO-19: adding a variant (here a longer span "ccd") leaves W as the main pair's
    lp = peaked_log_probs(["a", "a", "b", "-", "d", "d", "d", "-", "e", "-"])
    base = sc().score_span(lp, pair(), TINY_SYMBOLS)[0].window
    scores = sc().score_span(lp, pair() + [cand("digit_variant", "abccde", 2, 5, main=False)], TINY_SYMBOLS)
    assert all(s.window == base for s in scores)


@pytest.mark.parametrize(
    "specs",
    [
        [("digit", "abcde", 2, 4, True)],  # no cardinal
        [("digit", "abcde", 2, 4, True), ("digit", "abde", 2, 3, True)],  # two digits
        [("digit", "abcde", 2, 4, True), ("cardinal", "abde", 2, 3, False)],  # cardinal not main
    ],
)
def test_score_span_requires_exactly_one_main_digit_and_cardinal(specs):
    # SCO-11
    bad = [cand(r, t, s, e, main=mn) for r, t, s, e, mn in specs]
    lp = peaked_log_probs(["a", "a", "b", "-", "d", "d", "d", "-", "e", "-"])
    with pytest.raises(ValueError):
        sc().score_span(lp, bad, TINY_SYMBOLS)


def test_score_span_refuses_out_of_vocabulary_targets():
    # SCO-12: never align silently with a dropped character (§3.6)
    lp = peaked_log_probs(["a", "a", "b", "-", "d", "d", "d", "-", "e", "-"])
    cands = [cand("digit", "abcze", 2, 4), cand("cardinal", "abde", 2, 3)]
    with pytest.raises(mod("align.vocab").VocabError):
        sc().score_span(lp, cands, TINY_SYMBOLS)


# ---- digit_leak (§7) -------------------------------------------------------------
def leak_rows(inside: dict[str, float], outside: dict[str, float] | None = None):
    rows = [peak("a"), peak("b"), peaked_row(inside), peak("-"), peak("e")]
    if outside is not None:
        rows[0] = peaked_row(outside)
    return log_probs_from_probs(rows)


def test_digit_leak_flags_posterior_above_threshold():
    # SCO-13
    lp = leak_rows({"2": 0.6, "c": 0.3})
    p, flagged = sc().digit_leak(lp, (2, 4), TINY_SYMBOLS, threshold=0.5)
    assert p == pytest.approx(0.6, abs=1e-4)
    assert flagged is True


def test_digit_leak_not_flagged_below_threshold():
    # SCO-14
    lp = leak_rows({"5": 0.4, "c": 0.5})
    p, flagged = sc().digit_leak(lp, (2, 4), TINY_SYMBOLS, threshold=0.5)
    assert p == pytest.approx(0.4, abs=1e-4)
    assert flagged is False


def test_digit_leak_looks_only_at_frames_of_w():
    # SCO-15: a strong digit outside W does not flag the span
    lp = leak_rows({"c": 0.9}, outside={"2": 0.95})
    p, flagged = sc().digit_leak(lp, (2, 4), TINY_SYMBOLS, threshold=0.5)
    assert p < 0.5
    assert flagged is False


def test_digit_leak_default_threshold_is_the_spec_value():
    # SCO-16: default threshold = constants.LEAK_THRESHOLD = 0.5 (§7)
    s = sc()
    assert s.digit_leak(leak_rows({"2": 0.55, "c": 0.4}), (2, 4), TINY_SYMBOLS)[1] is True
    assert s.digit_leak(leak_rows({"2": 0.45, "c": 0.5}), (2, 4), TINY_SYMBOLS)[1] is False


def test_digit_leak_finds_digits_by_symbol_in_the_real_vocabulary():
    # SCO-17: digits are found by symbol ("0"-"9"), not by a hard-coded index
    v = len(VOCAB_SYMBOLS)
    probs = torch.full((4, v), 0.1 / (v - 1), dtype=torch.float64)
    probs[:, 0] = 0.9
    two = VOCAB_SYMBOLS.index("2")
    probs[2] = 0.3 / (v - 1)
    probs[2, two] = 0.7
    lp = probs.log().to(torch.float32)
    p, flagged = sc().digit_leak(lp, (1, 3), VOCAB_SYMBOLS, threshold=0.5)
    assert p == pytest.approx(0.7, abs=1e-4)
    assert flagged is True
