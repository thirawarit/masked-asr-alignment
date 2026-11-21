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
