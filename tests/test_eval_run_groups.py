"""Group-level CIs in the run files, and re-summarizing a recorded run (0004 decision 3, §3).

0004 decision 3 and the order of work: TVSpeech is re-reported with both CIs,
and "the recorded scores can be re-summarized without re-aligning". The run
driver records the grouping key per dataset in summary.json.

Uses the fake model of tests/test_eval_run.py (no model, no data), except the
`data` test at the end, which re-summarizes the recorded run
`20261125-tvspeech-full-b69f3be` read-only and writes only to tmp_path.

0004 §5.2 (lead decisions): a separate `group_ci` section; re-summarize refuses
a changed manifest; a TVSpeech id off the pattern or a FLEURS clip without a
sentence id raises; a dataset without a key gets no group CI; groups in order
of first appearance, held to the exact [0.754, 0.960].

Proposed interface (docs/quality/catalog.md; a proposal for research-lead):
- `summary.json` adds `grouping_key` (`eval.groups.grouping_key(dataset)`) and
  `group_ci` (`metrics.group_cis(results, group_keys(manifest clips), eps,
  eps_dec, n_resamples, seed)`; both None for a dataset without a key).
  `summary` (the clip-level table) is unchanged. The run manifest's
  `constants` add `MIN_GROUPS_FOR_CI`.
- `RunOutcome` adds `group_ci: dict | None = None`.
- `masked_asr_alignment.eval.resummarize`:
    resummarize(run_dir, manifest, out, *, overwrite=False) -> dict
        Reads `scores.jsonl`, `summary.json` (eps, eps_dec, n_resamples, seed)
        and `run_manifest.json` from `run_dir` and the clip manifest; loads no
        model and aligns nothing; writes the returned document to `out` and
        changes nothing in `run_dir`. Document keys: dataset, run_dir,
        grouping_key, eps, eps_dec, n_resamples, seed, n_results, summary (the
        clip-level `summarize` output, recomputed), group_ci.
        ValueError if a scored clip is not in the manifest, if the manifest is
        of another dataset, or if its sha256 differs from the one recorded in
        run_manifest.json (`data_manifests[dataset].sha256`); FileExistsError if
        `out` exists and not `overwrite`.
    main(argv) -> int     # --run, --manifest, --out (required), --overwrite
"""

from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path

import pytest

from _helpers import mod
from test_eval_run import FLEURS, T_APPROX, T_ARABIC, T_CARD, T_DIG_YEAR, TV_PASS, Fake

TV_RULE = 'clip_id.rsplit("_", 2)[0]'

# The TV_PASS texts under real TVSpeech-style ids: two clips of video _uoazRjhG_I,
# one of 8XnJYCa-h_A, and an approximation-only clip (no span) of 3M_kJC8zJZg.
TV_IDS = {
    "_uoazRjhG_I_100_200": TV_PASS[T_CARD],        # plain, cardinal-spoken 20
    "_uoazRjhG_I_3000_9000": TV_PASS[T_DIG_YEAR],  # date, digit-spoken 2567
    "8XnJYCa-h_A_0_5000": TV_PASS[T_ARABIC],       # plain, cardinal-spoken 200
    "3M_kJC8zJZg_10_20": TV_PASS[T_APPROX],        # no span
}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return Fake(tmp_path, monkeypatch)


def _json(x):
    return json.loads(json.dumps(x))


def _doc(out):
    return json.loads(out.files["summary"].read_text(encoding="utf-8"))


def _tv(fake, **kw):
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS)
    return man, fake.run(man, "out_tv", **kw)


def _group_map(manifest):
    return mod("eval.groups").group_keys(mod("data.manifest").read_manifest(manifest))


def _expected_group_ci(out, manifest, n_resamples=50):
    c = mod("constants")
    return mod("eval.metrics").group_cis(out.results, _group_map(manifest), c.EPS, c.EPS_DEC,
                                         n_resamples=n_resamples, seed=c.BOOTSTRAP_SEED)


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


# ---- summary.json ------------------------------------------------------------------------------
def test_summary_json_records_the_grouping_key_per_dataset(fake):
    # RGRP-01 (0004 §3; lead brief "settings recorded"): the rule used, by dataset
    _, tv = _tv(fake)
    assert _doc(tv)["grouping_key"] == TV_RULE
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS)
    fl = fake.run(man, "out_fleurs")
    assert _doc(fl)["grouping_key"] == "fleurs_sentence_id"


