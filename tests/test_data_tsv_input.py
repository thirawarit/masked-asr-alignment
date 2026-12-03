"""Generic TSV + audio input, 0006 decisions 2-4 (owner: data-curator).

Interface (docs/quality/catalog.md, proposed by qa in Phase A of 0006):
    masked_asr_alignment.data.tsv_input
        DEFAULT_LICENSE = "unknown (user-provided)"; DEFAULT_SPLIT = "test"
        AUDIO_DIR_NAMES = ("audio", "matched_audio")
        check_dataset_name(name: str) -> str
            Returns `name`; ValueError unless it matches [a-z0-9_]+, is not
            "tvspeech" and does not start with "fleurs".
        load_tsv_input(folder, name, root, license=DEFAULT_LICENSE, split=DEFAULT_SPLIT,
                       tsv=None, audio_dir=None) -> list[Clip]
            One Clip per TSV line, in TSV order. `tsv` and `audio_dir` are paths; a
            relative one is taken relative to `folder`. ValueError for a bad line, a
            duplicate or empty id, ids and WAVs that do not match 1:1, a bad name, or
            more than one TSV without `tsv`. Reads WAV headers only; writes nothing.
    masked_asr_alignment.data.build
        build_tsv_input(root, folder, name, license=..., split=..., tsv=None, audio_dir=None)
            -> meta dict. The existing `_summarize`: drops clips over 30 s and writes
            interim/manifests/<name>.jsonl and <name>.meta.json. meta["sources"] =
            {"tsv": {"path": <relative to root>, "sha256": ...},
             "wav_sha256": {<WAV file name>: <sha256>, ...}}  (every WAV, dropped ones too)
        main: --tsv-input FOLDER --name NAME [--license L] [--split S] [--tsv F] [--audio-dir D];
            --dataset fleurs_th_th|tvspeech|all unchanged.

The unit tests build fake folders in tmp_path (16 kHz mono PCM_16 noise WAVs).
The `data` test reads data/raw/partial-gigaspeech2 and writes nothing.
"""

from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path

import numpy as np
import pytest

from _helpers import mod

CLIP_FIELDS = {
    "clip_id", "dataset", "split", "transcript", "duration_s", "sample_rate", "n_samples",
    "audio_path", "license", "source_revision", "audio_row", "source_name",
    "fleurs_sentence_id", "fleurs_transcription", "gender",
}
SR = 16000
# Transcripts that must survive byte for byte: digits, "/", "-", a quote, Thai digits,
# a double space and a zero-width space.
ROWS = [
    ("100-abc-0001", "ราคา 1,250 บาท"),
    ("100-abc-0002", "บ้านเลขที่ 5/2 ซอย 4-5"),
    ("100-xyz-0001", 'โทร 02-955-2589 "ด่วน"'),
    ("100-xyz-0002", "โควิด-19  ระบาด​หนัก"),
    ("100-xyz-0003", "ปี ๒๕๖๗ เวลา 10.30 น."),
]
N_SAMPLES = {"100-abc-0001": 8000, "100-abc-0002": 12345, "100-xyz-0001": 16000,
             "100-xyz-0002": 4000, "100-xyz-0003": 24000}


def ti():
    return mod("data.tsv_input")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _wav(path: Path, n: int, seed: int = 0) -> None:
    import soundfile as sf

    rng = np.random.default_rng(seed)
    sf.write(str(path), (0.01 * rng.standard_normal(n)).astype(np.float32), SR, subtype="PCM_16")


def make_tsv_input(root: Path, rows=ROWS, *, n_samples=None, text=None, audio_dir="matched_audio",
                   tsv_name="sample.tsv", skip_wav=(), extra_wav=(), folder_name="my-set") -> Path:
    """<root>/raw/<folder_name> with a TSV of id<TAB>transcript and <id>.wav files.

    `text` replaces the TSV body (for malformed lines); WAVs still follow `rows`.
    """
    folder = root / "raw" / folder_name
    (folder / audio_dir).mkdir(parents=True)
    body = text if text is not None else "".join(f"{i}\t{t}\n" for i, t in rows)
    (folder / tsv_name).write_bytes(body.encode("utf-8"))
    n_samples = n_samples or N_SAMPLES
    for k, (i, _t) in enumerate(rows):
        if i and i not in skip_wav:
            _wav(folder / audio_dir / f"{i}.wav", n_samples.get(i, 8000), seed=k)
    for i in extra_wav:
        _wav(folder / audio_dir / f"{i}.wav", 8000, seed=99)
    return folder


