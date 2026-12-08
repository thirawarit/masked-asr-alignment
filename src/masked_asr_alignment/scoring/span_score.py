"""CTC span score over the common window W and the digit-leak detector, 0001 §5.3-§7.

Each full candidate transcript is force-aligned on the clip's emissions. W is
the union of the two main candidates' windows (`align.window`), so both are
scored on the same frames; variants are scored on the main pair's W and never
widen it (0002 clarification 5). Per candidate, the raw values of §6 are kept:
the best-path log-prob summed over W, the frames, blank frames and span
characters, and the full-sentence all-paths CTC loss.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import torch

from masked_asr_alignment.align.ctc import char_frame_ranges, force_align, sentence_ctc_loss
from masked_asr_alignment.align.vocab import encode_target
from masked_asr_alignment.align.window import candidate_window, common_window
from masked_asr_alignment.constants import LEAK_THRESHOLD
from masked_asr_alignment.numbers.candidates import Candidate

__all__ = ["CandidateScore", "window_stats", "score_span", "digit_leak"]

DIGIT = "digit"
CARDINAL = "cardinal"
DIGIT_SYMBOLS = tuple("0123456789")


@dataclass(frozen=True)
class CandidateScore:
    """One candidate's scores (one record per clip x span x candidate)."""

    reading: str
    main: bool
    window: tuple[int, int]  # W in frames, [start, end)
    sum_logprob: float  # best-path log-prob summed over W
    n_frames: int  # frames in W
    n_blank: int  # blank frames of this candidate's path inside W
    n_chars: int  # span characters of this candidate
    span_score: float  # sum_logprob / n_frames (main measure)
    per_char: float  # sum_logprob / n_chars (sensitivity check)
    sentence_loss: float  # full-transcript all-paths CTC loss (cross-check)
    # Decoder fields (0002), filled by scoring.decoder_score.attach_decoder.
    dec_span_ce: float | None = None
    dec_n_tokens: int | None = None
    dec_mean_ce: float | None = None
    dec_sentence_ce: float | None = None
    dec_prior_subtracted: float | None = None
    bpe_cross: bool = False


def _cpu(log_probs: torch.Tensor) -> torch.Tensor:
    if log_probs.ndim != 2:
        raise ValueError(f"log_probs must be (T, V), got shape {tuple(log_probs.shape)}")
    return log_probs.detach().to(device="cpu", dtype=torch.float32)


def window_stats(
    log_probs: torch.Tensor, path: Sequence[int], window: tuple[int, int], blank: int = 0
) -> tuple[float, int, int]:
    """(sum over t in W of log_probs[t, path[t]], frames in W, blank frames in W).

    Only the frames of W count; every other frame is masked out.
    """
    lp = _cpu(log_probs)
    t_len = lp.shape[0]
    if len(path) != t_len:
        raise ValueError(f"path has {len(path)} frames, log_probs has {t_len}")
    start, end = int(window[0]), int(window[1])
    if not 0 <= start < end <= t_len:
        raise ValueError(f"window ({start}, {end}) is empty or outside the {t_len} frames")
    labels = torch.tensor([int(p) for p in path[start:end]], dtype=torch.long)
    frames = torch.arange(start, end)
    total = float(lp[frames, labels].to(torch.float64).sum().item())
    n_blank = int((labels == blank).sum().item())
    return total, end - start, n_blank


def _main_pair(candidates: Sequence[Candidate]) -> tuple[int, int]:
    mains = [i for i, c in enumerate(candidates) if c.main]
    digits = [i for i in mains if candidates[i].reading == DIGIT]
    cardinals = [i for i in mains if candidates[i].reading == CARDINAL]
    if len(digits) != 1 or len(cardinals) != 1 or len(mains) != 2:
        raise ValueError(
            "need exactly one main 'digit' and one main 'cardinal' candidate, got main readings "
            f"{[candidates[i].reading for i in mains]}"
        )
    return digits[0], cardinals[0]


def score_span(
    log_probs: torch.Tensor, candidates: Sequence[Candidate], symbols: Sequence[str], blank: int = 0
) -> list[CandidateScore]:
    """Score every candidate of one span on the main pair's common window W.

    `log_probs` are the clip's (T_clip, V) emissions, computed once and shared by
    all candidates. Returns the scores in the order of `candidates`. Raises
    ValueError unless there is exactly one main "digit" and one main "cardinal";
    raises VocabError for an out-of-vocabulary target, before anything is aligned.
    """
    i_digit, i_cardinal = _main_pair(candidates)
    for c in candidates:
        if not 0 <= c.span_start < c.span_end <= len(c.text):
            raise ValueError(f"{c.reading}: bad span [{c.span_start}, {c.span_end}) in a text of {len(c.text)}")
    targets = [encode_target(c.text, symbols) for c in candidates]  # VocabError before aligning
    lp = _cpu(log_probs)
    t_len = lp.shape[0]
    aligned = []
    for c, ids in zip(candidates, targets):
        path = force_align(lp, ids, blank=blank)
        ranges = char_frame_ranges(path, len(ids), blank=blank)
        own = candidate_window(ranges, c.span_start, c.span_end, t_len)
        aligned.append((path, own, sentence_ctc_loss(lp, ids, blank=blank)))
    w = common_window(aligned[i_digit][1], aligned[i_cardinal][1])
    out = []
    for c, (path, _own, sent) in zip(candidates, aligned):
        total, n_frames, n_blank = window_stats(lp, path, w, blank=blank)
        n_chars = c.span_end - c.span_start
        out.append(
            CandidateScore(
                reading=c.reading,
                main=c.main,
                window=w,
                sum_logprob=total,
                n_frames=n_frames,
                n_blank=n_blank,
                n_chars=n_chars,
                span_score=total / n_frames,
                per_char=total / n_chars,
                sentence_loss=sent,
            )
        )
    return out


def digit_leak(
    log_probs: torch.Tensor,
    window: tuple[int, int],
    symbols: Sequence[str],
    threshold: float = LEAK_THRESHOLD,
) -> tuple[float, bool]:
    """(max posterior of any digit symbol over the frames of W, flagged).

    Uses the unconstrained emissions; digits are found by symbol ("0"-"9"), not
    by index. Flagged if the maximum is above `threshold` (0001 §7).
    """
    lp = _cpu(log_probs)
    start, end = int(window[0]), int(window[1])
    if not 0 <= start < end <= lp.shape[0]:
        raise ValueError(f"window ({start}, {end}) is empty or outside the {lp.shape[0]} frames")
    digit_ids = [i for i, s in enumerate(symbols) if s in DIGIT_SYMBOLS]
    if not digit_ids:
        return 0.0, False
    p = float(lp[start:end][:, digit_ids].exp().max().item())
    return p, p > threshold
