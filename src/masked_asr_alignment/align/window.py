"""The common span window W, 0001 §5.1 and §5.3-5.4 (0002 clarification 5).

Edge frames are 80 ms (0010 decision 7). W runs from the first frame after the
last left-context piece to the last frame before the first right-context piece,
and is the union
over the two main candidates, so both are scored on the same frames. Blank
frames inside W (including the boundary blanks) belong to W. With no right context
W ends at the clip's last frame.
"""

from __future__ import annotations

from typing import Sequence

from masked_asr_alignment.constants import (
    EDGE_FRAME_SECONDS,
    EDGE_HOP_LENGTH,
    EDGE_SAMPLE_RATE,
    EDGE_SUBSAMPLING,
    MAX_CLIP_SECONDS,
)

__all__ = ["candidate_window", "common_window", "frames_to_seconds", "edge_n_frames"]


def candidate_window(
    char_ranges: Sequence[tuple[int, int]], span_start: int, span_end: int, n_frames: int
) -> tuple[int, int]:
    """One candidate's window [start, end) for the span characters [span_start, span_end).

    start = one past the last frame of character span_start - 1 (0 with no left
    context); end = the first frame of character span_end (`n_frames` with no
    right context). `n_frames` counts the clip's real frames only.
    """
    n_chars = len(char_ranges)
    if not 0 <= span_start < span_end <= n_chars:
        raise ValueError(f"span [{span_start}, {span_end}) is not a non-empty range of {n_chars} characters")
    if n_chars and char_ranges[-1][1] > n_frames:
        raise ValueError(f"character frames reach {char_ranges[-1][1]}, beyond the clip's {n_frames} frames")
    start = char_ranges[span_start - 1][1] if span_start > 0 else 0
    end = char_ranges[span_end][0] if span_end < n_chars else n_frames
    if not 0 <= start < end <= n_frames:
        raise ValueError(f"empty or out-of-clip window ({start}, {end}) for {n_frames} frames")
    return start, end


def common_window(*windows: tuple[int, int]) -> tuple[int, int]:
    """Union of the candidates' windows: (min start, max end)."""
    if not windows:
        raise ValueError("no windows")
    return min(w[0] for w in windows), max(w[1] for w in windows)


def frames_to_seconds(window: tuple[int, int], frame_seconds: float = EDGE_FRAME_SECONDS) -> tuple[float, float]:
    """[start, end) in frames -> seconds; edge's 80 ms frames by default."""
    start, end = window
    return round(start * frame_seconds, 6), round(end * frame_seconds, 6)


def edge_n_frames(n_samples: int) -> int:
    """Number of edge encoder frames (80 ms) for a 16 kHz clip of `n_samples` samples.

    Centered STFT: n // 160 + 1 mel frames; then three stride-2 convolutions with
    kernel 3 and padding 1 (dw_striding, 8x): L -> (L - 1) // 2 + 1, three times
    (0010 decision 7; clarification 8 (c)). 1 s -> 13 frames, 30 s -> 376.
    Raises ValueError for an empty clip and for clips over MAX_CLIP_SECONDS.
    """
    n = int(n_samples)
    if n <= 0:
        raise ValueError(f"no frames for a clip of {n_samples} samples")
    if n > round(MAX_CLIP_SECONDS * EDGE_SAMPLE_RATE):
        raise ValueError(f"clip of {n / EDGE_SAMPLE_RATE:.4f} s is longer than {MAX_CLIP_SECONDS} s")
    length = n // EDGE_HOP_LENGTH + 1
    for _ in range(EDGE_SUBSAMPLING.bit_length() - 1):
        length = (length - 1) // 2 + 1
    return length