def test_summary_json_holds_the_group_cis_of_the_run(fake):
    # RGRP-02 (0004 decision 3): group_ci is group_cis over the run's results with the
    # keys derived from the manifest, the run's eps, eps_dec, n_resamples and seed;
    # RunOutcome.group_ci is the same
    man, out = _tv(fake)
    doc = _doc(out)
    want = _json(_expected_group_ci(out, man))
    assert doc["group_ci"] == want
    assert _json(out.group_ci) == want


def test_tvspeech_groups_are_source_videos(fake):
    # RGRP-03 (0004 §3): scored clips are 2 of _uoazRjhG_I and 1 of 8XnJYCa-h_A ->
    # overall 2 groups; plain (20 and 200) 2 groups; date (2567) 1 group
    _, out = _tv(fake)
    g = _doc(out)["group_ci"]
    assert {r.clip_id for r in out.results} == set(list(TV_IDS)[:3])
    assert (g["overall"]["n_groups"], g["plain"]["n_groups"], g["date"]["n_groups"]) == (2, 2, 1)


def test_fleurs_groups_are_sentence_ids(fake):
    # RGRP-04 (0004 §3): f_room and f_leak_year read sentence 1001, f_two 1002, f_latin
    # 1003 (latin_adjacent, so no kept span) -> overall 2 groups; plain 1 (f_room);
    # date 1; price 1
    sids = {cid: "9999" for cid in FLEURS} | {"f_room": "1001", "f_leak_year": "1001", "f_two": "1002",
                                             "f_latin": "1003"}
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS, sentence_ids=sids)
    out = fake.run(man, "out_fleurs")
    g = _doc(out)["group_ci"]
    assert (g["overall"]["n_groups"], g["plain"]["n_groups"], g["date"]["n_groups"],
            g["price"]["n_groups"]) == (2, 1, 1, 1)
    assert g == _json(_expected_group_ci(out, man))


def test_the_run_manifest_records_the_group_cut_off(fake):
    # RGRP-15 (§9; 0004 §5.1; qa proposal, like MIN_DECODER_SPANS_FOR_CI in RUND-08): the
    # run manifest's constants include MIN_GROUPS_FOR_CI = 10
    _, out = _tv(fake)
    m = json.loads(out.files["manifest"].read_text(encoding="utf-8"))
    assert m["constants"]["MIN_GROUPS_FOR_CI"] == 10


def test_a_tvspeech_id_off_the_pattern_stops_the_run(fake):
    # RGRP-16 (0004 §5.2): a TVSpeech clip id that does not match ^(.+)_(\d+)_(\d+)$ raises
    # ValueError; it is never grouped by a guessed key
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS | {"t_card": TV_PASS[T_CARD]})
    with pytest.raises(ValueError):
        fake.run(man, "out_tv_bad")


def test_a_fleurs_clip_without_a_sentence_id_stops_the_run(fake):
    # RGRP-17 (0004 §5.2): a FLEURS clip without fleurs_sentence_id raises ValueError
    sids = {cid: f"sent-{cid}" for cid in FLEURS} | {"f_room": None}
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS, sentence_ids=sids)
    with pytest.raises(ValueError):
        fake.run(man, "out_fleurs_bad")


def test_a_dataset_without_a_key_gets_no_group_ci(fake):
    # RGRP-18 (0004 §5.2): the TTS fixtures have no grouping key: summary.json records
    # grouping_key None and group_ci None, RunOutcome.group_ci is None, and the clip-level
    # summary is still written
    man = fake.manifest("tts_kanya", "tts_kanya", {"room20_digit": FLEURS["f_room"]})
    out = fake.run(man, "out_tts")
    doc = _doc(out)
    assert doc["grouping_key"] is None and doc["group_ci"] is None
    assert out.group_ci is None
    assert doc["summary"]["overall"]["win_rate_cardinal_ci"] is not None


def test_the_clip_level_table_in_summary_json_is_unchanged(fake):
    # RGRP-05 (0004 decision 3: the clip CI stays the main one): summary.json's
    # "summary" holds no group key, and apart from the true n_single_digit (RUND-27) it
    # is summarize() over the results; the group CIs are only under "group_ci"
    man, out = _tv(fake)
    doc = _doc(out)
    assert not any("group" in k for row in doc["summary"].values() for k in row)
    c = mod("constants")
    plain = _json(mod("eval.metrics").summarize(out.results, c.EPS, c.EPS_DEC, n_resamples=50,
                                                seed=c.BOOTSTRAP_SEED))
    for row, vals in plain.items():
        got = {k: v for k, v in doc["summary"][row].items() if k not in ("n_single_digit", "n_single_digit_source")}
        assert got == {k: v for k, v in vals.items() if k != "n_single_digit"}