def load(folder: Path, root: Path, name: str = "partial_gigaspeech2", **kw):
    return ti().load_tsv_input(folder, name, root, **kw)


# ---- constants and the name rule (0006 dec. 2) --------------------------------------------
def test_constants():
    # TSV-01 (dec. 2): the defaults and the two audio folder names
    assert ti().DEFAULT_LICENSE == "unknown (user-provided)"
    assert ti().DEFAULT_SPLIT == "test"
    assert tuple(ti().AUDIO_DIR_NAMES) == ("audio", "matched_audio")


@pytest.mark.parametrize("name", ["tvspeech", "fleurs_x", "fleurs", "fleurs_th_th", "Bad-Name",
                                  "bad name", "", "x.y", "ชื่อ"])
def test_name_rule_refuses(name):
    # TSV-02 (dec. 2): [a-z0-9_]+, not "tvspeech", not starting "fleurs"
    with pytest.raises(ValueError):
        ti().check_dataset_name(name)


@pytest.mark.parametrize("name", ["partial_gigaspeech2", "x", "set_2", "my_fleurs"])
def test_name_rule_accepts(name):
    # TSV-03 (dec. 2)
    assert ti().check_dataset_name(name) == name


def test_loader_refuses_a_bad_name_before_reading(tmp_path):
    # TSV-04 (dec. 2): the loader applies the name rule
    folder = make_tsv_input(tmp_path)
    for name in ("tvspeech", "fleurs_x", "Bad-Name"):
        with pytest.raises(ValueError):
            load(folder, tmp_path, name)


# ---- parsing (dec. 2 rules) ---------------------------------------------------------------
def test_two_field_lines_parse_and_transcripts_stay_byte_for_byte(tmp_path):
    # TSV-05 (dec. 2 "the transcript is kept unchanged"): ids and transcripts in TSV order,
    # each transcript's UTF-8 bytes equal to the TSV field's
    folder = make_tsv_input(tmp_path)
    clips = load(folder, tmp_path)
    assert [c.clip_id for c in clips] == [i for i, _ in ROWS]
    for c, (_i, t) in zip(clips, ROWS):
        assert c.transcript.encode("utf-8") == t.encode("utf-8")


@pytest.mark.parametrize("bad_line", ["100-abc-0009\tหนึ่ง\tสอง", "100-abc-0009"],
                         ids=["3_fields", "1_field"])
def test_a_line_without_exactly_two_fields_is_refused(tmp_path, bad_line):
    # TSV-06 (dec. 2 "exactly 2 fields per line"); the line's WAV exists, so the field
    # count is the only fault
    text = "".join(f"{i}\t{t}\n" for i, t in ROWS) + bad_line + "\n"
    folder = make_tsv_input(tmp_path, text=text, extra_wav={"100-abc-0009"})
    with pytest.raises(ValueError):
        load(folder, tmp_path)


def test_a_duplicate_id_is_refused(tmp_path):
    # TSV-07 (dec. 2 "ids unique")
    rows = ROWS + [(ROWS[0][0], "อีกครั้ง 5 บาท")]
    folder = make_tsv_input(tmp_path, rows=rows)
    with pytest.raises(ValueError, match=ROWS[0][0]):
        load(folder, tmp_path)


def test_an_empty_id_is_refused(tmp_path):
    # TSV-08 (dec. 2 "ids ... non-empty")
    text = "".join(f"{i}\t{t}\n" for i, t in ROWS) + "\tไม่มีรหัส 5 บาท\n"
    folder = make_tsv_input(tmp_path, text=text)
    with pytest.raises(ValueError):
        load(folder, tmp_path)


def test_a_missing_wav_is_refused_with_its_id(tmp_path):
    # TSV-09 (dec. 2 "ids and WAV files must match 1:1"): the message names the id
    folder = make_tsv_input(tmp_path, skip_wav={"100-xyz-0002"})
    with pytest.raises(ValueError, match="100-xyz-0002"):
        load(folder, tmp_path)


def test_an_extra_wav_is_refused_with_its_name(tmp_path):
    # TSV-10 (dec. 2 1:1): a WAV with no TSV line; the message names it
    folder = make_tsv_input(tmp_path, extra_wav={"100-zzz-0099"})
    with pytest.raises(ValueError, match="100-zzz-0099"):
        load(folder, tmp_path)


# ---- folders and overrides (dec. 2) -------------------------------------------------------
@pytest.mark.parametrize("audio_dir", ["audio", "matched_audio"])
def test_both_audio_folder_names_are_found(tmp_path, audio_dir):
    # TSV-11 (dec. 2 "in audio/ or matched_audio/")
    folder = make_tsv_input(tmp_path, audio_dir=audio_dir)
    clips = load(folder, tmp_path)
    assert {Path(c.audio_path).parent.name for c in clips} == {audio_dir}


