"""FLEURS th_th (google/fleurs @ 70bb2e8, CC-BY-4.0): safe extraction and loading.

The tarballs are untrusted. They are extracted once with `filter="data"`
after a pre-scan that refuses anything but plain relative files and directories,
and the result is checked against the split's TSV. Nothing inside them is run.
"""

from __future__ import annotations

import collections
import csv
import json
import shutil
import tarfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Sequence

import soundfile as sf

from masked_asr_alignment.data.clips import Clip
from masked_asr_alignment.data.paths import relative_to_root
from masked_asr_alignment.data.provenance import sha256_file, verify_file

DATASET = "fleurs_th_th"
HUB_ID = "google/fleurs"
REVISION = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
LICENSE = "CC-BY-4.0"
SPLITS = ("test", "dev")  # the Hub's "validation" split is named "dev" in the raw repo
TSV_COLUMNS = 7  # id, file name, raw transcription, transcription, characters, num_samples, gender
TSV_SAMPLE_RATE = 16000  # num_samples in the TSV are at 16 kHz


@dataclass(frozen=True)
class TsvRow:
    sentence_id: str
    file_name: str
    raw_transcription: str
    transcription: str
    n_samples: int
    gender: str


def read_tsv(tsv_path: Path) -> list[TsvRow]:
    """Parse a FLEURS split TSV (no quoting; every row has exactly 7 columns)."""
    rows: list[TsvRow] = []
    with Path(tsv_path).open(encoding="utf-8", newline="") as f:
        for lineno, row in enumerate(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE), 1):
            if len(row) != TSV_COLUMNS:
                raise ValueError(f"{tsv_path}:{lineno}: expected {TSV_COLUMNS} columns, got {len(row)}")
            rows.append(
                TsvRow(
                    sentence_id=row[0],
                    file_name=row[1],
                    raw_transcription=row[2],
                    transcription=row[3],
                    n_samples=int(row[5]),
                    gender=row[6],
                )
            )
    return rows


# ---- extraction --------------------------------------------------------------------------
def _check_member(member: tarfile.TarInfo, dest_real: Path) -> None:
    """Refuse anything that is not a plain relative file or directory inside dest."""
    name = member.name
    pure = PurePosixPath(name)
    if not pure.parts or name.startswith(("/", "\\")) or pure.is_absolute() or ":" in pure.parts[0]:
        raise ValueError(f"absolute member path refused: {name!r}")
    if any(part == ".." for part in pure.parts) or "\\" in name:
        raise ValueError(f"path traversal refused: {name!r}")
    if not (member.isreg() or member.isdir()):
        kind = "symlink" if member.issym() else "hard link" if member.islnk() else "special file"
        raise ValueError(f"{kind} member refused: {name!r} -> {member.linkname!r}")
    target = (dest_real / name).resolve()
    if target != dest_real and dest_real not in target.parents:
        raise ValueError(f"member resolves outside the destination: {name!r}")


def safe_extract(tar_path: Path, dest: Path) -> list[Path]:
    """Extract `tar_path` into `dest` and return the extracted regular files.

    Every member is checked before anything is written: only regular files and
    directories with relative, non-traversing names are allowed (no links of any
    kind, no devices), and member names must be unique. Extraction then runs with
    `filter="data"`, which enforces the same limits again. Raises ValueError (or a
    tarfile.FilterError) on a refused member.
    """
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    dest_real = dest.resolve()
    with tarfile.open(tar_path, "r:*") as tf:
        members = tf.getmembers()
        seen: set[str] = set()
        for m in members:
            _check_member(m, dest_real)
            key = PurePosixPath(m.name).as_posix()
            if key in seen:
                raise ValueError(f"duplicate member refused: {m.name!r}")
            seen.add(key)
        tf.extractall(dest, members=members, filter="data")
    files = []
    for m in members:
        if not m.isreg():
            continue
        p = (dest_real / m.name).resolve()
        if dest_real not in p.parents or p.is_symlink() or not p.is_file():
            raise ValueError(f"extracted member is not a regular file inside dest: {m.name!r}")
        files.append(p)
    return files


def check_extraction(extracted: Sequence[Path], tsv_path: Path) -> None:
    """Raise ValueError unless the extracted file names and count match the TSV exactly."""
    expected = [row.file_name for row in read_tsv(tsv_path)]
    names = [Path(p).name for p in extracted]
    missing = collections.Counter(expected) - collections.Counter(names)
    extra = collections.Counter(names) - collections.Counter(expected)
    if len(names) != len(expected) or missing or extra:
        raise ValueError(
            f"extraction does not match {tsv_path}: {len(names)} files vs {len(expected)} TSV rows; "
            f"missing {sorted(missing)[:5]}, unexpected {sorted(extra)[:5]}"
        )
    for p in extracted:
        if Path(p).is_symlink() or not Path(p).is_file():
            raise ValueError(f"not a regular file: {p}")


