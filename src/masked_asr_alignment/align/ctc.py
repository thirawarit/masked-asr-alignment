"""Forced alignment and the sentence-level CTC loss, 0001 §5.1-5.2 and §6.

`forced_align` is not implemented on MPS, so log-probs are always moved to the
CPU here, whatever device produced them (§5.1).
"""

from __future__ import annotations

from typing import Sequence

import torch
import torch.nn.functional as F
import torchaudio.functional as AF

__all__ = ["TooFewFrames", "force_align", "char_frame_ranges", "sentence_ctc_loss", "ctc_greedy_ids"]


class TooFewFrames(ValueError):
    """The target needs more frames than the clip has (targets + repeats > T).

    Such a candidate is skipped and logged, never forced (0010 decision 7).
    """


def _check(log_probs: torch.Tensor, target_ids: Sequence[int], blank: int) -> tuple[torch.Tensor, list[int]]:
    if log_probs.ndim != 2:
        raise ValueError(f"log_probs must be (T, V), got shape {tuple(log_probs.shape)}")
    t_len, v = log_probs.shape
    ids = [int(i) for i in target_ids]
    if not ids:
        raise ValueError("empty target")
    if any(i == blank for i in ids):
        raise ValueError("target contains the blank id")
    if any(i < 0 or i >= v for i in ids):
        raise ValueError(f"target id outside the vocabulary of size {v}")
    repeats = sum(1 for a, b in zip(ids, ids[1:]) if a == b)
    if len(ids) + repeats > t_len:
        raise TooFewFrames(f"target of {len(ids)} labels ({repeats} repeats) does not fit in {t_len} frames")
    return log_probs.detach().to(device="cpu", dtype=torch.float32).contiguous(), ids


def force_align(log_probs: torch.Tensor, target_ids: Sequence[int], blank: int = 0) -> list[int]:
    """Best CTC path for the full target: one label per frame (length T).

    `log_probs` is (T, V) log-softmax on any device; alignment runs on the CPU with
    `torchaudio.functional.forced_align`.
    """
    lp, ids = _check(log_probs, target_ids, blank)
    targets = torch.tensor([ids], dtype=torch.int32)
    path, _ = AF.forced_align(lp.unsqueeze(0), targets, blank=blank)
    return [int(x) for x in path[0].tolist()]


def char_frame_ranges(path: Sequence[int], n_chars: int, blank: int = 0) -> list[tuple[int, int]]:
    """Half-open frame range [start, end) of each target character in a CTC path.

    A new character starts at a non-blank frame whose label differs from the
    previous frame's, or that follows a blank (so "a - a" is two characters).
    Raises ValueError if the path does not hold exactly `n_chars` characters.
    """
    ranges: list[tuple[int, int]] = []
    prev = blank
    for t, label in enumerate(path):
        label = int(label)
        if label != blank:
            if label != prev:
                ranges.append((t, t + 1))
            else:
                ranges[-1] = (ranges[-1][0], t + 1)
        prev = label
    if len(ranges) != n_chars:
        raise ValueError(f"path has {len(ranges)} characters, expected {n_chars}")
    return ranges


def sentence_ctc_loss(log_probs: torch.Tensor, target_ids: Sequence[int], blank: int = 0) -> float:
    """All-paths CTC negative log-likelihood of the full transcript over all T frames.

    Summed, not divided by the target length or by T (0001 §6). Computed in
    float64 on the CPU.
    """
    lp, ids = _check(log_probs, target_ids, blank)
    t_len = lp.shape[0]
    loss = F.ctc_loss(
        lp.to(torch.float64).unsqueeze(1),  # (T, N=1, V)
        torch.tensor([ids], dtype=torch.long),
        input_lengths=torch.tensor([t_len], dtype=torch.long),
        target_lengths=torch.tensor([len(ids)], dtype=torch.long),
        blank=blank,
        reduction="sum",
        zero_infinity=False,
    )
    return float(loss.item())


def ctc_greedy_ids(log_probs: torch.Tensor, blank: int) -> list[int]:
    """Greedy CTC decode: the argmax label of each frame, repeats collapsed, blanks dropped.

    A blank between two equal labels keeps both (0010 decision 6, the loader check).
    """
    if log_probs.ndim != 2:
        raise ValueError(f"log_probs must be (T, V), got shape {tuple(log_probs.shape)}")
    best = log_probs.detach().to("cpu").argmax(dim=-1).tolist()
    out: list[int] = []
    prev = None
    for label in best:
        if label != prev and label != blank:
            out.append(int(label))
        prev = label
    return out
