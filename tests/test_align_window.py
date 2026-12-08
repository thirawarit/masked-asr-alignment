"""Common span window W, 0001 §5.1 and §5.3-5.4 (owner: alignment-engineer).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.align.window.candidate_window(
        char_ranges: Sequence[tuple[int, int]], span_start: int, span_end: int, n_frames: int
    ) -> tuple[int, int]
        [start, end): start = one past the last frame of character span_start-1
        (0 if the span has no left context); end = first frame of character
        span_end (n_frames if no right context). n_frames counts the clip's
        real frames only, never the 30 s padding.
    common_window(*windows: tuple[int, int]) -> tuple[int, int]
        Union of the candidates' windows: (min start, max end).
    frames_to_seconds(window: tuple[int, int]) -> tuple[float, float]   # 20 ms frames
    n_clip_frames(duration_s: float) -> int                              # real frames of a clip
"""

from __future__ import annotations

import pytest

from _helpers import mod


def win():
    return mod("align.window")


# "ab|cd|e" with path a a b - c d d - e -   (span = characters 2..4)
RANGES_DIGIT = [(0, 2), (2, 3), (4, 5), (5, 7), (8, 9)]


def test_candidate_window_hand_computed():
    # WIN-01: from the frame after the last left-context char to the frame before
    # the first right-context char; boundary blanks (frames 3 and 7) are inside.
    assert win().candidate_window(RANGES_DIGIT, 2, 4, 10) == (3, 8)


def test_candidate_window_without_left_context_starts_at_clip_start():
    # WIN-02
    assert win().candidate_window([(1, 2), (3, 4), (5, 6)], 0, 1, 8) == (0, 3)


def test_candidate_window_without_right_context_ends_at_clip_end():
    # WIN-03: n_frames is the clip's own frame count, so W stays inside the clip
    assert win().candidate_window([(0, 1), (2, 3), (5, 6)], 2, 3, 8) == (3, 8)


def test_candidate_window_ignores_the_span_characters_own_frames():
    # WIN-04: moving span characters inside the gap does not move W
    a = win().candidate_window([(0, 2), (2, 3), (3, 4), (6, 7), (8, 9)], 2, 4, 10)
    b = win().candidate_window([(0, 2), (2, 3), (5, 6), (7, 8), (8, 9)], 2, 4, 10)
    assert a == b == (3, 8)


def test_common_window_is_the_union():
    # WIN-05: both candidates are scored on the same frames (§5.3)
    assert win().common_window((3, 8), (4, 9)) == (3, 9)
    assert win().common_window((47, 73), (47, 69)) == (47, 73)


def test_common_window_is_symmetric():
    # WIN-06
    w = win()
    assert w.common_window((3, 8), (4, 9)) == w.common_window((4, 9), (3, 8))


def test_frames_to_seconds_uses_20ms_frames():
    # WIN-07
    s, e = win().frames_to_seconds((3, 8))
    assert s == pytest.approx(0.06)
    assert e == pytest.approx(0.16)


@pytest.mark.parametrize(("dur", "frames"), [(1.0, 50), (10.0, 500), (30.0, 1500)])
def test_n_clip_frames_integer_seconds(dur, frames):
    # WIN-08
    assert win().n_clip_frames(dur) == frames


def test_n_clip_frames_never_exceeds_the_30s_window():
    # WIN-09
    w = win()
    assert w.n_clip_frames(29.74) <= 1500
    assert 100 <= w.n_clip_frames(2.01) <= 101


def test_window_seconds_stay_inside_clip():
    # WIN-10: time interval of a W that ends at the clip end is inside the clip
    w = win()
    dur = 2.0
    n = w.n_clip_frames(dur)
    start, end = w.candidate_window([(0, 10), (12, 20), (30, 40)], 2, 3, n)
    s, e = w.frames_to_seconds((start, end))
    assert 0.0 <= s < e <= dur + 1e-9
