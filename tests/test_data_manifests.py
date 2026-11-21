"""Built data on disk matches the raw sources, 0001 §2 and §9 (owner: data-curator; PLAN-13).

All tests are marked `data`. They read `<data root>/raw/` and the outputs of
`python -m masked_asr_alignment.data.build`, without changing anything:
    interim/fleurs_th_th/{test,dev}/*.wav
    interim/manifests/{fleurs_th_th,tvspeech}.jsonl and .meta.json
The layout follows the lead decisions recorded in docs/quality/catalog.md:
FLEURS transcripts are TSV column 3, unchanged; TVSpeech audio stays inside
the parquet file, addressed by `audio_row`.

The raw TSVs are split on tab characters here, without the csv module, so
these checks are independent of the loader's parsing.
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import pytest
import soundfile as sf

pytestmark = pytest.mark.data

FLEURS_REVISION = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
TVSPEECH_REVISION = "b5cca17eb2933e96badabb96531545ed1f1bc318"
SPLITS = ("test", "dev")
TV_PARQUET = "raw/tvspeech/data/test-00000-of-00001.parquet"


# ---- helpers ---------------------------------------------------------------------------
def raw_tsv_rows(data_path: Path) -> dict[str, list[str]]:
    """clip id `<split>/<file>` -> the 7 raw TSV columns."""
    out = {}
    for split in SPLITS:
        tsv = data_path / "raw" / "fleurs_th_th" / "data" / "th_th" / f"{split}.tsv"
        for line in tsv.read_bytes().decode("utf-8").split("\n"):
            if line:
                cols = line.split("\t")
                assert len(cols) == 7, (tsv, cols[:2])
                out[f"{split}/{cols[1]}"] = cols
    return out


def read_jsonl(path: Path) -> list[dict]:
    assert path.is_file(), f"missing {path}: run the data build first"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def read_json(path: Path) -> dict:
    assert path.is_file(), f"missing {path}: run the data build first"
    return json.loads(path.read_text(encoding="utf-8"))


def manifests(data_path: Path) -> Path:
    return data_path / "interim" / "manifests"


def hf_metadata(local_dir: Path, rel: str) -> tuple[str, str]:
    """(commit, etag) written by `hf download --local-dir` for `rel`."""
    lines = (local_dir / ".cache" / "huggingface" / "download" / f"{rel}.metadata").read_text(
        encoding="utf-8"
    ).splitlines()
    return lines[0].strip(), lines[1].strip().strip('"')


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


@pytest.fixture(scope="module")
def tsv(data_path):
    return raw_tsv_rows(data_path)


@pytest.fixture(scope="module")
def data_path():
    # module-scoped copy of conftest's fixture
    from conftest import data_dir

    p = data_dir()
    if p is None:
        pytest.skip("data/ not found")
    return p


# ---- FLEURS: extraction ------------------------------------------------------------------
@pytest.mark.parametrize("split", SPLITS)
def test_extracted_split_matches_its_tsv(data_path, tsv, split):
    # MAN-01 (§2): the extracted files are exactly the TSV's file names, all regular files
    d = data_path / "interim" / "fleurs_th_th" / split
    assert d.is_dir(), f"missing {d}: run the data build first"
    entries = sorted(d.iterdir())
    assert not [e.name for e in entries if e.is_symlink() or not e.is_file()]
    names = [e.name for e in entries]
    expected = sorted(k.split("/", 1)[1] for k in tsv if k.startswith(split + "/"))
    assert len(names) == len(expected)
    assert names == expected


def test_extracted_tree_holds_only_the_splits(data_path):
    # MAN-02: nothing else was extracted next to the split folders (markers allowed)
    top = data_path / "interim" / "fleurs_th_th"
    dirs = sorted(p.name for p in top.iterdir() if not p.name.startswith("."))
    assert dirs == sorted(SPLITS)
    assert not [p.name for p in top.iterdir() if p.name.startswith(".partial")]


# ---- FLEURS: manifest vs raw ---------------------------------------------------------------
@pytest.fixture(scope="module")
def fleurs(data_path):
    return read_jsonl(manifests(data_path) / "fleurs_th_th.jsonl")


@pytest.fixture(scope="module")
def fleurs_meta(data_path):
    return read_json(manifests(data_path) / "fleurs_th_th.meta.json")


def test_fleurs_kept_and_dropped_partition_the_tsv(fleurs, fleurs_meta, tsv):
    # MAN-03 (§2, decision 4): kept = TSV rows <= 30 s, dropped = rows > 30 s, no overlap
    kept = [r["clip_id"] for r in fleurs]
    assert len(kept) == len(set(kept)) == 1447
    long = {k: int(c[5]) / 16000 for k, c in tsv.items() if int(c[5]) / 16000 > 30}
    dropped = {d["clip_id"]: d["duration_s"] for d in fleurs_meta["dropped"]}
    assert set(dropped) == set(long) and len(dropped) == 13
    for k, v in dropped.items():
        assert v == pytest.approx(long[k])
    assert not set(kept) & set(dropped)
    assert set(kept) | set(dropped) == set(tsv)


def test_fleurs_meta_counts(fleurs, fleurs_meta, tsv):
    # MAN-04 (§9): counts, per split, pinned revision, licence
    m = fleurs_meta
    assert (m["n_clips_source"], m["n_clips_kept"], m["n_clips_dropped"]) == (len(tsv), len(fleurs), 13)
    for split in SPLITS:
        src = sum(1 for k in tsv if k.startswith(split + "/"))
        kept = sum(1 for r in fleurs if r["clip_id"].startswith(split + "/"))
        assert m["per_split"][split] == {"source": src, "kept": kept, "dropped": src - kept}
    assert m["source_revision"] == FLEURS_REVISION
    assert m["license"] == "CC-BY-4.0"
    assert m["max_duration_kept_s"] <= 30.0


def test_fleurs_transcripts_are_raw_column_3_byte_for_byte(fleurs, tsv):
    # MAN-05 (lead decision): transcript = TSV column 3 unchanged; column 4 kept beside it
    bad3 = [r["clip_id"] for r in fleurs if r["transcript"] != tsv[r["clip_id"]][2]]
    bad4 = [r["clip_id"] for r in fleurs if r["fleurs_transcription"] != tsv[r["clip_id"]][3]]
    assert not bad3, bad3[:5]
    assert not bad4, bad4[:5]


def test_fleurs_records_match_tsv_and_wav_headers(data_path, fleurs, tsv):
    # MAN-06: duration and samples from the TSV, and every WAV header agrees
    root = data_path.resolve()
    bad = []
    for r in fleurs:
        cols = tsv[r["clip_id"]]
        p = (data_path / r["audio_path"]).resolve()
        info = sf.info(str(p))
        ok = (
            root in p.parents
            and p.is_file()
            and not (data_path / r["audio_path"]).is_symlink()
            and r["n_samples"] == int(cols[5]) == info.frames
            and r["sample_rate"] == info.samplerate == 16000
            and info.channels == 1
            and r["duration_s"] == pytest.approx(int(cols[5]) / 16000)
            and r["license"] == "CC-BY-4.0"
            and r["source_revision"] == FLEURS_REVISION
        )
        if not ok:
            bad.append(r["clip_id"])
    assert not bad, bad[:5]


def test_fleurs_sources_match_the_pinned_download(data_path, fleurs_meta):
    # MAN-07 (§9, 0000): every recorded source is the pinned revision; TSV sha256
    # recomputed here, tarball sha256 equal to the Hub LFS oid
    local = data_path / "raw" / "fleurs_th_th"
    for split in SPLITS:
        rec = fleurs_meta["sources"][split]
        for kind in ("tar", "tsv"):
            src = rec[kind]
            commit, etag = hf_metadata(local, src["file"])
            assert src["revision"] == commit == FLEURS_REVISION
            assert src["bytes"] == (local / src["file"]).stat().st_size
            if kind == "tar":
                assert src["sha256"] == etag
            else:
                assert src["sha256"] == sha256(local / src["file"])


# ---- TVSpeech: manifest vs parquet -----------------------------------------------------------
@pytest.fixture(scope="module")
def tvspeech(data_path):
    return read_jsonl(manifests(data_path) / "tvspeech.jsonl")


@pytest.fixture(scope="module")
def tv_table(data_path):
    pq = pytest.importorskip("pyarrow.parquet")
    return pq.read_table(str(data_path / TV_PARQUET), columns=["audio_id", "sentence", "audio"])


def test_tvspeech_meta(tvspeech, data_path):
    # MAN-08 (§2, §9): 570 kept, none dropped, licence version unknown, pinned revision
    m = read_json(manifests(data_path) / "tvspeech.meta.json")
    assert (m["n_clips_source"], m["n_clips_kept"], m["n_clips_dropped"]) == (570, 570, 0)
    assert len(tvspeech) == 570 and m["dropped"] == []
    assert m["license"] == "CC-BY, version unknown"
    assert m["source_revision"] == TVSPEECH_REVISION
    src = m["sources"]["parquet"]
    commit, etag = hf_metadata(data_path / "raw" / "tvspeech", src["file"])
    assert src["revision"] == commit == TVSPEECH_REVISION
    assert src["sha256"] == etag


def test_tvspeech_records_match_the_parquet_rows(tvspeech, tv_table):
    # MAN-09 (lead decision): each record addresses its parquet row; id and
    # transcript are the row's audio_id and sentence, unchanged
    ids = tv_table.column("audio_id").to_pylist()
    sentences = tv_table.column("sentence").to_pylist()
    assert sorted(r["audio_row"] for r in tvspeech) == list(range(len(ids)))
    bad = [r["clip_id"] for r in tvspeech
           if ids[r["audio_row"]] != r["clip_id"] or sentences[r["audio_row"]] != r["transcript"]]
    assert not bad, bad[:5]
    assert {r["audio_path"] for r in tvspeech} == {TV_PARQUET}
    assert {r["license"] for r in tvspeech} == {"CC-BY, version unknown"}


def test_tvspeech_durations_match_the_embedded_audio(tvspeech, tv_table):
    # MAN-10: samples, rate and duration agree with each embedded WAV header; all <= 30 s
    audio = tv_table.column("audio").combine_chunks().field("bytes")
    bad = []
    for r in tvspeech:
        info = sf.info(io.BytesIO(audio[r["audio_row"]].as_py()))
        if not (info.frames == r["n_samples"] and info.samplerate == r["sample_rate"]
                and info.channels == 1
                and r["duration_s"] == pytest.approx(info.frames / info.samplerate)
                and r["duration_s"] <= 30.0):
            bad.append(r["clip_id"])
    assert not bad, bad[:5]
