"""CTC span score over the common window W and the digit-leak detector (0001 §5.3-§7; 0010).

Each full candidate transcript is encoded into edge's SentencePiece pieces and
force-aligned on the clip's emissions. W is the union, over the main pair, of the
frames of every piece that overlaps the span's characters (0010 decision 9 (a));
both readings are scored on the same frames and variants never widen W. A span
piece that also covers a character outside the span is flagged `piece_cross`.
The digit-leak detector reads the digit pieces (`digit_leak_pieces`, decision 10).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import torch

from masked_asr_alignment.align.ctc import TooFewFrames, char_frame_ranges, force_align, sentence_ctc_loss
from masked_asr_alignment.align.pieces import piece_cross, span_pieces
from masked_asr_alignment.align.window import candidate_window, common_window
from masked_asr_alignment.constants import EDGE_BLANK_ID, EDGE_DIGIT_PIECE_IDS
from masked_asr_alignment.numbers.candidates import Candidate

__all__ = ["CandidateScore", "window_stats", "score_span_edge", "digit_leak_pieces"]

DIGIT = "digit"
CARDINAL = "cardinal"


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
    n_pieces: int | None = None  # span pieces of this candidate (pieces overlapping its span characters)
    per_piece: float | None = None  # sum_logprob / n_pieces (sensitivity check)
    piece_cross: bool = False  # a span piece also covers a non-space character outside the span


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


Encoding = tuple[Sequence[int], Sequence[tuple[int, int]]]  # (piece ids, character offsets), from align.pieces


def score_span_edge(
    log_probs: torch.Tensor,
    candidates: Sequence[Candidate],
    encodings: Sequence[Encoding],
    blank: int = EDGE_BLANK_ID,
) -> list[CandidateScore]:
    """Score every candidate of one span on edge's emissions, on the main pair's piece window W.

    `encodings[i]` is `align.pieces.encode_target(candidates[i].text)`. Each full
    candidate is force-aligned on its pieces; its own window runs from the frame
    after the last left-context piece to the frame before the first right-context
    piece, where the span pieces are those overlapping the span characters
    (0010 decision 9 (a)). W is the union of the two mains' windows; every
    candidate is scored on W and a variant never widens it.

    Raises ValueError unless there is exactly one main "digit" and one main
    "cardinal", and TooFewFrames if a main candidate does not fit in the frames
    (the driver excludes the span, decision 7). A variant that does not fit is
    left out of the result (clarification 9). Returns the scores in the order of
    `candidates`, without left-out variants.
    """
    i_digit, i_cardinal = _main_pair(candidates)
    if len(encodings) != len(candidates):
        raise ValueError(f"{len(candidates)} candidates but {len(encodings)} encodings")
    for c, (ids, offs) in zip(candidates, encodings):
        if not 0 <= c.span_start < c.span_end <= len(c.text):
            raise ValueError(f"{c.reading}: bad span [{c.span_start}, {c.span_end}) in a text of {len(c.text)}")
        if len(ids) != len(offs):
            raise ValueError(f"{c.reading}: {len(ids)} pieces but {len(offs)} offsets")
    lp = _cpu(log_probs)
    t_len = lp.shape[0]
    aligned: dict[int, tuple] = {}
    for i in (i_digit, i_cardinal):  # the mains first: TooFewFrames stops the span before any variant
        aligned[i] = _align_pieces(lp, candidates[i], encodings[i], blank, t_len)
    for i, c in enumerate(candidates):
        if i in aligned:
            continue
        try:
            aligned[i] = _align_pieces(lp, c, encodings[i], blank, t_len)
        except TooFewFrames:
            continue  # a variant that does not fit is skipped; the driver counts it
    w = common_window(aligned[i_digit][1], aligned[i_cardinal][1])
    out = []
    for i, c in enumerate(candidates):
        if i not in aligned:
            continue
        path, _own, sent, n_pieces, crossed = aligned[i]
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
                n_pieces=n_pieces,
                per_piece=total / n_pieces,
                piece_cross=crossed,
            )
        )
    return out


def _align_pieces(lp: torch.Tensor, c: Candidate, encoding: Encoding, blank: int, t_len: int) -> tuple:
    ids, offs = [int(i) for i in encoding[0]], list(encoding[1])
    path = force_align(lp, ids, blank=blank)
    ranges = char_frame_ranges(path, len(ids), blank=blank)
    i0, i1 = span_pieces(offs, c.span_start, c.span_end)
    own = candidate_window(ranges, i0, i1, t_len)
    crossed = piece_cross(offs, c.text, c.span_start, c.span_end)
    return path, own, sentence_ctc_loss(lp, ids, blank=blank), i1 - i0, crossed


def digit_leak_pieces(
    log_probs: torch.Tensor,
    window: tuple[int, int],
    *,
    threshold: float,
    digit_ids: Sequence[int] = EDGE_DIGIT_PIECE_IDS,
) -> tuple[float, bool]:
    """(max posterior of any digit piece over the frames of W, flagged = max > threshold).

    Uses the unconstrained emissions (0010 decision 10). The threshold has no
    default: edge's value is fixed on TTS + TVSpeech (decision 11).
    """
    lp = _cpu(log_probs)
    start, end = int(window[0]), int(window[1])
    if not 0 <= start < end <= lp.shape[0]:
        raise ValueError(f"window ({start}, {end}) is empty or outside the {lp.shape[0]} frames")
    ids = [int(i) for i in digit_ids]
    if not ids:
        raise ValueError("no digit ids")
    p = float(lp[start:end][:, ids].exp().max().item())
    return p, p > threshold
