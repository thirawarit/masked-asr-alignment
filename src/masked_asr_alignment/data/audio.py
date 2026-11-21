"""Loading a clip's audio as float32 mono at the model's rate (16 kHz)."""

from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from masked_asr_alignment.data.clips import TARGET_SAMPLE_RATE, Clip
from masked_asr_alignment.data.paths import data_root
from masked_asr_alignment.data.tvspeech import read_tvspeech_audio


def load_audio(clip: Clip, root: Path | None = None, target_sr: int = TARGET_SAMPLE_RATE) -> np.ndarray:
    """Return the clip's samples as float32 mono at `target_sr`.

    All FLEURS and TVSpeech audio is already 16 kHz mono, so resampling (soxr,
    via librosa) only runs for other rates. `root` defaults to `paths.data_root()`.
    """
    base = data_root(root)
    path = base / clip.audio_path
    if clip.audio_row is None:
        audio, sr = sf.read(str(path), dtype="float32", always_2d=False)
    else:
        audio, sr = read_tvspeech_audio(path, clip.audio_row, clip.clip_id)
    if audio.ndim != 1:
        audio = audio.mean(axis=1, dtype=np.float32)
    if len(audio) != clip.n_samples or sr != clip.sample_rate:
        raise ValueError(f"{clip.clip_id}: {len(audio)} samples @ {sr} Hz, manifest says "
                         f"{clip.n_samples} @ {clip.sample_rate}")
    if sr != target_sr:
        audio = librosa.resample(audio, orig_sr=sr, target_sr=target_sr, res_type="soxr_hq")
    return np.ascontiguousarray(audio, dtype=np.float32)
