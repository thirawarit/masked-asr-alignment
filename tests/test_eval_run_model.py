"""End-to-end runs of `eval.run` with the real model (all `model`).

- PLAN-03 (`synthetic`): the 6 TTS fixtures through the whole driver. The
  fixtures are sanity checks, never evidence (0001 decision 5).
- A short TVSpeech run (`data`): the first 12 clips of the manifest, enough to
  check summary.json, the counted exclusions and the prior-check fields. It is
  not a full TVSpeech run (Stage 5 needs its own go-ahead).

**[DECIDE] PLAN-03 pass criterion (qa proposal, Phase B of the eval build).**
The established sanity result is combined 6/6 and CTC alone 5/6 (its miss is
the cardinal-spoken year, which the leak detector flags). Proposed:
1. every fixture is scored: one span per clip, of the fixture's format, holding
   the written number, with no counted exclusion apart from `bpe_cross`;
2. the combined scorer (0002 change 1) picks the known reading on all 6, with no tie;
3. CTC alone misses only on `digit_leak` spans, which the decoder decides, and
   on at most 1 of the 6.
The decoder-alone count is printed for the report but not asserted.

Every output goes to tmp_path; the test checks that nothing under the data
root changes. The model tests run serially; they peak at about 4.4 GB.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from _edge_helpers import model_a_kw
from _helpers import mod

pytestmark = pytest.mark.model

_CACHE: dict[str, object] = {}


def _snapshot(root: Path) -> dict[str, tuple[int, int]]:
    """Every file under the data root that a run could touch, with size and mtime (not hashed: GBs)."""
    out = {}
    for p in root.rglob("*"):
        if p.is_file():
            st = p.stat()
            out[p.relative_to(root).as_posix()] = (st.st_size, st.st_mtime_ns)
    return out


def _tts_run(tmp_path_factory, data_path):
    """One driver run over the 6 fixtures, shared by the tests in this file."""
    if "tts" not in _CACHE:
        fixtures = mod("data.fixtures").load_tts_fixtures(data_path)
        base = tmp_path_factory.mktemp("plan03")
        man = base / "tts_kanya.jsonl"
        mod("data.manifest").write_manifest(man, [f.as_clip() for f in fixtures])
        before = (_snapshot(data_path), (data_path / "runs").exists())
        out = mod("eval.run").run_dataset(man, base / "out", data_root=data_path, **model_a_kw())
        _CACHE["tts"] = (fixtures, man, out, before, (_snapshot(data_path), (data_path / "runs").exists()))
    return _CACHE["tts"]


@pytest.mark.synthetic
def test_plan03_tts_fixtures_end_to_end(tmp_path_factory, data_path, models_path, monkeypatch):
    # PLAN-03 -> E2E-01 ([DECIDE] criterion in the module docstring; §2, 0002 evidence)
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    fixtures, _, out, _, _ = _tts_run(tmp_path_factory, data_path)
    metrics, c = mod("eval.metrics"), mod("constants")
    by_id = {f.clip_id: f for f in fixtures}
    assert sorted(r.clip_id for r in out.results) == sorted(by_id)
    counted = {k: v["overall"] for k, v in out.exclusions["counts"].items() if v["overall"]}
    assert set(counted) <= {"bpe_cross"}, counted
    combined = ctc = dec = 0
    ctc_misses = []
    for r in out.results:
        f = by_id[r.clip_id]
        assert r.format == f.format and r.span_id == "s0"
        w = metrics.winner(r, c.EPS, c.EPS_DEC)
        w_ctc = metrics.span_winner(metrics.delta(r), c.EPS)
        w_dec = metrics.span_winner(metrics.decoder_delta(r), c.EPS_DEC)
        combined += w == f.truth
        ctc += w_ctc == f.truth
        dec += w_dec == f.truth
        if w_ctc != f.truth:
            ctc_misses.append((r.clip_id, r.digit_leak))
    print(f"PLAN-03: combined {combined}/6, CTC alone {ctc}/6, decoder alone {dec}/6, CTC misses {ctc_misses}")
    assert combined == 6
    assert all(leak for _, leak in ctc_misses), ctc_misses
    assert len(ctc_misses) <= 1


@pytest.mark.synthetic
def test_plan03_run_files_and_manifest(tmp_path_factory, data_path, models_path, monkeypatch):
    # E2E-02 (§9; PLAN-16; lead decision on qa N3): the 4 files in out_dir; nothing
    # under the data root changes; the weights sha256 and revisions are the real
    # download records'; the data manifest sha256 matches the file
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    _, man, out, before, after = _tts_run(tmp_path_factory, data_path)
    assert after == before  # same files, sizes and mtimes; data/runs/ not created
    assert {p.name for p in out.out_dir.iterdir()} == {
        "scores.jsonl", "exclusions.jsonl", "summary.json", "run_manifest.json"}
    c, amodel = mod("constants"), mod("align.model")
    m = json.loads(out.files["manifest"].read_text(encoding="utf-8"))
    for repo, dirname, fname, rev in (
        (c.ENCODER_ID, amodel.ENCODER_DIRNAME, "model.safetensors", c.ENCODER_REVISION),
        (c.HEAD_ID, amodel.HEAD_DIRNAME, "head.safetensors", c.HEAD_REVISION),
    ):
        record = (models_path / dirname / ".cache" / "huggingface" / "download" / f"{fname}.metadata")
        lines = record.read_text(encoding="utf-8").splitlines()
        assert m["weights"][repo]["revision"] == lines[0].strip() == rev
        assert m["weights"][repo]["sha256"] == lines[1].strip()
        assert len(m["weights"][repo]["sha256"]) == 64
    assert m["data_manifests"]["tts_kanya"]["sha256"] == hashlib.sha256(man.read_bytes()).hexdigest()
    assert m["dtype"] == "float32"


@pytest.mark.data
def test_tvspeech_subset_summary_and_prior_check_fields(tmp_path, data_path, models_path, monkeypatch):
    # E2E-03 (0002 ch. 6, cl. 4; 0003 dec. 4; lead decision 2) on a real driver run:
    # single-digit counts in summary.json are the true counts, approximations are
    # counted under "n/a", the prior check is reported with its stop flag, and the
    # run writes only to tmp_path
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    manifest = data_path / "interim" / "manifests" / "tvspeech.jsonl"
    before = (_snapshot(data_path), (data_path / "runs").exists())
    out = mod("eval.run").run_dataset(manifest, tmp_path / "tv", data_root=data_path, limit=12, **model_a_kw())
    assert (_snapshot(data_path), (data_path / "runs").exists()) == before
    doc = json.loads(out.files["summary"].read_text(encoding="utf-8"))
    assert doc["exclusions"]["clips"]["n_selected"] == 12
    assert doc["exclusions"]["clips"]["n_manifest"] == 570
    counts = doc["exclusions"]["counts"]
    assert set(counts["approximation"]) <= {"n/a", "overall"}
    assert "stop" in doc["prior_check"] and "flag" in doc["prior_check"]
    assert all(r.label in ("digit", "cardinal") for r in out.results)
    sd = counts["single_digit"]
    assert sd["overall"] > 0  # the first 12 clips hold single-digit spans
    shown = {g: s["n_single_digit"] for g, s in doc["summary"].items() if "n_single_digit" in s}
    assert shown == {g: sd.get(g, 0) for g in shown}
