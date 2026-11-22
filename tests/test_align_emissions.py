"""CTC emissions from model A, 0001 §5.1 and 0002 clarifications 5-6 (owner: alignment-engineer).

Interface (accepted in 0002 clarification 6):
    masked_asr_alignment.align.emissions.clip_log_probs(audio: np.ndarray, sr: int) -> Tensor
        (T_clip, 80) float32 log-softmax over the head vocabulary, for the clip's
        real frames only: input padded to one 30 s window, encoder + head in fp32,
        padding frames cropped (W never includes padding). Raises ValueError for
        audio longer than 30 s. Reads the models folder from MASKED_ASR_MODELS_DIR
        (default: <repo>/models).

Every test here needs the real checkpoint and is marked `model`.
"""

from __future__ import annotations

import numpy as np
import pytest
import torch

from _helpers import mod

pytestmark = pytest.mark.model


def em():
    return mod("align.emissions")


@pytest.fixture
def models_env(models_path, monkeypatch):
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    return models_path


@pytest.mark.parametrize(("seconds", "frames"), [(1.0, 50), (2.0, 100)])
def test_clip_log_probs_shape_is_cropped_to_the_clip(models_env, seconds, frames):
    # EMI-01: T matches the clip's real frames (n_clip_frames), not the 1500 of the 30 s window
    audio = np.zeros(int(seconds * 16000), dtype=np.float32)
    lp = em().clip_log_probs(audio, 16000)
    assert tuple(lp.shape) == (frames, 80)
    assert lp.shape[0] == mod("align.window").n_clip_frames(seconds)


def test_clip_log_probs_are_fp32_log_softmax(models_env):
    # EMI-02 (§5.1): fp32 log-probs, each frame normalized
    lp = em().clip_log_probs(np.zeros(16000, dtype=np.float32), 16000).cpu()
    assert lp.dtype == torch.float32
    assert torch.isfinite(lp).all()
    assert torch.allclose(torch.logsumexp(lp, dim=1), torch.zeros(lp.shape[0]), atol=1e-3)


@pytest.mark.parametrize("n_samples", [16208, 124432, 479840, 480000])
def test_clip_log_probs_frame_count_for_odd_lengths(models_env, n_samples):
    # EMI-04: for lengths that are not whole frames (1.013 s, 7.777 s, 29.99 s) and
    # for exactly 30 s, the encoder's real-frame count equals n_clip_frames, so the
    # emissions never include padding and never raise
    audio = np.zeros(n_samples, dtype=np.float32)
    lp = em().clip_log_probs(audio, 16000)
    assert lp.shape[0] == mod("align.window").n_clip_frames(n_samples / 16000)
    assert lp.shape[0] <= 1500


def test_clip_log_probs_refuses_clips_over_30s(models_env):
    # EMI-03 (§2): clips over 30 s are dropped, never truncated silently
    with pytest.raises(ValueError):
        em().clip_log_probs(np.zeros(int(30.5 * 16000), dtype=np.float32), 16000)
