"""The TTS fixture manifest (PLAN-03 input) and `manifest.write_manifest_records`.

Owner: data-curator. 0001 §2 and decision 5 (TTS clips are local fixtures,
never evidence); lead decision 4 of the eval-build Phase B (the min20 text keeps
its spaces; formats are fixed in `fixtures.CASES`).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.data.fixtures
        DATASET = "tts_kanya"; READINGS = ("digit", "cardinal")
        CASES: dict[case, (transcript, number as written, format)]
        TtsFixture (frozen): clip_id, path, audio_path, transcript, truth, span_text,
            span_start, span_end, format, sample_rate, n_samples, duration_s,
            dataset, license; .as_clip() -> data.clips.Clip
        build_tts_manifest(data_dir=None) -> meta dict; writes
            <root>/synthetic/tts_kanya/manifest.jsonl and manifest.meta.json
        load_tts_fixtures(data_dir=None, verify=True) -> list[TtsFixture]
            FileNotFoundError without a manifest; ValueError if a wav does not
            match its recorded sha256, sample rate or length.
    masked_asr_alignment.data.manifest.write_manifest_records(path, records) -> int

The `synthetic` tests read the real fixtures under data/synthetic/; the others
build a fake fixture folder in tmp_path with generated wavs.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from _helpers import mod

EXPECTED_CASES = {
    # case: (transcript, number as written, format) - alignment-engineer's sanity texts
    "room20": ("ห้องหมายเลข 20 อยู่ที่ชั้นสาม", "20", "plain"),
    "year2567": ("ในปี 2567 มีการเลือกตั้งทั่วประเทศ", "2567", "date"),
    "min20": ("ใช้เวลา 20 นาที", "20", "time"),
}
IDS = sorted(f"tts_{c}_{r}" for c in EXPECTED_CASES for r in ("digit", "cardinal"))


def fx():
    return mod("data.fixtures")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fake_fixture_root(root: Path, *, cases=None, min20_unspaced=True, skip_wav=None) -> Path:
    """<root>/synthetic/tts_kanya with 1 s 16 kHz mono wavs and a cases.json like the real one."""
    import soundfile as sf

    folder = root / "synthetic" / "tts_kanya"
    folder.mkdir(parents=True)
    entries = []
    rng = np.random.default_rng(0)
    for case, (text, number, _fmt) in (cases or EXPECTED_CASES).items():
        prefix, suffix = text.split(number)
        if case == "min20" and min20_unspaced:
            prefix, suffix = prefix.strip(), suffix.strip()  # the real cases.json: "ใช้เวลา20นาที"
        for reading in ("digit", "cardinal"):
            name = f"{case}_{reading}"
            if name != skip_wav:
                sf.write(str(folder / f"{name}.wav"), (0.01 * rng.standard_normal(16000)).astype(np.float32),
                         16000, subtype="PCM_16")
            entries.append({"clip_id": f"tts_{name}", "audio": f"/stale/{name}.wav", "prefix": prefix,
                            "suffix": suffix, "candidates": {"digit": "x", "cardinal": "y", "written": number},
                            "truth": reading, "note": "fake"})
    entries.append({"clip_id": "fleurs_test_1", "audio": "/stale/f.wav", "prefix": "", "suffix": "",
                    "candidates": {"written": "1"}, "truth": None})
    (folder / "cases.json").write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    return root


# ---- constants and the fixture table -------------------------------------------------------
def test_cases_are_the_sanity_run_texts_and_formats():
    # FIX-01 (lead decision 4): the 3 cases, their texts (min20 keeps its spaces) and formats
    assert fx().CASES == EXPECTED_CASES
    assert fx().DATASET == "tts_kanya"
    assert tuple(fx().READINGS) == ("digit", "cardinal")


@pytest.mark.parametrize("case", sorted(EXPECTED_CASES))
def test_detect_spans_agrees_with_the_fixture_table(case):
    # FIX-02 (lead decision 4; 0003 dec. 1): detect_spans finds exactly one span, of
    # the fixture's format, holding the written number (it may add unit words), not
    # single-digit and not latin_adjacent
    numbers = mod("numbers")
    text, number, fmt = EXPECTED_CASES[case]
    p = numbers.prenormalize(text)
    spans = numbers.detect_spans(p)
    assert len(spans) == 1
    (s,) = spans
    assert s.format == fmt
    assert number in s.text
    assert str(s.value) == number
    assert not s.single_digit and not s.latin_adjacent


# ---- build and load on a fake fixture folder (no data needed) ------------------------------
def test_build_then_load_round_trips(tmp_path):
    # FIX-03: 6 fixtures, one per case x reading; offsets point at the written number;
    # wavs are referenced relative to the data root and hashed in the meta
    root = fake_fixture_root(tmp_path)
    meta = fx().build_tts_manifest(root)
    assert meta["n_clips"] == 6
    folder = root / "synthetic" / "tts_kanya"
    assert (folder / "manifest.jsonl").is_file() and (folder / "manifest.meta.json").is_file()
    got = fx().load_tts_fixtures(root)
    assert sorted(f.clip_id for f in got) == IDS
    for f in got:
        case, reading = f.clip_id[len("tts_"):].rsplit("_", 1)
        text, number, fmt = EXPECTED_CASES[case]
        assert f.truth == reading and f.transcript == text and f.format == fmt
        assert f.transcript[f.span_start:f.span_end] == f.span_text == number
        assert f.path == root / f.audio_path and not Path(f.audio_path).is_absolute()
        assert meta["files"][f.audio_path]["sha256"] == _sha(f.path)
        assert (f.sample_rate, f.n_samples) == (16000, 16000)
        assert f.duration_s == pytest.approx(1.0)


def test_build_records_the_min20_spacing_difference_only(tmp_path):
    # FIX-04 (lead decision 4): cases.json writes min20 without spaces; the manifest
    # keeps the spaced text and the meta lists exactly those 2 differences
    meta = fx().build_tts_manifest(fake_fixture_root(tmp_path))
    diffs = meta["cases_json"]["text_differences"]
    assert sorted(d["clip_id"] for d in diffs) == ["tts_min20_cardinal", "tts_min20_digit"]
    assert all(d["manifest_text"] == EXPECTED_CASES["min20"][0] for d in diffs)
    assert meta["cases_json"]["ignored_entries"] == ["fleurs_test_1"]


def test_build_does_not_change_the_wavs_or_cases_json(tmp_path):
    # FIX-05 (0001 decision 5): the fixtures themselves are read-only inputs
    root = fake_fixture_root(tmp_path)
    folder = root / "synthetic" / "tts_kanya"
    before = {p.name: _sha(p) for p in folder.iterdir()}
    fx().build_tts_manifest(root)
    after = {p.name: _sha(p) for p in folder.iterdir() if p.name in before}
    assert after == before
    assert {p.name for p in folder.iterdir()} - set(before) == {"manifest.jsonl", "manifest.meta.json"}


def test_build_refuses_a_missing_wav(tmp_path):
    # FIX-06
    with pytest.raises(ValueError):
        fx().build_tts_manifest(fake_fixture_root(tmp_path, skip_wav="year2567_digit"))


def test_build_refuses_a_text_that_differs_beyond_spacing(tmp_path):
    # FIX-07: only whitespace may differ between cases.json and CASES
    cases = dict(EXPECTED_CASES)
    cases["room20"] = ("ห้องเลขที่ 20 อยู่ที่ชั้นสาม", "20", "plain")
    with pytest.raises(ValueError):
        fx().build_tts_manifest(fake_fixture_root(tmp_path, cases=cases))


def test_load_without_a_manifest_raises(tmp_path):
    # FIX-08
    with pytest.raises(FileNotFoundError):
        fx().load_tts_fixtures(fake_fixture_root(tmp_path))


def test_load_refuses_a_changed_wav(tmp_path):
    # FIX-09: verify=True checks each wav against the sha256 recorded at build time
    root = fake_fixture_root(tmp_path)
    fx().build_tts_manifest(root)
    wav = root / "synthetic" / "tts_kanya" / "room20_digit.wav"
    wav.write_bytes(wav.read_bytes() + b"\0\0")
    with pytest.raises(ValueError):
        fx().load_tts_fixtures(root)
    assert len(fx().load_tts_fixtures(root, verify=False)) == 6


def test_as_clip_is_readable_by_the_audio_loader(tmp_path):
    # FIX-10: the fixture as a data.clips.Clip; data.audio.load_audio reads it at 16 kHz mono
    root = fake_fixture_root(tmp_path)
    fx().build_tts_manifest(root)
    f = fx().load_tts_fixtures(root)[0]
    clip = f.as_clip()
    assert isinstance(clip, mod("data.clips").Clip)
    assert (clip.clip_id, clip.dataset, clip.transcript, clip.audio_path) == (
        f.clip_id, "tts_kanya", f.transcript, f.audio_path)
    audio = mod("data.audio").load_audio(clip, root)
    assert audio.ndim == 1 and len(audio) == f.n_samples


# ---- the real fixtures (data/synthetic/) ---------------------------------------------------
@pytest.mark.synthetic
def test_real_fixture_manifest_loads_and_verifies(data_path):
    # FIX-11 (`synthetic`): the built manifest next to the real wavs verifies
    # (sha256, sample rate, length), and every clip is within the 30 s window
    folder = data_path / "synthetic" / "tts_kanya"
    if not (folder / "manifest.jsonl").is_file():
        pytest.fail("data/synthetic/tts_kanya/manifest.jsonl is missing; run "
                    "`uv run --frozen python -m masked_asr_alignment.data.fixtures`")
    got = fx().load_tts_fixtures(data_path)
    assert sorted(f.clip_id for f in got) == IDS
    for f in got:
        assert f.path.is_file() and f.sample_rate == 16000
        assert 0 < f.duration_s <= 30.0
        assert f.transcript == EXPECTED_CASES[f.clip_id[len("tts_"):].rsplit("_", 1)[0]][0]


@pytest.mark.synthetic
def test_real_fixture_build_on_a_copy_matches(tmp_path, data_path):
    # FIX-12 (`synthetic`): rebuilding from a copy of the real wavs and cases.json gives
    # the same records as the manifest on disk (apart from paths), so it is reproducible
    src = data_path / "synthetic" / "tts_kanya"
    dst = tmp_path / "synthetic" / "tts_kanya"
    dst.mkdir(parents=True)
    for p in src.iterdir():
        if p.suffix == ".wav" or p.name == "cases.json":
            shutil.copy2(p, dst / p.name)
    meta = fx().build_tts_manifest(tmp_path)
    assert meta["n_clips"] == 6
    copy = {f.clip_id: f for f in fx().load_tts_fixtures(tmp_path)}
    real = {f.clip_id: f for f in fx().load_tts_fixtures(data_path)}
    assert copy.keys() == real.keys()
    for k in copy:
        a, b = copy[k], real[k]
        assert (a.transcript, a.truth, a.span_start, a.span_end, a.format, a.n_samples, a.audio_path) == (
            b.transcript, b.truth, b.span_start, b.span_end, b.format, b.n_samples, b.audio_path)


# ---- manifest.write_manifest_records and the clips constant ---------------------------------
def test_write_manifest_records_writes_one_utf8_object_per_line(tmp_path):
    # MAN-W1: returns the count; Thai is written as UTF-8, not escaped
    p = tmp_path / "m.jsonl"
    recs = [{"clip_id": "a", "transcript": "ห้าสิบบาท"}, {"clip_id": "b", "transcript": "สิบ"}]
    assert mod("data.manifest").write_manifest_records(p, recs) == 2
    text = p.read_text(encoding="utf-8")
    assert "ห้าสิบบาท" in text and "\\u" not in text
    assert [json.loads(line) for line in text.splitlines()] == recs


def test_write_manifest_still_round_trips_clips(tmp_path):
    # MAN-W2: write_manifest (now built on write_manifest_records) and read_manifest agree
    man = mod("data.manifest")
    clip = mod("data.clips").Clip(
        clip_id="x", dataset="tvspeech", split="test", transcript="ห้าบาท", duration_s=1.0,
        sample_rate=16000, n_samples=16000, audio_path="raw/x.parquet", license="CC-BY",
        source_revision="rev",
    )
    p = tmp_path / "tvspeech.jsonl"
    assert man.write_manifest(p, [clip, clip]) == 2
    assert man.read_manifest(p) == [clip, clip]


def test_clips_uses_the_shared_max_clip_constant():
    # DATA-12 (qa N1, data build): data.clips reads MAX_CLIP_SECONDS from constants
    assert mod("data.clips").MAX_CLIP_SECONDS is mod("constants").MAX_CLIP_SECONDS
