"""The clip record and the clip-length rule (0001 §2, decision 4)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping

try:
    from masked_asr_alignment.constants import MAX_CLIP_SECONDS
except ImportError:  # constants.py is alignment-engineer's and not merged yet
    MAX_CLIP_SECONDS = 30.0  # model A's single 30 s window (catalog: constants)

# Model A (Typhoon Whisper encoder) expects 16 kHz mono input.
TARGET_SAMPLE_RATE = 16000


@dataclass(frozen=True)
class Clip:
    """One audio clip with its unchanged source transcript.

    `audio_path` is relative to the data root. For FLEURS it is the extracted
    WAV; for TVSpeech it is the parquet file and `audio_row` is the row index.
    """

    clip_id: str
    dataset: str
    split: str
    transcript: str
    duration_s: float
    sample_rate: int
    n_samples: int
    audio_path: str
    license: str
    source_revision: str
    audio_row: int | None = None
    source_name: str | None = None
    fleurs_sentence_id: str | None = None
    fleurs_transcription: str | None = None
    gender: str | None = None


def drop_long_clips(
    durations: Mapping[str, float], max_seconds: float = MAX_CLIP_SECONDS
) -> tuple[list[str], list[str]]:
    """Split clip ids into (kept, dropped), both in input order.

    A clip is dropped only if it is *longer* than `max_seconds`; exactly
    `max_seconds` is kept. Raises ValueError for a non-finite or negative duration.
    """
    kept: list[str] = []
    dropped: list[str] = []
    for clip_id, seconds in durations.items():
        s = float(seconds)
        if not math.isfinite(s) or s < 0:
            raise ValueError(f"bad duration for {clip_id!r}: {seconds!r}")
        (dropped if s > max_seconds else kept).append(clip_id)
    return kept, dropped
