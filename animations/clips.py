"""The real clips the method animations use, and where their data lives.

Every clip comes from a recorded run in the main checkout (read-only). The
frame-level paths are not stored in `scores.jsonl`, so `extract_alignment.py`
recomputes them for these clips with the project's own `align/` and `scoring/`
code and checks the result against the recorded score records.

Paths:
- run folders: `$MASKED_ASR_DATA_DIR/runs/<run-id>/` (default: the `data/`
  folder found upwards from this file, as in `data.paths.data_root`);
- extracted animation data: `$MASKED_ASR_ANIM_DATA` (default:
  `<repo>/media/animation_data/`, git-ignored like all of `media/`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ANIM_DATA_ENV = "MASKED_ASR_ANIM_DATA"

TVSPEECH_RUN = "20261126-tvspeech-full-10b351a"
FLEURS_RUN = "20261126-fleurs-full-10b351a"


@dataclass(frozen=True)
class ClipRef:
    key: str  # short name used in file names and scenes
    run_id: str
    clip_id: str
    span_id: str
    story: str  # one line: why this clip


# TVSpeech transcripts are written as spoken, so each span has a silver label.
DIGIT_YEAR = ClipRef(
    key="digit_year",
    run_id=TVSPEECH_RUN,
    clip_id="NpKmGZ0nZWg_1160672_1170560",
    span_id="s1",
    story="digit-spoken year 'ปีห้าสี่' (silver: digit); CTC decides (leak p 0.295); digit wins",
)
CARDINAL_YEAR = ClipRef(
    key="cardinal_year",
    run_id=TVSPEECH_RUN,
    clip_id="5c6hg2Vn43M_1431872_1435648",
    span_id="s0",
    story="cardinal-spoken year 'ปีพันเก้าร้อยเก้าสิบเจ็ด' (silver: cardinal); CTC decides (leak p 0.008); cardinal wins",
)
LEAK_YEAR = ClipRef(
    key="leak_year",
    run_id=TVSPEECH_RUN,
    clip_id="fBBH87Lb8OI_25264_54880",
    span_id="s1",
    story="cardinal-spoken year 'สองพันห้าร้อยหกสิบห้า' (silver: cardinal); digit_leak p 0.972, so the decoder decides; "
    "CTC alone would pick digit",
)

ALL_CLIPS = (DIGIT_YEAR, CARDINAL_YEAR, LEAK_YEAR)
BY_KEY = {c.key: c for c in ALL_CLIPS}


def data_dir() -> Path:
    """The data root holding `runs/` (read-only here)."""
    env = os.environ.get("MASKED_ASR_DATA_DIR")
    if env:
        return Path(env).resolve()
    for base in (REPO, *REPO.parents):
        if (base / "data" / "runs").is_dir():
            return (base / "data").resolve()
    return (REPO / "data").resolve()


def run_dir(run_id: str) -> Path:
    return data_dir() / "runs" / run_id


def anim_data_dir() -> Path:
    env = os.environ.get(ANIM_DATA_ENV)
    return Path(env).resolve() if env else REPO / "media" / "animation_data"


def anim_data_path(ref: ClipRef) -> Path:
    return anim_data_dir() / f"{ref.key}.json"
