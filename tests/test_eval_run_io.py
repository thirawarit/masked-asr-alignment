"""Score records and run manifest, 0001 §6 and §9 (owner: evaluation-analyst).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.eval.run_io.REQUIRED_RECORD_KEYS: frozenset[str]
        {"dataset", "clip_id", "span_id", "format", "reading", "main",
         "sum_logprob", "n_frames", "n_blank", "n_chars", "sentence_loss",
         "scorer", "dec_span_ce", "dec_n_tokens", "dec_sentence_ce", "dec_prior_subtracted", "bpe_cross"}
        (0002 change 1: each record stores both scores and the scorer)
    write_score_records(run_dir: Path, records: Iterable[Mapping[str, Any]]) -> Path
        One JSON line per candidate. Raises ValueError if a record lacks a required key.
    write_run_manifest(run_dir: Path, *, git_commit: str, model_revisions: Mapping[str, str],
                       eps: float, eps_dec: float, leak_threshold: float,
                       dropped_clip_ids: Sequence[str]) -> Path
        Writes a JSON manifest with exactly those fields (extra fields allowed).
    Both create run_dir if needed and return the path of the file written inside it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from _helpers import mod

RAW_KEYS = {"sum_logprob", "n_frames", "n_blank", "n_chars", "sentence_loss"}  # §6
DEC_KEYS = {"scorer", "dec_span_ce", "dec_n_tokens", "dec_sentence_ce", "dec_prior_subtracted", "bpe_cross"}  # 0002


def io():
    return mod("eval.run_io")


def record(reading: str, **over):
    r = {
        "dataset": "fleurs", "clip_id": "c1", "span_id": "s1", "format": "price",
        "reading": reading, "main": True,
        "sum_logprob": -4.2, "n_frames": 5, "n_blank": 2, "n_chars": 9, "sentence_loss": 31.5,
        "scorer": "ctc", "dec_span_ce": 7.5, "dec_n_tokens": 3, "dec_sentence_ce": 40.1,
        "dec_prior_subtracted": 1.2, "bpe_cross": False,
    }
    r.update(over)
    return r


def test_required_record_keys_cover_all_raw_values():
    # RUN-01: every raw value from §6 is a required field
    keys = set(io().REQUIRED_RECORD_KEYS)
    assert RAW_KEYS <= keys
    assert {"dataset", "clip_id", "span_id", "format", "reading", "main"} <= keys
    assert DEC_KEYS <= keys  # RUN-06 (0002 changes 1-2, 4)


def test_score_records_one_line_per_candidate(tmp_path):
    # RUN-02
    run_dir = tmp_path / "runs" / "r1"
    path = io().write_score_records(run_dir, [record("digit"), record("cardinal"), record("digit_o", main=False)])
    assert path.parent == run_dir
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    parsed = [json.loads(line) for line in lines]
    assert [p["reading"] for p in parsed] == ["digit", "cardinal", "digit_o"]
    for p in parsed:
        assert RAW_KEYS | DEC_KEYS <= set(p)
    assert parsed[0]["sum_logprob"] == pytest.approx(-4.2)


@pytest.mark.parametrize("key", ["n_blank", "scorer", "dec_span_ce"])
def test_score_record_missing_raw_value_is_rejected(tmp_path, key):
    # RUN-03
    bad = record("digit")
    del bad[key]
    with pytest.raises(ValueError):
        io().write_score_records(tmp_path / "r", [record("cardinal"), bad])


def test_run_manifest_fields(tmp_path):
    # RUN-04: git commit, model revisions, ε, leak threshold, dropped clip ids (§9)
    revs = {
        "typhoon-ai/typhoon-whisper-medium": "945a87c38a2a6390e43dbca1d09c060fd4c00bc2",
        "typhoon-ai/typhoon-whisper-medium-ctc": "da0a5a6988bc2f5fad6435632efba487e79e986c",
    }
    run_dir = tmp_path / "runs" / "r2"
    path = io().write_run_manifest(
        run_dir,
        git_commit="97c411c",
        model_revisions=revs,
        eps=0.02,
        eps_dec=0.5,
        leak_threshold=0.5,
        dropped_clip_ids=["15562179679913201884", "3780780496767811701"],
    )
    assert path.parent == run_dir
    man = json.loads(path.read_text(encoding="utf-8"))
    assert man["git_commit"] == "97c411c"
    assert man["model_revisions"] == revs
    assert man["eps"] == pytest.approx(0.02)
    assert man["eps_dec"] == pytest.approx(0.5)  # 0002 change 5
    assert man["leak_threshold"] == pytest.approx(0.5)
    assert man["dropped_clip_ids"] == ["15562179679913201884", "3780780496767811701"]


def test_records_and_manifest_are_different_files(tmp_path):
    # RUN-05
    a = io().write_score_records(tmp_path, [record("digit")])
    b = io().write_run_manifest(
        tmp_path, git_commit="x", model_revisions={}, eps=0.02, eps_dec=0.5, leak_threshold=0.5,
        dropped_clip_ids=[],
    )
    assert a != b and a.exists() and b.exists()


# ---- Phase B of the eval build: PLAN-16, extra fields, reading records back ---------------
def _manifest(tmp_path, **kw):
    return io().write_run_manifest(
        tmp_path / "run", git_commit="abc", model_revisions={}, eps=0.02, eps_dec=0.5,
        leak_threshold=0.5, dropped_clip_ids=[], **kw,
    )


def test_run_manifest_records_the_data_manifest_sha256(tmp_path):
    # RUN-07 (PLAN-16; §9, lead answer Phase B Q3): {dataset: {"path", "sha256"}},
    # the sha256 recomputed here independently of run_io
    import hashlib

    data_man = tmp_path / "interim" / "manifests" / "tvspeech.jsonl"
    data_man.parent.mkdir(parents=True)
    data_man.write_text('{"clip_id": "a", "transcript": "ห้าสิบบาท"}\n', encoding="utf-8")
    path = _manifest(tmp_path, data_manifests={"tvspeech": data_man})
    man = json.loads(path.read_text(encoding="utf-8"))
    entry = man["data_manifests"]["tvspeech"]
    assert entry["sha256"] == hashlib.sha256(data_man.read_bytes()).hexdigest()
    assert Path(entry["path"]) == data_man
    assert io().sha256_file(data_man) == entry["sha256"]


def test_run_manifest_extra_fields_cannot_overwrite_the_spec_fields(tmp_path):
    # RUN-08 (§9): `extra=` adds fields; it may not replace ε, the commit, ...
    path = _manifest(tmp_path, extra={"constants": {"EPS": 0.02}, "weights": {}})
    man = json.loads(path.read_text(encoding="utf-8"))
    assert man["constants"] == {"EPS": 0.02} and man["weights"] == {}
    for key in ("eps", "git_commit", "dropped_clip_ids", "data_manifests"):
        with pytest.raises(ValueError):
            _manifest(tmp_path, extra={key: "overwritten"})


def test_file_names_are_public(tmp_path):
    # RUN-09: the writers use the public file names
    assert io().write_score_records(tmp_path, [record("digit")]).name == io().SCORES_FILENAME
    assert _manifest(tmp_path).name == io().MANIFEST_FILENAME
    assert io().SCORES_FILENAME != io().MANIFEST_FILENAME


def _span_record(reading, main=True, **over):
    r = record(reading, main=main, span_score=-1.0, per_char=-0.5, dec_mean_ce=2.5,
               digit_leak=False, latin_adjacent=False, multi_span=False, single_digit=False,
               label=None, span_bpe_cross=False)
    r.update(over)
    return r


def test_records_read_back_into_span_results(tmp_path):
    # RUN-10: read_score_records + span_results_from_records rebuild one SpanResult
    # per span from its main pair; variants are ignored
    recs = [
        _span_record("digit", span_score=-1.2, dec_span_ce=9.0),
        _span_record("cardinal", span_score=-0.9, dec_span_ce=7.0),
        _span_record("digit_o", main=False, span_score=-5.0),
    ]
    path = io().write_score_records(tmp_path, recs)
    back = io().read_score_records(path)
    assert len(back) == 3
    (r,) = io().span_results_from_records(back)
    assert (r.clip_id, r.span_id, r.format, r.scorer) == ("c1", "s1", "price", "ctc")
    assert r.span_score_digit == pytest.approx(-1.2) and r.span_score_cardinal == pytest.approx(-0.9)
    assert r.dec_ce_digit == pytest.approx(9.0) and r.dec_ce_cardinal == pytest.approx(7.0)


def test_records_without_a_main_pair_are_refused(tmp_path):
    # RUN-11: a span needs exactly one main digit and one main cardinal record
    with pytest.raises(ValueError):
        io().span_results_from_records([_span_record("digit")])
    with pytest.raises(ValueError):
        io().span_results_from_records([_span_record("digit"), _span_record("digit"), _span_record("cardinal")])


def test_read_score_records_refuses_a_record_without_required_keys(tmp_path):
    # RUN-12
    bad = record("digit")
    del bad["sentence_loss"]
    p = tmp_path / "scores.jsonl"
    p.write_text(json.dumps(bad) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        io().read_score_records(p)