def test_explicit_tsv_and_audio_dir_override(tmp_path):
    # TSV-12 (dec. 2 --tsv, --audio-dir): two TSVs and a non-standard audio folder work
    # when both are given (relative to the folder)
    folder = make_tsv_input(tmp_path, audio_dir="wavs", tsv_name="a.tsv")
    (folder / "b.tsv").write_bytes(b"other\t1 2 3\n")
    clips = load(folder, tmp_path, tsv="a.tsv", audio_dir="wavs")
    assert [c.clip_id for c in clips] == [i for i, _ in ROWS]
    assert {c.source_revision for c in clips} == {_sha(folder / "a.tsv")}


def test_two_tsvs_without_tsv_is_refused(tmp_path):
    # TSV-13 (dec. 2): ambiguous input stops with an error
    folder = make_tsv_input(tmp_path)
    (folder / "second.tsv").write_bytes(b"other\t1 2 3\n")
    with pytest.raises(ValueError):
        load(folder, tmp_path)


# ---- lead decisions on the Phase A questions (0006 dec. 2; were PLAN-24 … 26) -------------
def test_an_empty_transcript_is_refused_with_its_id(tmp_path):
    # TSV-24 (lead decision 1, was PLAN-24): a clip with no text cannot be scored
    text = "".join(f"{i}\t{t}\n" for i, t in ROWS) + "100-abc-0009\t\n"
    folder = make_tsv_input(tmp_path, text=text, extra_wav={"100-abc-0009"})
    with pytest.raises(ValueError, match="100-abc-0009"):
        load(folder, tmp_path)


def test_leading_and_trailing_spaces_are_kept(tmp_path):
    # TSV-25 (lead decision 2, was PLAN-25): "kept unchanged" is byte for byte, spaces included
    rows = [("100-sp-0001", "  ราคา 5 บาท"), ("100-sp-0002", "ปี 2567  "), ("100-sp-0003", " 10 นาที ")]
    folder = make_tsv_input(tmp_path, rows=rows)
    clips = load(folder, tmp_path)
    assert [c.transcript.encode("utf-8") for c in clips] == [t.encode("utf-8") for _, t in rows]


def test_both_audio_folders_without_audio_dir_is_refused(tmp_path):
    # TSV-26 (lead decision 3, was PLAN-26): ambiguous, as with two TSVs; an explicit
    # audio_dir resolves it
    import shutil

    folder = make_tsv_input(tmp_path)
    shutil.copytree(folder / "matched_audio", folder / "audio")
    with pytest.raises(ValueError):
        load(folder, tmp_path)
    assert len(load(folder, tmp_path, audio_dir="audio")) == len(ROWS)


@pytest.mark.parametrize("where", ["folder", "audio_dir"])
def test_input_outside_the_data_root_is_refused(tmp_path, where):
    # TSV-27 (lead decision 4): audio_path must be relative to the root, so a folder or a
    # resolved audio_dir outside it is ValueError
    import shutil

    root = tmp_path / "root"
    root.mkdir()
    if where == "folder":
        folder = make_tsv_input(tmp_path / "outside")
        with pytest.raises(ValueError):
            load(folder, root)
    else:
        folder = make_tsv_input(root)
        outside = shutil.copytree(folder / "matched_audio", tmp_path / "outside_audio")
        with pytest.raises(ValueError):
            load(folder, root, audio_dir=str(outside))


# ---- the Clip fields (dec. 2; GRP-08) -----------------------------------------------------
def test_clip_fields(tmp_path):
    # TSV-14 (dec. 2): audio_row None; audio_path relative to the root; source_name the
    # WAV name; source_revision the TSV sha256; licence/split defaults; dataset the name;
    # FLEURS-only fields None; rate, n_samples and duration from the WAV header
    folder = make_tsv_input(tmp_path)
    tsv_sha = _sha(folder / "sample.tsv")
    clips = load(folder, tmp_path)
    assert len(clips) == len(ROWS)
    for c in clips:
        assert c.dataset == "partial_gigaspeech2"
        assert c.audio_row is None
        assert not Path(c.audio_path).is_absolute()
        assert (tmp_path / c.audio_path).resolve() == (folder / "matched_audio" / f"{c.clip_id}.wav").resolve()
        assert c.source_name == f"{c.clip_id}.wav"
        assert c.source_revision == tsv_sha
        assert c.license == "unknown (user-provided)"
        assert c.split == "test"
        assert (c.fleurs_sentence_id, c.fleurs_transcription, c.gender) == (None, None, None)
        assert c.sample_rate == SR
        assert c.n_samples == N_SAMPLES[c.clip_id]
        assert c.duration_s == pytest.approx(N_SAMPLES[c.clip_id] / SR)


