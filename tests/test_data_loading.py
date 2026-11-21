"""Data and clip rules, 0001 §2 (owner: data-curator).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.data.clips.drop_long_clips(
        durations: Mapping[str, float], max_seconds: float = constants.MAX_CLIP_SECONDS
    ) -> tuple[list[str], list[str]]
        (kept ids, dropped ids), both in input order; drops clips *longer* than max_seconds.
    masked_asr_alignment.data.fleurs.safe_extract(tar_path: Path, dest: Path) -> list[Path]
        tarfile extraction with filter="data"; returns the extracted regular files.
    masked_asr_alignment.data.fleurs.check_extraction(extracted: Sequence[Path], tsv_path: Path) -> None
        Raises ValueError unless the extracted file names and count match the
        TSV's file_name column (2nd column) exactly.
    masked_asr_alignment.data.tvspeech.load_tvspeech(parquet_path: Path) -> list[Clip]
        Reads the parquet with pyarrow. Clip has at least clip_id (audio_id),
        transcript (sentence), duration_s.
"""

from __future__ import annotations

import ast
import csv
import importlib.util
import io
import tarfile
from pathlib import Path

import pytest

from _helpers import mod

SRC = Path(__file__).resolve().parents[1] / "src" / "masked_asr_alignment"


# ---- clip-length rule ------------------------------------------------------------------
def test_drop_long_clips_boundary():
    # DATA-01: "longer than 30 s" is dropped; exactly 30 s is kept
    kept, dropped = mod("data.clips").drop_long_clips(
        {"a": 12.0, "b": 30.0, "c": 30.01, "d": 29.74, "e": 35.16}
    )
    assert kept == ["a", "b", "d"]
    assert dropped == ["c", "e"]


def test_drop_long_clips_nothing_to_drop():
    # DATA-02
    kept, dropped = mod("data.clips").drop_long_clips({"x": 1.0, "y": 29.74})
    assert kept == ["x", "y"] and dropped == []


# ---- FLEURS extraction ---------------------------------------------------------------------
def make_tar(path: Path, members: dict[str, bytes], symlinks: dict[str, str] | None = None) -> Path:
    with tarfile.open(path, "w:gz") as tf:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
        for name, target in (symlinks or {}).items():
            info = tarfile.TarInfo(name)
            info.type = tarfile.SYMTYPE
            info.linkname = target
            tf.addfile(info)
    return path


