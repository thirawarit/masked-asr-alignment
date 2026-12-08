"""Clip manifests: `<root>/interim/manifests/<dataset>.jsonl` plus `<dataset>.meta.json`.

The JSONL has one record per **kept** clip (the `Clip` fields). The meta file
records the source revision, licence, counts and the dropped clip ids.
"""

from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path
from typing import Iterable

from masked_asr_alignment.data.clips import Clip


def manifest_dir(root: Path) -> Path:
    return Path(root) / "interim" / "manifests"


def manifest_path(root: Path, dataset: str) -> Path:
    return manifest_dir(root) / f"{dataset}.jsonl"


def meta_path(root: Path, dataset: str) -> Path:
    return manifest_dir(root) / f"{dataset}.meta.json"


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_manifest_records(path: Path, records: Iterable[dict]) -> int:
    """Write one JSON object per line (UTF-8, atomic). Returns the record count."""
    lines = [json.dumps(r, ensure_ascii=False) for r in records]
    _atomic_write(Path(path), "".join(line + "\n" for line in lines))
    return len(lines)


def write_manifest(path: Path, clips: Iterable[Clip]) -> int:
    return write_manifest_records(path, (dataclasses.asdict(c) for c in clips))


def write_meta(path: Path, meta: dict) -> None:
    _atomic_write(Path(path), json.dumps(meta, ensure_ascii=False, indent=2) + "\n")


def read_manifest(path: Path) -> list[Clip]:
    fields = {f.name for f in dataclasses.fields(Clip)}
    clips = []
    with Path(path).open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            record = json.loads(line)
            unknown = set(record) - fields
            if unknown:
                raise ValueError(f"{path}:{lineno}: unknown fields {sorted(unknown)}")
            clips.append(Clip(**record))
    return clips