def test_license_and_split_are_passed_through(tmp_path):
    # TSV-15 (dec. 2 --license, --split)
    folder = make_tsv_input(tmp_path)
    clips = load(folder, tmp_path, license="CC-BY-4.0", split="dev")
    assert {(c.license, c.split) for c in clips} == {("CC-BY-4.0", "dev")}


def test_no_new_clip_fields_and_the_loader_writes_nothing(tmp_path):
    # TSV-16 (dec. 2 "no new fields", GRP-08): the Clip schema is unchanged, and loading
    # leaves the root as it was
    assert {f.name for f in dataclasses.fields(mod("data.clips").Clip)} == CLIP_FIELDS
    folder = make_tsv_input(tmp_path)
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    load(folder, tmp_path)
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before


# ---- through the build (dec. 2 `_summarize`) ----------------------------------------------
def _build_fixture(tmp_path):
    rows = ROWS[:3] + [("100-long-0001", "ยาวเกิน 30 วินาที"), ("100-edge-0001", "พอดี 30 วินาที")]
    n = dict(N_SAMPLES, **{"100-long-0001": 30 * SR + 8000, "100-edge-0001": 30 * SR})
    return rows, make_tsv_input(tmp_path, rows=rows, n_samples=n)


def test_build_drops_over_30s_keeps_exactly_30s_and_hashes_sources(tmp_path):
    # TSV-17 (dec. 2): manifest at interim/manifests/<name>.jsonl; 30.5 s dropped and
    # listed; exactly 30 s kept; meta has the TSV sha256 and a sha256 per WAV;
    # read_manifest reads it back; the input folder is not changed
    rows, folder = _build_fixture(tmp_path)
    before = {p: _sha(p) for p in folder.rglob("*") if p.is_file()}
    meta = mod("data.build").build_tsv_input(tmp_path, folder, "partial_gigaspeech2")
    man = mod("data.manifest")
    path = man.manifest_path(tmp_path, "partial_gigaspeech2")
    assert path == tmp_path / "interim" / "manifests" / "partial_gigaspeech2.jsonl"
    assert man.meta_path(tmp_path, "partial_gigaspeech2").is_file()
    assert meta["dataset"] == "partial_gigaspeech2"
    assert (meta["n_clips_source"], meta["n_clips_kept"], meta["n_clips_dropped"]) == (5, 4, 1)
    assert [d["clip_id"] for d in meta["dropped"]] == ["100-long-0001"]
    assert meta["dropped"][0]["duration_s"] == pytest.approx(30.5)
    tsv_sha = _sha(folder / "sample.tsv")
    assert meta["source_revision"] == tsv_sha
    assert meta["license"] == "unknown (user-provided)"
    assert meta["sources"]["tsv"]["sha256"] == tsv_sha
    wavs = sorted((folder / "matched_audio").iterdir())
    assert meta["sources"]["wav_sha256"] == {p.name: _sha(p) for p in wavs}
    back = man.read_manifest(path)
    assert [c.clip_id for c in back] == [i for i, _ in rows if i != "100-long-0001"]
    assert back == [c for c in load(folder, tmp_path) if c.clip_id != "100-long-0001"]
    assert {p: _sha(p) for p in folder.rglob("*") if p.is_file()} == before


def test_cli_builds_a_tsv_input_only(tmp_path):
    # TSV-18 (dec. 2 CLI): --tsv-input/--name/--license/--split write only <name>'s
    # manifest and meta (no FLEURS or TVSpeech build is attempted)
    folder = make_tsv_input(tmp_path)
    rc = mod("data.build").main(["--data-root", str(tmp_path), "--tsv-input", str(folder),
                                 "--name", "my_set", "--license", "CC0", "--split", "dev"])
    assert rc == 0
    mdir = mod("data.manifest").manifest_dir(tmp_path)
    assert sorted(p.name for p in mdir.iterdir()) == ["my_set.jsonl", "my_set.meta.json"]
    clips = mod("data.manifest").read_manifest(mdir / "my_set.jsonl")
    assert {(c.dataset, c.license, c.split) for c in clips} == {("my_set", "CC0", "dev")}