# ---- building the interim tree -------------------------------------------------------------
def raw_dir(root: Path) -> Path:
    return Path(root) / "raw" / DATASET


def interim_dir(root: Path) -> Path:
    return Path(root) / "interim" / DATASET


def tsv_rel(split: str) -> str:
    return f"data/th_th/{split}.tsv"


def tar_rel(split: str) -> str:
    return f"data/th_th/audio/{split}.tar.gz"


def _listed_files(split_dir: Path) -> list[Path]:
    """All entries in an extracted split folder; anything but a regular file is an error."""
    out = []
    for p in sorted(split_dir.iterdir()):
        if p.is_symlink() or not p.is_file():
            raise ValueError(f"unexpected entry in {split_dir}: {p.name}")
        out.append(p.resolve())
    return out


def extract_split(root: Path, split: str) -> tuple[list[Path], dict]:
    """Extract one split once into `interim/fleurs_th_th/<split>/` and verify it.

    A marker file records the tarball's sha256; if it matches, extraction is
    skipped and only the checks run. Extraction goes to a temporary folder first,
    so an interrupted run never leaves a half-filled split folder.
    Returns (files, provenance record of the tar and TSV).
    """
    raw = raw_dir(root)
    out = interim_dir(root)
    out.mkdir(parents=True, exist_ok=True)
    tar_info = verify_file(raw, tar_rel(split), REVISION, lfs=True)
    tsv_info = verify_file(raw, tsv_rel(split), REVISION, lfs=False)
    tsv_path = raw / tsv_rel(split)
    split_dir = out / split
    marker = out / f".{split}.extracted.json"

    done = False
    if marker.is_file() and split_dir.is_dir():
        done = json.loads(marker.read_text(encoding="utf-8")).get("tar_sha256") == tar_info["sha256"]
    if not done:
        marker.unlink(missing_ok=True)
        if split_dir.exists():
            shutil.rmtree(split_dir)
        partial = out / f".partial-{split}"
        if partial.exists():
            shutil.rmtree(partial)
        files = safe_extract(raw / tar_rel(split), partial)
        tops = {PurePosixPath(relative_to_root(p, partial)).parts for p in files}
        bad = sorted("/".join(t) for t in tops if len(t) != 2 or t[0] != split)
        if bad:
            raise ValueError(f"{split}: members outside '{split}/<file>': {bad[:5]}")
        check_extraction(files, tsv_path)
        (partial / split).rename(split_dir)
        partial.rmdir()  # fails loudly if the tarball held anything else
        marker.write_text(
            json.dumps({"tar_sha256": tar_info["sha256"], "n_files": len(files)}) + "\n",
            encoding="utf-8",
        )
    files = _listed_files(split_dir)
    check_extraction(files, tsv_path)
    return files, {"tar": tar_info, "tsv": tsv_info}


def load_fleurs(root: Path, splits: Sequence[str] = SPLITS) -> list[Clip]:
    """Clips for the extracted splits, in TSV order (test first, then dev).

    The clip id is `<split>/<file name>`. Duration comes from the TSV
    `num_samples` and is checked against each WAV header (frames and rate).
    The transcript is the TSV's raw transcription, unchanged.
    """
    root = Path(root)
    clips: list[Clip] = []
    for split in splits:
        split_dir = interim_dir(root) / split
        for row in read_tsv(raw_dir(root) / tsv_rel(split)):
            wav = split_dir / row.file_name
            info = sf.info(str(wav))
            if info.channels != 1:
                raise ValueError(f"{wav}: expected mono, got {info.channels} channels")
            if info.samplerate != TSV_SAMPLE_RATE or info.frames != row.n_samples:
                raise ValueError(
                    f"{wav}: header {info.frames} frames @ {info.samplerate} Hz, "
                    f"TSV {row.n_samples} @ {TSV_SAMPLE_RATE}"
                )
            clips.append(
                Clip(
                    clip_id=f"{split}/{row.file_name}",
                    dataset=DATASET,
                    split=split,
                    transcript=row.raw_transcription,
                    duration_s=row.n_samples / TSV_SAMPLE_RATE,
                    sample_rate=info.samplerate,
                    n_samples=info.frames,
                    audio_path=relative_to_root(wav, root),
                    license=LICENSE,
                    source_revision=REVISION,
                    source_name=row.file_name,
                    fleurs_sentence_id=row.sentence_id,
                    fleurs_transcription=row.transcription,
                    gender=row.gender,
                )
            )
    ids = [c.clip_id for c in clips]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate FLEURS clip ids")
    return clips
