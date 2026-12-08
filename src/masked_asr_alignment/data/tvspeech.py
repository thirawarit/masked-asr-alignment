"""TVSpeech (typhoon-ai/TVSpeech @ b5cca17, test split): read with pyarrow.

The audio stays inside the parquet file (the catalog's interface needs no WAV
paths; `align.emissions.clip_log_probs` takes arrays). A clip points at the
parquet file plus its row index, and `read_tvspeech_audio` decodes one row.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from masked_asr_alignment.data.clips import Clip

DATASET = "tvspeech"
HUB_ID = "typhoon-ai/TVSpeech"
REVISION = "b5cca17eb2933e96badabb96531545ed1f1bc318"
# The Hub card says only "Creative Commons Attribution (CC-BY)", with no version (0001 §2).
LICENSE = "CC-BY, version unknown"
SPLIT = "test"
PARQUET_REL = "data/test-00000-of-00001.parquet"
COLUMNS = ("audio_id", "path", "audio", "sentence")


def _audio_path(parquet_path: Path, root: Path | None) -> str:
    p = Path(parquet_path).resolve()
    if root is None and len(p.parents) > 3 and p.parents[2].name == "raw":
        root = p.parents[3]  # <root>/raw/tvspeech/data/<file>.parquet
    if root is not None:
        return p.relative_to(Path(root).resolve()).as_posix()
    return p.as_posix()


def _open(parquet_path: Path) -> pq.ParquetFile:
    pf = pq.ParquetFile(str(parquet_path))
    names = set(pf.schema_arrow.names)
    missing = [c for c in COLUMNS if c not in names]
    if missing:
        raise ValueError(f"{parquet_path}: missing columns {missing}")
    return pf


def load_tvspeech(parquet_path: Path, root: Path | None = None) -> list[Clip]:
    """One Clip per parquet row, in file order.

    `clip_id` is `audio_id`, `transcript` is `sentence` unchanged, and the
    duration comes from each embedded WAV header. `audio_path` is the parquet
    path relative to the data root (`root`, or inferred from the
    `raw/tvspeech/data/` layout), and `audio_row` is the row index.
    """
    pf = _open(parquet_path)
    audio_path = _audio_path(parquet_path, root)
    clips: list[Clip] = []
    row = 0
    for batch in pf.iter_batches(batch_size=32, columns=list(COLUMNS)):
        ids = batch.column("audio_id").to_pylist()
        paths = batch.column("path").to_pylist()
        sentences = batch.column("sentence").to_pylist()
        audio_bytes = batch.column("audio").field("bytes").to_pylist()
        for audio_id, src, sentence, data in zip(ids, paths, sentences, audio_bytes, strict=True):
            if not audio_id or data is None or sentence is None:
                raise ValueError(f"{parquet_path}: row {row} has no id, audio or sentence")
            info = sf.info(io.BytesIO(data))
            if info.channels != 1:
                raise ValueError(f"{audio_id}: expected mono, got {info.channels} channels")
            clips.append(
                Clip(
                    clip_id=audio_id,
                    dataset=DATASET,
                    split=SPLIT,
                    transcript=sentence,
                    duration_s=info.frames / info.samplerate,
                    sample_rate=info.samplerate,
                    n_samples=info.frames,
                    audio_path=audio_path,
                    license=LICENSE,
                    source_revision=REVISION,
                    audio_row=row,
                    source_name=src,
                )
            )
            row += 1
    if len({c.clip_id for c in clips}) != len(clips):
        raise ValueError(f"{parquet_path}: duplicate audio_id values")
    return clips


def read_tvspeech_audio(parquet_path: Path, row: int, clip_id: str | None = None) -> tuple[np.ndarray, int]:
    """Decode the audio of one row as float32 (native rate). Checks `clip_id` if given."""
    pf = _open(parquet_path)
    start = 0
    for g in range(pf.metadata.num_row_groups):
        n = pf.metadata.row_group(g).num_rows
        if row < start + n:
            table = pf.read_row_group(g, columns=["audio_id", "audio"])
            i = row - start
            audio_id = table.column("audio_id")[i].as_py()
            if clip_id is not None and audio_id != clip_id:
                raise ValueError(f"row {row} is {audio_id!r}, expected {clip_id!r}")
            data = table.column("audio").combine_chunks().field("bytes")[i].as_py()
            audio, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=False)
            return audio, int(sr)
        start += n
    raise IndexError(f"row {row} out of range ({start} rows)")