def make_tsv(path: Path, file_names: list[str]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        for i, fn in enumerate(file_names):
            w.writerow([str(1000 + i), fn, "ข้อความ", "ข้อความ", "ข ้ อ ค ว า ม |", "16000", "FEMALE"])
    return path


def test_safe_extract_extracts_regular_files(tmp_path):
    # DATA-03
    tar = make_tar(tmp_path / "test.tar.gz", {"test/a.wav": b"RIFFa", "test/b.wav": b"RIFFb"})
    dest = tmp_path / "out"
    files = mod("data.fleurs").safe_extract(tar, dest)
    assert sorted(p.name for p in files) == ["a.wav", "b.wav"]
    for p in files:
        assert p.is_file()
        assert dest.resolve() in p.resolve().parents


def test_safe_extract_refuses_path_traversal(tmp_path):
    # DATA-04: filter="data" refuses members outside the destination
    tar = make_tar(tmp_path / "evil.tar.gz", {"../evil.txt": b"x"})
    dest = tmp_path / "out"
    dest.mkdir()
    with pytest.raises((tarfile.TarError, ValueError)):
        mod("data.fleurs").safe_extract(tar, dest)
    assert not (tmp_path / "evil.txt").exists()


def test_safe_extract_refuses_absolute_symlink(tmp_path):
    # DATA-05
    tar = make_tar(tmp_path / "link.tar.gz", {"test/a.wav": b"RIFFa"}, symlinks={"test/pw": "/etc/passwd"})
    with pytest.raises((tarfile.TarError, ValueError)):
        mod("data.fleurs").safe_extract(tar, tmp_path / "out")


def test_tar_extraction_in_src_uses_data_filter():
    # DATA-06: every extract()/extractall() call in src/ passes filter="data"
    # (or tarfile.data_filter), and FLEURS extraction exists.
    calls = []
    for py in SRC.rglob("*.py"):
        tree = ast.parse(py.read_text(encoding="utf-8"), filename=str(py))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {
                "extract",
                "extractall",
            }:
                calls.append((py, node))
    fleurs_calls = [c for c in calls if c[0].name == "fleurs.py"]
    assert fleurs_calls, "no tarfile extract call found in data/fleurs.py"
    for py, node in calls:
        kw = {k.arg: k.value for k in node.keywords}
        f = kw.get("filter")
        ok = (isinstance(f, ast.Constant) and f.value == "data") or (
            isinstance(f, ast.Attribute) and f.attr == "data_filter"
        )
        assert ok, f"{py.relative_to(SRC)}:{node.lineno} extracts without filter='data'"


def test_check_extraction_accepts_matching_tsv(tmp_path):
    # DATA-07
    tar = make_tar(tmp_path / "t.tar.gz", {"test/a.wav": b"a", "test/b.wav": b"b"})
    files = mod("data.fleurs").safe_extract(tar, tmp_path / "out")
    tsv = make_tsv(tmp_path / "test.tsv", ["a.wav", "b.wav"])
    mod("data.fleurs").check_extraction(files, tsv)  # no exception


@pytest.mark.parametrize(
    "names",
    [
        ["a.wav", "b.wav", "c.wav"],  # TSV lists a file that was not extracted
        ["a.wav"],  # an extracted file is not in the TSV
        ["a.wav", "x.wav"],  # same count, different member
    ],
)
def test_check_extraction_rejects_mismatch(tmp_path, names):
    # DATA-08: member paths and file count are checked against the TSV
    tar = make_tar(tmp_path / "t.tar.gz", {"test/a.wav": b"a", "test/b.wav": b"b"})
    files = mod("data.fleurs").safe_extract(tar, tmp_path / "out")
    tsv = make_tsv(tmp_path / "test.tsv", names)
    with pytest.raises(ValueError):
        mod("data.fleurs").check_extraction(files, tsv)


# ---- TVSpeech -------------------------------------------------------------------------------
def test_pyarrow_is_available():
    # DATA-09: decision 2 (add pyarrow to pyproject.toml and uv.lock)
    assert importlib.util.find_spec("pyarrow") is not None


# ---- real data (skipped when data/raw is absent) --------------------------------------------
def fleurs_durations(data_path: Path) -> dict[str, float]:
    out = {}
    for split in ("test", "dev"):
        tsv = data_path / "raw" / "fleurs_th_th" / "data" / "th_th" / f"{split}.tsv"
        with tsv.open(encoding="utf-8", newline="") as f:
            for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                out[f"{split}/{row[1]}"] = int(row[5]) / 16000
    return out


@pytest.mark.data
def test_fleurs_has_1460_clips_and_13_over_30s(data_path):
    # DATA-10 (§2)
    durations = fleurs_durations(data_path)
    assert len(durations) == 1460
    kept, dropped = mod("data.clips").drop_long_clips(durations)
    assert len(dropped) == 13
    assert len(kept) == 1447


@pytest.mark.data
def test_tvspeech_570_clips_all_within_limit(data_path):
    # DATA-11 (§2): all clips <= 29.74 s, keep all
    clips = mod("data.tvspeech").load_tvspeech(data_path / "raw" / "tvspeech" / "data" / "test-00000-of-00001.parquet")
    assert len(clips) == 570
    assert len({c.clip_id for c in clips}) == 570
    assert max(c.duration_s for c in clips) <= 29.75
    assert all(c.transcript for c in clips)
    _, dropped = mod("data.clips").drop_long_clips({c.clip_id: c.duration_s for c in clips})
    assert dropped == []