def test_cli_tsv_and_audio_dir_options(tmp_path):
    # TSV-19 (dec. 2 --tsv, --audio-dir)
    folder = make_tsv_input(tmp_path, audio_dir="wavs", tsv_name="a.tsv")
    (folder / "b.tsv").write_bytes(b"other\t1 2 3\n")
    rc = mod("data.build").main(["--data-root", str(tmp_path), "--tsv-input", str(folder),
                                 "--name", "my_set", "--tsv", "a.tsv", "--audio-dir", "wavs"])
    assert rc == 0
    clips = mod("data.manifest").read_manifest(mod("data.manifest").manifest_path(tmp_path, "my_set"))
    assert [c.clip_id for c in clips] == [i for i, _ in ROWS]


@pytest.mark.parametrize("argv", [["--name", "tvspeech"], ["--name", "fleurs_x"], ["--name", "Bad-Name"], []],
                         ids=["tvspeech", "fleurs_x", "Bad-Name", "no_name"])
def test_cli_refuses_a_bad_or_missing_name_and_writes_nothing(tmp_path, argv):
    # TSV-20 (dec. 2): the name rule holds at the CLI, and --name is required
    folder = make_tsv_input(tmp_path)
    try:
        rc = mod("data.build").main(["--data-root", str(tmp_path), "--tsv-input", str(folder), *argv])
    except SystemExit as e:
        rc = e.code
    except ValueError:
        rc = "ValueError"
    assert rc not in (0, None)
    assert not (tmp_path / "interim").exists()


def test_dataset_all_is_unchanged(tmp_path):
    # TSV-21 (dec. 2): --dataset keeps fleurs_th_th|tvspeech|all, and `all` means only
    # those two builders; a TSV input name is not a --dataset choice
    build = mod("data.build")
    assert set(build.BUILDERS) == {mod("data.fleurs").DATASET, mod("data.tvspeech").DATASET}
    with pytest.raises(SystemExit) as e:
        build.main(["--data-root", str(tmp_path), "--dataset", "partial_gigaspeech2"])
    assert e.value.code == 2


# ---- run-time path, on existing functions only (dec. 3) -----------------------------------
def test_a_tsv_input_takes_the_written_digit_path_and_has_no_group_key(tmp_path):
    # TSV-22 (dec. 3): eval.run sends only dataset == run.TVSPEECH to the spoken path and
    # gates only names starting "fleurs"; grouping_key gives None for the clips' dataset;
    # detect_spans finds the digit spans of the loaded transcripts
    folder = make_tsv_input(tmp_path)
    clips = load(folder, tmp_path)
    run, groups, numbers = mod("eval.run"), mod("eval.groups"), mod("numbers")
    for c in clips:
        assert c.dataset != run.TVSPEECH
        assert not c.dataset.startswith("fleurs")
        assert groups.grouping_key(c.dataset) is None
    by_id = {c.clip_id: c for c in clips}
    spans = numbers.detect_spans(numbers.prenormalize(by_id["100-abc-0001"].transcript))
    assert any("1,250" in s.text for s in spans)


# ---- the real folder (data/raw/partial-gigaspeech2; read only) ----------------------------
@pytest.mark.data
def test_real_partial_gigaspeech2(data_path):
    # TSV-23 (`data`; 0006 Evidence, dec. 3): 8,305 clips, 0 over 30 s, all 16 kHz mono;
    # dataset partial_gigaspeech2; TSV ids match the WAV names 1:1 and the clip ids;
    # loaded without writing anything
    import soundfile as sf

    folder = data_path / "raw" / "partial-gigaspeech2"
    if not folder.is_dir():
        pytest.skip("data/raw/partial-gigaspeech2 not found")
    (tsv,) = sorted(folder.glob("*.tsv"))
    ids = [line.split("\t", 1)[0] for line in tsv.read_text(encoding="utf-8").splitlines()]
    wav_stems = sorted(p.stem for p in (folder / "matched_audio").iterdir() if p.suffix == ".wav")
    assert len(ids) == 8305 and sorted(ids) == wav_stems
    clips = ti().load_tsv_input(folder, "partial_gigaspeech2", data_path)
    assert [c.clip_id for c in clips] == ids
    assert {c.dataset for c in clips} == {"partial_gigaspeech2"}
    assert {c.sample_rate for c in clips} == {SR}
    assert {c.source_revision for c in clips} == {_sha(tsv)}
    _, dropped = mod("data.clips").drop_long_clips({c.clip_id: c.duration_s for c in clips})
    assert dropped == []
    assert sum(c.duration_s for c in clips) / 3600 == pytest.approx(10.71, abs=0.01)
    assert all(sf.info(str(data_path / c.audio_path)).channels == 1 for c in clips)
