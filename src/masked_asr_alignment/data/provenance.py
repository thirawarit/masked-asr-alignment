"""Checks that the raw files on disk are the pinned Hub revisions (no network).

`hf download --local-dir` writes `<local-dir>/.cache/huggingface/download/<file>.metadata`
with three lines: commit hash, etag (the sha256 for LFS files), timestamp.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def download_metadata(local_dir: Path, rel_file: str) -> tuple[str, str]:
    """(commit, etag) recorded by `hf download` for `rel_file` under `local_dir`."""
    meta = Path(local_dir) / ".cache" / "huggingface" / "download" / f"{rel_file}.metadata"
    lines = meta.read_text(encoding="utf-8").splitlines()
    if len(lines) < 2:
        raise ValueError(f"unexpected download metadata format: {meta}")
    return lines[0].strip(), lines[1].strip().strip('"')


def verify_file(local_dir: Path, rel_file: str, revision: str, lfs: bool) -> dict:
    """Check the recorded revision (and, for LFS files, the sha256). Returns a record."""
    path = Path(local_dir) / rel_file
    if not path.is_file():
        raise FileNotFoundError(f"missing raw file: {path}")
    commit, etag = download_metadata(local_dir, rel_file)
    if commit != revision:
        raise ValueError(f"{rel_file}: downloaded at {commit}, expected pinned {revision}")
    digest = sha256_file(path)
    if lfs and digest != etag:
        raise ValueError(f"{rel_file}: sha256 {digest} does not match the Hub LFS oid {etag}")
    return {"file": rel_file, "bytes": path.stat().st_size, "sha256": digest, "revision": commit}