def test_the_manifest_is_not_changed_by_a_run(fake):
    # RGRP-06 (0004 §3 rule (a)): the key is derived; the clip manifest and its meta
    # file are byte-identical after the run
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS)
    before = _tree(man.parent)
    fake.run(man, "out_tv")
    assert _tree(man.parent) == before


# ---- re-summarizing a recorded run ----------------------------------------------------------------
def rs():
    return mod("eval.resummarize")


def _no_model(monkeypatch):
    """After the run: any model, audio or decoder call fails the test."""
    def boom(*a, **k):
        raise AssertionError("re-summarizing must not load a model or align anything")

    monkeypatch.setattr(mod("align.model"), "load_model_a", boom)
    monkeypatch.setattr(mod("data.audio"), "load_audio", boom)
    monkeypatch.setattr(mod("align.emissions"), "clip_log_probs", boom)
    dec = mod("scoring.decoder_score")
    monkeypatch.setattr(dec, "decoder_token_logprobs", boom)
    monkeypatch.setattr(dec, "token_char_offsets", boom)


def test_resummarize_rebuilds_both_cis_from_the_records(fake, monkeypatch):
    # RGRP-07 (0004 consequences, step 4): scores.jsonl + the manifest give the same group
    # CIs and the same clip-level summary as the run, with no model; the run's settings
    # are used and recorded; the document is written to `out`; run_dir is unchanged
    man, out = _tv(fake)
    _no_model(monkeypatch)
    before = _tree(out.out_dir)
    target = fake.tmp / "resum" / "tv_group_ci.json"
    doc = rs().resummarize(out.out_dir, man, target)
    run_doc = _doc(out)
    assert doc["dataset"] == "tvspeech" and doc["grouping_key"] == TV_RULE
    for k in ("eps", "eps_dec", "n_resamples", "seed"):
        assert doc[k] == run_doc[k]
    assert doc["n_results"] == len(out.results)
    assert _json(doc["group_ci"]) == run_doc["group_ci"]
    assert _json(doc["summary"]) == _json(out.summary)
    assert json.loads(target.read_text(encoding="utf-8")) == _json(doc)
    assert _tree(out.out_dir) == before


