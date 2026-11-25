"""The 6 synthetic TTS fixtures (macOS Kanya voice) under `<root>/synthetic/tts_kanya/`.

Test data only, never evidence (0001 decision 5). The wavs and `cases.json`
were made by alignment-engineer and are not changed here. This module adds
`manifest.jsonl` and `manifest.meta.json` next to them (git-ignored, like all
of `data/`):

    uv run --frozen python -m masked_asr_alignment.data.fixtures [--data-root DIR]

Each fixture is one sentence with one number, written as Arabic digits as a
source manifest would have it, spoken with a known reading (`digit` or
`cardinal`). The texts are the ones in alignment-engineer's Phase B sanity run
(the 6/6 result). `span_text` is the number as written in the transcript
("20", "2567"); `transcript[span_start:span_end] == span_text`. The span that
`numbers.detect_spans` finds may also hold unit words (ปี 2567, 20 นาที), and
its `value` equals `span_text` here. `format` is the fixture's design label
("plain", "date", "time").
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import soundfile as sf

from masked_asr_alignment.data.clips import MAX_CLIP_SECONDS, Clip
from masked_asr_alignment.data.manifest import write_manifest_records, write_meta
from masked_asr_alignment.data.paths import data_root, relative_to_root
from masked_asr_alignment.data.provenance import sha256_file

DATASET = "tts_kanya"
FIXTURE_REL = "synthetic/tts_kanya"
LICENSE = "synthetic test fixture (macOS Kanya TTS); never evidence (0001 decision 5)"
READINGS = ("digit", "cardinal")

# case -> (transcript, number as written, format). Texts and truths from
# alignment-engineer's sanity run (scratchpad sanity/sanity_run.py, Phase B).
CASES: dict[str, tuple[str, str, str]] = {
    "room20": ("ห้องหมายเลข 20 อยู่ที่ชั้นสาม", "20", "plain"),
    "year2567": ("ในปี 2567 มีการเลือกตั้งทั่วประเทศ", "2567", "date"),
    "min20": ("ใช้เวลา 20 นาที", "20", "time"),
}


@dataclass(frozen=True)
class TtsFixture:
    """One TTS fixture clip. `path` is absolute; `audio_path` is relative to the data root."""

    clip_id: str
    path: Path
    audio_path: str
    transcript: str
    truth: str
    span_text: str
    span_start: int
    span_end: int
    format: str
    sample_rate: int
    n_samples: int
    duration_s: float
    dataset: str = DATASET
    license: str = LICENSE

    def as_clip(self) -> Clip:
        """The fixture as a `Clip`, so `data.audio.load_audio` can read it."""
        return Clip(
            clip_id=self.clip_id,
            dataset=self.dataset,
            split="fixture",
            transcript=self.transcript,
            duration_s=self.duration_s,
            sample_rate=self.sample_rate,
            n_samples=self.n_samples,
            audio_path=self.audio_path,
            license=self.license,
            source_revision="synthetic",
        )


_RECORD_FIELDS = [f.name for f in dataclasses.fields(TtsFixture) if f.name != "path"]


def fixture_dir(root: Path) -> Path:
    return Path(root) / FIXTURE_REL


def fixture_manifest_path(root: Path) -> Path:
    return fixture_dir(root) / "manifest.jsonl"


def fixture_meta_path(root: Path) -> Path:
    return fixture_dir(root) / "manifest.meta.json"


def _names() -> list[str]:
    return [f"{case}_{reading}" for case in CASES for reading in READINGS]


def _check_cases_json(folder: Path) -> tuple[list[dict], list[str]]:
    """Compare `cases.json` with CASES and the wavs. Returns (differences, ignored ids).

    Raises ValueError if a TTS entry or wav is missing or extra, or if a truth,
    a written number, or a text (ignoring whitespace) disagrees.
    """
    entries = json.loads((folder / "cases.json").read_text(encoding="utf-8"))
    tts = {e["clip_id"][len("tts_"):]: e for e in entries if e["clip_id"].startswith("tts_")}
    ignored = sorted(e["clip_id"] for e in entries if not e["clip_id"].startswith("tts_"))
    wavs = {p.stem for p in folder.iterdir() if p.suffix == ".wav"}
    expected = set(_names())
    if set(tts) != expected or wavs != expected:
        raise ValueError(f"fixture set mismatch: cases.json {sorted(tts)}, wavs {sorted(wavs)}, "
                         f"expected {sorted(expected)}")
    differences = []
    for name in _names():
        case, reading = name.rsplit("_", 1)
        text, number, _ = CASES[case]
        e = tts[name]
        if e["truth"] != reading or e["candidates"]["written"] != number:
            raise ValueError(f"cases.json {name}: truth {e['truth']!r}, written {e['candidates']['written']!r}")
        cases_text = e["prefix"] + e["candidates"]["written"] + e["suffix"]
        if cases_text != text:
            if "".join(cases_text.split()) != "".join(text.split()):
                raise ValueError(f"cases.json {name}: text {cases_text!r} differs from {text!r}")
            differences.append({"clip_id": f"tts_{name}", "cases_json_text": cases_text, "manifest_text": text})
    return differences, ignored


def _records(root: Path) -> list[dict]:
    folder = fixture_dir(root)
    records = []
    for name in _names():
        case, reading = name.rsplit("_", 1)
        text, number, fmt = CASES[case]
        if text.count(number) != 1:
            raise ValueError(f"{name}: {number!r} must occur once in {text!r}")
        start = text.index(number)
        path = folder / f"{name}.wav"
        info = sf.info(str(path))
        if info.channels != 1:
            raise ValueError(f"{path}: {info.channels} channels, expected mono")
        duration = info.frames / info.samplerate
        if duration > MAX_CLIP_SECONDS:
            raise ValueError(f"{path}: {duration:.2f} s is longer than {MAX_CLIP_SECONDS} s")
        records.append({
            "clip_id": f"tts_{name}",
            "audio_path": relative_to_root(path, root),
            "transcript": text,
            "truth": reading,
            "span_text": number,
            "span_start": start,
            "span_end": start + len(number),
            "format": fmt,
            "sample_rate": info.samplerate,
            "n_samples": info.frames,
            "duration_s": round(duration, 4),
            "dataset": DATASET,
            "license": LICENSE,
        })
    return records


def build_tts_manifest(data_dir: str | Path | None = None) -> dict:
    """Check `cases.json` against the wavs and write the fixture manifest and meta. Returns the meta."""
    root = data_root(data_dir)
    folder = fixture_dir(root)
    differences, ignored = _check_cases_json(folder)
    records = _records(root)
    write_manifest_records(fixture_manifest_path(root), records)
    files = {}
    for r in records:
        p = root / r["audio_path"]
        files[r["audio_path"]] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
    meta = {
        "dataset": DATASET,
        "use": "test fixture only; never evidence (0001 decision 5)",
        "license": LICENSE,
        "built_at_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "manifest": relative_to_root(fixture_manifest_path(root), root),
        "transcripts": "one number per sentence, as Arabic digits (as a source manifest would have it)",
        "texts_source": "alignment-engineer's Phase B sanity run (sanity_run.py, 6/6 combined)",
        "span_text": "the number as written; transcript[span_start:span_end] == span_text",
        "audio_paths": "relative to the data root",
        "sample_rates": sorted({r["sample_rate"] for r in records}),
        "n_clips": len(records),
        "cases_json": {
            "file": relative_to_root(folder / "cases.json", root),
            "sha256": sha256_file(folder / "cases.json"),
            "ignored_entries": ignored,
            "audio_field": "stale scratchpad paths; not used",
            "text_differences": differences,
        },
        "files": files,
    }
    write_meta(fixture_meta_path(root), meta)
    return meta


def load_tts_fixtures(data_dir: str | Path | None = None, verify: bool = True) -> list[TtsFixture]:
    """Read the fixture manifest. `data_dir` is the data root (default: `paths.data_root()`).

    With `verify`, each wav must exist with the sha256 recorded in the meta file
    and the sample rate and length in the manifest; ValueError otherwise.
    Raises FileNotFoundError if the manifest has not been built.
    """
    root = data_root(data_dir)
    manifest = fixture_manifest_path(root)
    if not manifest.is_file():
        raise FileNotFoundError(f"no fixture manifest at {manifest}; run "
                                "`python -m masked_asr_alignment.data.fixtures`")
    files = json.loads(fixture_meta_path(root).read_text(encoding="utf-8"))["files"] if verify else {}
    fixtures = []
    for lineno, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        record = json.loads(line)
        if sorted(record) != sorted(_RECORD_FIELDS):
            raise ValueError(f"{manifest}:{lineno}: fields {sorted(record)}, expected {sorted(_RECORD_FIELDS)}")
        fx = TtsFixture(path=root / record["audio_path"], **record)
        if verify:
            _verify(fx, files.get(fx.audio_path))
        fixtures.append(fx)
    return fixtures


def _verify(fx: TtsFixture, file_meta: dict | None) -> None:
    if fx.truth not in READINGS or fx.transcript[fx.span_start:fx.span_end] != fx.span_text:
        raise ValueError(f"{fx.clip_id}: bad truth or span offsets")
    if file_meta is None or not fx.path.is_file() or sha256_file(fx.path) != file_meta["sha256"]:
        raise ValueError(f"{fx.clip_id}: {fx.path} is missing or does not match the recorded sha256")
    info = sf.info(str(fx.path))
    if info.samplerate != fx.sample_rate or info.frames != fx.n_samples:
        raise ValueError(f"{fx.clip_id}: {info.frames} samples @ {info.samplerate} Hz, manifest says "
                         f"{fx.n_samples} @ {fx.sample_rate}")
    if not math.isclose(fx.duration_s, fx.n_samples / fx.sample_rate, abs_tol=1e-3):
        raise ValueError(f"{fx.clip_id}: duration {fx.duration_s} does not match its samples")


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-root", default=None, help="folder holding synthetic/ (default: paths.data_root())")
    args = ap.parse_args(argv)
    meta = build_tts_manifest(args.data_root)
    print(f"{meta['n_clips']} fixtures -> {meta['manifest']}")
    for d in meta["cases_json"]["text_differences"]:
        print(f"  {d['clip_id']}: cases.json {d['cases_json_text']!r}, manifest {d['manifest_text']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
