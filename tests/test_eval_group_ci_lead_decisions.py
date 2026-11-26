"""Phase B tests for three lead decisions on the 0004 decision 3 build (2026-11-26).

The build (`evaluation-analyst/group-ci-build`) declared deviations from the
proposed interface. research-lead accepted three of them, within the accepted
text, and qa pins them here:

1. The re-summary document carries extra provenance keys: manifest,
   manifest_sha256, run_git_commit, git_commit, git_dirty, min_groups_for_ci,
   min_decoder_spans_for_ci (RGRP-19).
2. A run whose run_manifest.json records no sha256 for its dataset's manifest
   is refused, because it cannot be checked (0001 §9; 0004 §5.2) (RGRP-20).
3. The run driver derives the group keys from the whole clip manifest, so a bad
   id anywhere stops the run, also with `clip_ids` or `limit`, before the model
   is loaded (fail fast on a bad manifest; 0004 §5.2) (RGRP-21, RGRP-22; control
   RGRP-23).

Uses the fake model of tests/test_eval_run.py (no model, no data).
"""

from __future__ import annotations

import hashlib
import json

import pytest

from _helpers import mod
from test_eval_run import FLEURS, TV_PASS, T_CARD, Fake
from test_eval_run_groups import TV_IDS, TV_RULE, _doc, _tree

PROVENANCE_KEYS = {
    "manifest", "manifest_sha256", "run_git_commit", "git_commit", "git_dirty",
    "min_groups_for_ci", "min_decoder_spans_for_ci",
}
PROPOSED_KEYS = {
    "dataset", "run_dir", "grouping_key", "eps", "eps_dec", "n_resamples", "seed", "n_results",
    "summary", "group_ci",
}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return Fake(tmp_path, monkeypatch)


def rs():
    return mod("eval.resummarize")


def _tv(fake):
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS)
    return man, fake.run(man, "out_tv")


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---- lead decision 1: provenance keys in the re-summary document ----------------------------------
def test_resummary_document_records_its_provenance(fake):
    # RGRP-19 (lead decision 1; 0001 §9): the document holds the proposed keys and the
    # accepted provenance keys; the manifest path and sha256 are the ones checked against
    # run_manifest.json, run_git_commit is the run's commit, and the two cut-offs are 10
    man, out = _tv(fake)
    target = fake.tmp / "resum.json"
    doc = rs().resummarize(out.out_dir, man, target)
    assert PROPOSED_KEYS | PROVENANCE_KEYS <= set(doc)
    run_doc = _doc(out)
    run_man = json.loads(out.files["manifest"].read_text(encoding="utf-8"))
    assert doc["run_dir"] == str(out.out_dir)
    assert doc["manifest"] == str(man)
    assert doc["manifest_sha256"] == _sha(man) == run_man["data_manifests"]["tvspeech"]["sha256"]
    assert doc["run_git_commit"] == run_doc["git_commit"]
    assert isinstance(doc["git_commit"], str) and doc["git_commit"]
    assert doc["git_dirty"] in (True, False, None)
    m = mod("eval.metrics")
    assert doc["min_groups_for_ci"] == m.MIN_GROUPS_FOR_CI == 10
    assert doc["min_decoder_spans_for_ci"] == m.MIN_DECODER_SPANS_FOR_CI == 10
    assert json.loads(target.read_text(encoding="utf-8"))["manifest_sha256"] == doc["manifest_sha256"]


# ---- lead decision 2: no recorded sha256 -> refused -----------------------------------------------
def _drop_sha(run_man: dict) -> None:
    del run_man["data_manifests"]["tvspeech"]["sha256"]


def _null_sha(run_man: dict) -> None:
    run_man["data_manifests"]["tvspeech"]["sha256"] = None


def _drop_entry(run_man: dict) -> None:
    del run_man["data_manifests"]["tvspeech"]


def _drop_section(run_man: dict) -> None:
    del run_man["data_manifests"]


@pytest.mark.parametrize("edit", [_drop_sha, _null_sha, _drop_entry, _drop_section],
                         ids=["no-sha256", "sha256-null", "no-dataset-entry", "no-data_manifests"])
def test_resummarize_refuses_a_run_with_no_recorded_manifest_sha256(fake, edit):
    # RGRP-20 (lead decision 2; 0001 §9; 0004 §5.2): with no sha256 recorded for the
    # run's dataset the manifest cannot be checked, so the re-summary is refused; nothing
    # is written to `out` and the run folder is not changed
    man, out = _tv(fake)
    path = out.files["manifest"]
    run_man = json.loads(path.read_text(encoding="utf-8"))
    edit(run_man)
    path.write_text(json.dumps(run_man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    before = _tree(out.out_dir)
    target = fake.tmp / "resum" / "x.json"
    with pytest.raises(ValueError):
        rs().resummarize(out.out_dir, man, target)
    assert not target.exists()
    assert not target.with_name(target.name + ".tmp").exists()
    assert _tree(out.out_dir) == before


# ---- lead decision 4: group keys from the whole manifest ------------------------------------------
def _no_model_load(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("the manifest's group keys must be checked before the model is loaded")

    monkeypatch.setattr(mod("align.model"), "load_model_a", boom)


GOOD_TV = "_uoazRjhG_I_100_200"


@pytest.mark.parametrize("select", [{"clip_ids": [GOOD_TV]}, {"limit": 1}], ids=["clip_ids", "limit"])
def test_a_bad_tvspeech_id_anywhere_stops_a_selected_run_before_the_model(fake, monkeypatch, select):
    # RGRP-21 (lead decision 4; 0004 §5.2): the bad id is not among the selected clips
    # (it is last in the manifest), yet the run raises ValueError before the model loads
    # and writes no run folder
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS | {"t_card": TV_PASS[T_CARD]})
    assert list(TV_IDS)[0] == GOOD_TV
    _no_model_load(monkeypatch)
    with pytest.raises(ValueError):
        fake.run(man, "out_tv_bad", **select)
    assert not (fake.tmp / "out_tv_bad").exists()


def test_a_fleurs_clip_without_a_sentence_id_anywhere_stops_a_selected_run(fake, monkeypatch):
    # RGRP-22 (lead decision 4; 0004 §5.2): the same for a FLEURS clip with no
    # fleurs_sentence_id that is not selected; a control run of the same selection on a
    # complete manifest succeeds, so the ValueError comes from the unselected clip
    sids = {cid: f"sent-{cid}" for cid in FLEURS}
    good = fake.manifest("fleurs_ok", "fleurs_th_th", FLEURS, sentence_ids=sids)
    ok = fake.run(good, "out_fleurs_ok", clip_ids=["f_room"])
    assert {r.clip_id for r in ok.results} == {"f_room"}
    assert _doc(ok)["group_ci"]["overall"]["n_groups"] == 1
    bad = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS, sentence_ids=sids | {"f_none": None})
    _no_model_load(monkeypatch)
    with pytest.raises(ValueError):
        fake.run(bad, "out_fleurs_bad", clip_ids=["f_room"])
    assert not (fake.tmp / "out_fleurs_bad").exists()


def test_the_selected_tvspeech_run_on_a_clean_manifest_uses_the_rule(fake):
    # RGRP-23 (control for RGRP-21): the same selection on a manifest without the bad id
    # runs, with the TVSpeech rule recorded and one group
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS)
    out = fake.run(man, "out_tv_sel", clip_ids=[GOOD_TV])
    doc = _doc(out)
    assert doc["grouping_key"] == TV_RULE
    assert doc["group_ci"]["overall"]["n_groups"] == 1