def test_resummarize_works_on_a_run_recorded_before_0004(fake, monkeypatch):
    # RGRP-08: the TVSpeech run 20261125-tvspeech-full-b69f3be has no group_ci or
    # grouping_key in summary.json. Removing them here changes nothing in the result
    man, out = _tv(fake)
    expected = _doc(out)["group_ci"]
    old = _doc(out)
    old.pop("group_ci", None)
    old.pop("grouping_key", None)
    out.files["summary"].write_text(json.dumps(old, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _no_model(monkeypatch)
    doc = rs().resummarize(out.out_dir, man, fake.tmp / "resum.json")
    assert _json(doc["group_ci"]) == expected
    assert doc["grouping_key"] == TV_RULE


def test_resummarize_refuses_a_manifest_without_a_scored_clip(fake):
    # RGRP-09: every scored clip needs a group key from the manifest
    _, out = _tv(fake)
    partial = fake.manifest("tvspeech_partial", "tvspeech", dict(list(TV_IDS.items())[1:]))
    with pytest.raises(ValueError):
        rs().resummarize(out.out_dir, partial, fake.tmp / "x.json")


def test_resummarize_refuses_a_manifest_of_another_dataset(fake):
    # RGRP-10 (0001 §8: never pooled)
    _, out = _tv(fake)
    other = fake.manifest("fleurs_th_th", "fleurs_th_th", {cid: FLEURS["f_room"] for cid in TV_IDS})
    with pytest.raises(ValueError):
        rs().resummarize(out.out_dir, other, fake.tmp / "x.json")


def test_resummarize_refuses_a_manifest_that_differs_from_the_recorded_one(fake):
    # RGRP-11 (§9, PLAN-16; 0004 §5.2): same clips and keys, but the file differs from the
    # sha256 in run_manifest.json -> refused (a rebuilt manifest means a new run)
    man, out = _tv(fake)
    changed = dict(TV_IDS)
    changed["3M_kJC8zJZg_10_20"] = "ไม่มีตัวเลข"
    edited = fake.manifest("tvspeech_edited", "tvspeech", changed)
    assert _group_map(edited) == _group_map(man)
    with pytest.raises(ValueError):
        rs().resummarize(out.out_dir, edited, fake.tmp / "x.json")


def test_resummarize_does_not_overwrite_and_needs_an_out_path(fake):
    # RGRP-12 (§9, as RUND-19 and RUND-21): `out` has no default; an existing file is
    # kept unless overwrite=True
    man, out = _tv(fake)
    assert inspect.signature(rs().resummarize).parameters["out"].default is inspect.Parameter.empty
    target = fake.tmp / "resum.json"
    rs().resummarize(out.out_dir, man, target)
    with pytest.raises(FileExistsError):
        rs().resummarize(out.out_dir, man, target)
    rs().resummarize(out.out_dir, man, target, overwrite=True)


def test_resummarize_cli(fake, monkeypatch):
    # RGRP-13: main() writes the same document and returns 0; --out is required
    man, out = _tv(fake)
    _no_model(monkeypatch)
    target = fake.tmp / "cli_resum.json"
    rc = rs().main(["--run", str(out.out_dir), "--manifest", str(man), "--out", str(target)])
    assert rc == 0
    assert json.loads(target.read_text(encoding="utf-8"))["group_ci"] == _doc(out)["group_ci"]
    with pytest.raises(SystemExit) as e:
        rs().main(["--run", str(out.out_dir), "--manifest", str(man)])
    assert e.value.code == 2


# ---- the recorded TVSpeech run (data) -------------------------------------------------------------
RUN_ID = "20261125-tvspeech-full-b69f3be"


@pytest.mark.data
def test_resummarize_the_recorded_tvspeech_run(data_path, tmp_path):
    # RGRP-14 (0004 evidence and consequences, step 4): re-summarizing the recorded run
    # read-only gives 16 source videos over the main spans, the recorded clip CI
    # [0.817, 0.902] unchanged, and the video-level CI [0.754, 0.960] of the 0004
    # evidence (to 3 decimals); nothing in the run folder or the manifests changes
    run = data_path / "runs" / RUN_ID
    man = data_path / "interim" / "manifests" / "tvspeech.jsonl"
    if not (run / "scores.jsonl").is_file() or not man.is_file():
        pytest.skip(f"{run} or {man} not present")
    before = _tree(run) | {f"manifests/{k}": v for k, v in _tree(man.parent).items()}
    doc = rs().resummarize(run, man, tmp_path / "tv_group_ci.json")
    recorded = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    o, g = doc["summary"]["overall"], doc["group_ci"]["overall"]
    assert doc["grouping_key"] == TV_RULE
    assert (doc["n_resamples"], doc["seed"]) == (1000, 20261121)
    assert o["n_main"] == 463
    assert list(o["win_rate_cardinal_ci"]) == recorded["summary"]["overall"]["win_rate_cardinal_ci"]
    assert g["n_groups"] == 16
    lo, hi = g["win_rate_cardinal_group_ci"]
    assert (round(lo, 3), round(hi, 3)) == (0.754, 0.960)
    assert g["win_rate_cardinal_group_ci_defined"] is True  # 16 groups >= 10 (§5.1)
    for row, vals in recorded["summary"].items():
        gr = doc["group_ci"][row]
        for name in ("win_rate_cardinal", "mean_delta", "mean_decoder_delta"):
            ci = doc["summary"][row][f"{name}_ci"]
            assert (None if ci is None else list(ci)) == vals[f"{name}_ci"], (row, name)
            assert gr[f"{name}_group_ci_defined"] is (gr[f"{name}_group_ci"] is not None), (row, name)
        # §5.1: fewer than 10 groups in a row -> every group CI of that row is undefined
        if gr["n_groups"] < 10:
            assert not any(gr[f"{name}_group_ci_defined"] for name in
                           ("win_rate_cardinal", "mean_delta", "mean_decoder_delta")), row
        if gr["n_groups_decoder"] < 10:
            assert gr["mean_decoder_delta_group_ci"] is None, row
    assert _tree(run) | {f"manifests/{k}": v for k, v in _tree(man.parent).items()} == before
