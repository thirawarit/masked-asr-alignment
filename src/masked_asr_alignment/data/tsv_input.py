"""Generic TSV + audio input (0006 decision 2).

A folder with one TSV of `id<TAB>transcript` lines (no header) and `<id>.wav`
files in `audio/` or `matched_audio/` becomes a list of `Clip`s. Transcripts are
kept byte for byte. Reads the TSV and the WAV headers only; writes nothing.
"""

from __future__ import annotations

import csv
import os
import re
from pathlib import Path

import soundfile as sf

from masked_asr_alignment.data.clips import Clip
from masked_asr_alignment.data.paths import relative_to_root
from masked_asr_alignment.data.provenance import sha256_file

DEFAULT_LICENSE = "unknown (user-provided)"
DEFAULT_SPLIT = "test"
AUDIO_DIR_NAMES = ("audio", "matched_audio")

_NAME_RE = re.compile(r"[a-z0-9_]+")

PathLike = str | os.PathLike[str]


def check_dataset_name(name: str) -> str:
    """Return `name`, or raise ValueError if it could switch on dataset-specific code in eval/."""
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        raise ValueError(f"dataset name must match [a-z0-9_]+: {name!r}")
    if name == "tvspeech" or name.startswith("fleurs"):
        raise ValueError(f"dataset name is reserved (tvspeech, fleurs*): {name!r}")
    return name


def _inside(path: Path, root: Path, what: str) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError(f"{what} is outside the data root {root}: {resolved}")
    return resolved


def find_tsv(folder: Path, tsv: PathLike | None = None) -> Path:
    if tsv is not None:
        path = folder / tsv
        if not path.is_file():
            raise ValueError(f"TSV not found: {path}")
        return path
    found = sorted(p for p in folder.glob("*.tsv") if p.is_file())
    if len(found) != 1:
        raise ValueError(f"expected exactly one *.tsv in {folder}, found {[p.name for p in found]}; pass tsv=")
    return found[0]


def find_audio_dir(folder: Path, audio_dir: PathLike | None = None) -> Path:
    if audio_dir is not None:
        path = folder / audio_dir
        if not path.is_dir():
            raise ValueError(f"audio folder not found: {path}")
        return path
    found = [folder / n for n in AUDIO_DIR_NAMES if (folder / n).is_dir()]
    if len(found) != 1:
        raise ValueError(f"expected exactly one of {AUDIO_DIR_NAMES} in {folder}, found {[p.name for p in found]}")
    return found[0]


def read_id_tsv(tsv_path: Path) -> list[tuple[str, str]]:
    """(id, transcript) per line; exactly 2 fields, ids unique and non-empty, text non-empty."""
    rows: list[tuple[str, str]] = []
    seen: set[str] = set()
    with Path(tsv_path).open(encoding="utf-8", newline="") as f:
        for lineno, row in enumerate(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE), 1):
            if len(row) != 2:
                raise ValueError(f"{tsv_path}:{lineno}: expected 2 tab-separated fields, got {len(row)}")
            clip_id, text = row
            if not clip_id:
                raise ValueError(f"{tsv_path}:{lineno}: empty id")
            if clip_id in seen:
                raise ValueError(f"{tsv_path}:{lineno}: duplicate id {clip_id!r}")
            if not text:
                raise ValueError(f"{tsv_path}:{lineno}: empty transcript for id {clip_id!r}")
            seen.add(clip_id)
            rows.append((clip_id, text))
    return rows


def load_tsv_input(
    folder: PathLike,
    name: str,
    root: PathLike,
    license: str = DEFAULT_LICENSE,
    split: str = DEFAULT_SPLIT,
    tsv: PathLike | None = None,
    audio_dir: PathLike | None = None,
) -> list[Clip]:
    """One Clip per TSV line, in TSV order (see the module docstring and 0006 decision 2)."""
    check_dataset_name(name)
    root = Path(root)
    folder = _inside(Path(folder), root, "input folder")
    tsv_path = find_tsv(folder, tsv)
    adir = _inside(find_audio_dir(folder, audio_dir), root, "audio folder")
    rows = read_id_tsv(tsv_path)

    ids = [i for i, _ in rows]
    wav_stems = {p.stem for p in adir.iterdir() if p.suffix == ".wav"}
    missing = [i for i in ids if i not in wav_stems]
    extra = sorted(wav_stems - set(ids))
    if missing or extra:
        raise ValueError(
            f"ids and WAVs in {adir} are not 1:1: {len(missing)} ids without a WAV {missing[:5]}, "
            f"{len(extra)} WAVs without an id {[f'{s}.wav' for s in extra[:5]]}"
        )

    revision = sha256_file(tsv_path)
    clips: list[Clip] = []
    for clip_id, text in rows:
        wav = adir / f"{clip_id}.wav"
        info = sf.info(str(wav))
        clips.append(
            Clip(
                clip_id=clip_id,
                dataset=name,
                split=split,
                transcript=text,
                duration_s=info.frames / info.samplerate,
                sample_rate=info.samplerate,
                n_samples=info.frames,
                audio_path=relative_to_root(wav, root),
                license=license,
                source_revision=revision,
                source_name=wav.name,
            )
        )
    return clips
