"""Forced alignment and sentence-level CTC loss, 0001 §5.1-5.2 and §6 (owner: alignment-engineer).

All emissions are small hand-built log-prob tensors; no model is needed.

Interface (docs/quality/catalog.md):
    masked_asr_alignment.align.ctc.force_align(log_probs: Tensor, target_ids: Sequence[int], blank: int = 0) -> list[int]
        log_probs: (T, V) float32 log-softmax on any device (moved to CPU inside,
        since forced_align is not implemented on MPS). Returns the best path as
        one label per frame (length T), via torchaudio.functional.forced_align.
    char_frame_ranges(path: Sequence[int], n_chars: int, blank: int = 0) -> list[tuple[int, int]]
        Half-open frame range [start, end) of each target character in the path.
        Raises ValueError if the path does not contain exactly n_chars characters.
    sentence_ctc_loss(log_probs: Tensor, target_ids: Sequence[int], blank: int = 0) -> float
        All-paths CTC negative log-likelihood of the full transcript over all T
        frames, summed (not divided by target length or T).
"""

from __future__ import annotations

import math

import pytest
import torch

from _helpers import BLANK, brute_force_ctc_nll, ids, log_probs_from_probs, mod, peaked_log_probs

FRAMES = ["a", "a", "b", "-", "c", "d", "d", "-", "e", "-"]


def ctc():
    return mod("align.ctc")


def test_force_align_follows_peaked_emissions():
    # CTC-01
    lp = peaked_log_probs(FRAMES)
    path = ctc().force_align(lp, ids("abcde"))
    assert path == ids("aab") + [BLANK] + ids("cdd") + [BLANK] + ids("e") + [BLANK]


def test_force_align_returns_one_label_per_frame_and_collapses_to_target():
    # CTC-02
    lp = peaked_log_probs(["a", "-", "b", "b", "-", "-", "c", "d", "e", "e", "-", "-"])
    path = ctc().force_align(lp, ids("abcde"))
    assert len(path) == lp.shape[0]
    collapsed = []
    prev = None
    for p in path:
        if p != BLANK and p != prev:
            collapsed.append(p)
        prev = p
    assert collapsed == ids("abcde")


@pytest.mark.skipif(not torch.backends.mps.is_available(), reason="no MPS device")
def test_force_align_accepts_mps_log_probs_and_aligns_on_cpu():
    # CTC-11 (§5.1): emissions come from MPS; forced_align is not implemented
    # there, so the log-probs must be moved to CPU before aligning.
    lp = peaked_log_probs(FRAMES).to("mps")
    path = ctc().force_align(lp, ids("abcde"))
    assert path == ids("aab") + [BLANK] + ids("cdd") + [BLANK] + ids("e") + [BLANK]


def test_char_frame_ranges_hand_computed():
    # CTC-03
    path = ids("aab") + [BLANK] + ids("cdd") + [BLANK] + ids("e") + [BLANK]
    r = ctc().char_frame_ranges(path, 5)
    assert r == [(0, 2), (2, 3), (4, 5), (5, 7), (8, 9)]


def test_char_frame_ranges_separates_repeated_characters():
    # CTC-04: "aab" needs a blank between the two a's
    path = [ids("a")[0], BLANK, ids("a")[0], ids("b")[0]]
    assert ctc().char_frame_ranges(path, 3) == [(0, 1), (2, 3), (3, 4)]


def test_char_frame_ranges_rejects_wrong_character_count():
    # CTC-05
    path = ids("aab")  # collapses to "ab": 2 characters, not 3
    with pytest.raises(ValueError):
        ctc().char_frame_ranges(path, 3)


def test_char_frame_ranges_are_monotonic_and_inside_clip():
    # CTC-06: span frames stay inside the clip and are monotonic
    lp = peaked_log_probs(["-", "a", "-", "b", "b", "-", "c", "-", "d", "e", "-", "-"])
    path = ctc().force_align(lp, ids("abcde"))
    r = ctc().char_frame_ranges(path, 5)
    assert len(r) == 5
    for s, e in r:
        assert 0 <= s < e <= lp.shape[0]
    for (s1, e1), (s2, _) in zip(r, r[1:]):
        assert e1 <= s2 and s1 < s2


def test_sentence_ctc_loss_equals_brute_force_all_paths():
    # CTC-07: all-paths loss over the full transcript, hand-checked by enumeration
    lp = log_probs_from_probs(
        [
            [0.6, 0.3, 0.1],
            [0.5, 0.2, 0.3],
            [0.2, 0.2, 0.6],
            [0.7, 0.1, 0.2],
        ]
    )
    target = [1, 2]
    got = ctc().sentence_ctc_loss(lp, target)
    assert got == pytest.approx(brute_force_ctc_nll(lp, target), abs=1e-4)


def test_sentence_ctc_loss_is_not_length_normalized():
    # CTC-08: torch's default reduction="mean" divides by target length; the
    # spec's raw value is the plain negative log-likelihood.
    lp = log_probs_from_probs([[0.25, 0.25, 0.25, 0.25]] * 5)
    target = [1, 2, 3]
    expected = brute_force_ctc_nll(lp, target)
    assert ctc().sentence_ctc_loss(lp, target) == pytest.approx(expected, abs=1e-4)
    assert not math.isclose(expected / len(target), expected)


@pytest.mark.parametrize("frame", [0, 9])
def test_sentence_ctc_loss_covers_all_frames(frame):
    # CTC-09: changing the first or the last frame changes the sentence loss
    lp = peaked_log_probs(FRAMES)
    base = ctc().sentence_ctc_loss(lp, ids("abcde"))
    lp2 = lp.clone()
    lp2[frame] = torch.log_softmax(torch.zeros(lp.shape[1]), dim=0)
    assert ctc().sentence_ctc_loss(lp2, ids("abcde")) != pytest.approx(base, abs=1e-6)


def test_sentence_ctc_loss_prefers_the_spoken_transcript():
    # CTC-10: lower loss wins (§6 sentence level)
    lp = peaked_log_probs(FRAMES)
    assert ctc().sentence_ctc_loss(lp, ids("abcde")) < ctc().sentence_ctc_loss(lp, ids("abde"))
