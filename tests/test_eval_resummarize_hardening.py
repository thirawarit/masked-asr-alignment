"""Hardening round for the 0004 decision 3 build: qa notes N1, N2, N3 (2026-11-26).

The Phase B report `docs/quality/reports/2026-11-26-evaluation-analyst-group-ci-build.md`
raised three non-blocking notes. research-lead decided them (2026-11-26), and the
user chose to fix them before the FLEURS run ("Fix before FLEURS"):

- N1: `resummarize` refuses an `out` path equal to `run_dir` or inside it, after
  resolving symlinks and relative parts (`..`, a relative path against the
  working directory). It raises ValueError and writes nothing: no `out`, no
  `out.tmp`, no new folder, and `run_dir` is unchanged (0004 consequences,
  step 4: "changes nothing in run_dir"). RGRP-24; controls RGRP-25. The
  containment check comes first: ValueError also with overwrite=False on an
  existing `out`, never FileExistsError (lead decision on qa Q3). RGRP-30.
- N2: `resummarize` refuses a run whose summary.json and run_manifest.json
  disagree on eps, eps_dec, n_resamples, seed or leak_threshold (run_manifest.json
  records the seed as `bootstrap_seed`). ValueError, nothing written. RGRP-27
  (RGRP-26 checks that a run records all five in both files).
  A value missing from run_manifest.json (key absent or null) is refused too,
  as lead decision 2 refuses a run with no recorded manifest sha256 (confirmed by
  the lead on qa Q1). RGRP-28. A value missing from summary.json (absent or null)
  is refused with ValueError, never KeyError (lead decision on qa Q2). RGRP-31.
- N3: the TVSpeech id offsets are ASCII digits only. The unit cases are in GRP-12
  (tests/test_eval_groups.py); RGRP-29 checks that the run driver stops on such
  an id, as RGRP-16 does for other malformed ids.

Only run_manifest.json's top-level settings are compared, not its `constants`
snapshot: `constants` holds the code defaults (N_BOOTSTRAP 1000), while a run may
use other settings (the fake runs use n_resamples 50).

Uses the fake model of tests/test_eval_run.py (no model, no data). RGRP-14 in
tests/test_eval_run_groups.py keeps the recorded TVSpeech run re-summarizing.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

from _helpers import mod
from test_eval_run import TV_PASS, T_CARD, Fake
from test_eval_run_groups import TV_IDS

RUN_NAME = "out_tv"


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return Fake(tmp_path, monkeypatch)


def rs():
    return mod("eval.resummarize")


def _tv(fake):
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS)
    return man, fake.run(man, RUN_NAME)


def _snapshot(root: Path) -> dict[str, str]:
    """Every entry under `root`: files by sha256, folders and symlinks by kind (no follow)."""
    snap = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            snap[rel] = "link:" + os.readlink(p)
        elif p.is_dir():
            snap[rel] = "dir"
        else:
            snap[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---- N1: `out` equal to or inside run_dir is refused ------------------------------------------------
# Each case returns (run_dir argument, out argument, overwrite). `fake.tmp` holds the run
# folder `out_tv`, the fake `data/` and `models/`; any extra folder or link a case needs is
# made before the snapshot, outside the run folder.
def _file_in_run(fake, run_dir, monkeypatch):
    return run_dir, run_dir / "resum.json", False


def _new_subfolder_in_run(fake, run_dir, monkeypatch):
    return run_dir, run_dir / "sub" / "deeper" / "resum.json", False


def _overwrite_summary(fake, run_dir, monkeypatch):
    return run_dir, run_dir / "summary.json", True


def _overwrite_scores(fake, run_dir, monkeypatch):
    return run_dir, run_dir / "scores.jsonl", True


def _run_dir_itself(fake, run_dir, monkeypatch):
    return run_dir, run_dir, True


def _dotdot_into_run(fake, run_dir, monkeypatch):
    (fake.tmp / "other").mkdir()
    return run_dir, fake.tmp / "other" / ".." / RUN_NAME / "resum.json", False


def _relative_out_from_inside_run(fake, run_dir, monkeypatch):
    monkeypatch.chdir(run_dir)
    return run_dir, Path("resum.json"), False


def _relative_run_and_out(fake, run_dir, monkeypatch):
    monkeypatch.chdir(fake.tmp)
    return Path(RUN_NAME), Path(RUN_NAME) / "resum.json", False


def _out_through_symlink_to_run(fake, run_dir, monkeypatch):
    link = fake.tmp / "link_to_run"
    link.symlink_to(run_dir, target_is_directory=True)
    return run_dir, link / "resum.json", False


def _run_given_through_symlink(fake, run_dir, monkeypatch):
    link = fake.tmp / "link_to_run"
    link.symlink_to(run_dir, target_is_directory=True)
    return link, run_dir / "resum.json", False


INSIDE_CASES = [
    _file_in_run, _new_subfolder_in_run, _overwrite_summary, _overwrite_scores, _run_dir_itself,
    _dotdot_into_run, _relative_out_from_inside_run, _relative_run_and_out,
    _out_through_symlink_to_run, _run_given_through_symlink,
]
INSIDE_IDS = [
    "file-in-run", "new-subfolder-in-run", "overwrite-summary.json", "overwrite-scores.jsonl",
    "run-dir-itself", "dotdot-into-run", "relative-out-cwd-in-run", "relative-run-and-out",
    "out-via-symlink-to-run", "run-via-symlink",
]


@pytest.mark.parametrize("case", INSIDE_CASES, ids=INSIDE_IDS)
def test_resummarize_refuses_an_out_path_in_the_run_folder(fake, monkeypatch, case):
    # RGRP-24 (lead decision N1; 0004 consequences, step 4: re-summarizing changes nothing
    # in run_dir): `out` equal to run_dir or inside it, after resolving symlinks and
    # relative parts, raises ValueError, also with overwrite=True; nothing is written
    # anywhere (no out, no out.tmp, no folder) and the run folder is byte-identical
    man, out = _tv(fake)
    run_dir = out.out_dir
    run_arg, out_arg, overwrite = case(fake, run_dir, monkeypatch)
    before_run = _snapshot(run_dir)
    before_all = _snapshot(fake.tmp)
    with pytest.raises(ValueError):
        rs().resummarize(run_arg, man, out_arg, overwrite=overwrite)
    assert _snapshot(run_dir) == before_run
    assert _snapshot(fake.tmp) == before_all


@pytest.mark.parametrize(
    "out_rel",
    ["", "summary.json"],
    ids=["run-dir-itself", "existing-summary.json"],
)
def test_the_run_folder_check_comes_before_the_existence_check(fake, out_rel):
    # RGRP-30 (lead decision on qa question Q3): the containment check comes first, so an
    # `out` that exists and is equal to or inside run_dir raises ValueError also with
    # overwrite=False, never FileExistsError; nothing is written
    man, out = _tv(fake)
    run_dir = out.out_dir
    target = run_dir / out_rel if out_rel else run_dir
    assert target.exists()
    before = _snapshot(fake.tmp)
    with pytest.raises(ValueError):
        rs().resummarize(run_dir, man, target, overwrite=False)
    assert _snapshot(fake.tmp) == before


@pytest.mark.parametrize(
    "rel",
    ["out_tv-resum/resum.json", "out_tv2.json"],
    ids=["sibling-folder-sharing-the-prefix", "sibling-file-sharing-the-prefix"],
)
def test_resummarize_allows_a_sibling_whose_name_starts_like_the_run_folder(fake, rel):
    # RGRP-25 (control for RGRP-24): the check is on resolved path parts, not on a string
    # prefix, so `out_tv-resum/…` and `out_tv2.json` next to run folder `out_tv` are allowed;
    # the document is written and the run folder is unchanged
    man, out = _tv(fake)
    run_dir = out.out_dir
    before = _snapshot(run_dir)
    target = fake.tmp / rel
    assert str(target).startswith(str(run_dir))
    rs().resummarize(run_dir, man, target)
    assert target.is_file()
    assert _snapshot(run_dir) == before


# ---- N2: summary.json and run_manifest.json must agree on the settings -------------------------------
# (summary.json key, run_manifest.json key, a different value)
SETTINGS = [
    ("eps", "eps", lambda v: v + 0.01),
    ("eps_dec", "eps_dec", lambda v: v + 0.1),
    ("n_resamples", "n_resamples", lambda v: v + 1),
    ("seed", "bootstrap_seed", lambda v: v + 1),
    ("leak_threshold", "leak_threshold", lambda v: v + 0.1),
]
SETTING_IDS = [s[0] for s in SETTINGS]


def _assert_refused_and_nothing_written(fake, man, run_dir):
    before = _snapshot(fake.tmp)
    target = fake.tmp / "resum" / "x.json"
    with pytest.raises(ValueError):
        rs().resummarize(run_dir, man, target)
    assert not target.exists()
    assert not target.with_name(target.name + ".tmp").exists()
    assert _snapshot(fake.tmp) == before


def test_the_fake_run_records_every_setting_in_both_files(fake):
    # RGRP-26 (precondition for RGRP-27 and RGRP-28; passes now, a guard): the run driver
    # writes the five settings to both files, with equal values, so the RGRP-27 and
    # RGRP-28 edits are the only difference between the two files
    _, out = _tv(fake)
    summ, runm = _read(out.files["summary"]), _read(out.files["manifest"])
    for s_key, m_key, _ in SETTINGS:
        assert s_key in summ and m_key in runm, (s_key, m_key)
        assert summ[s_key] is not None and summ[s_key] == runm[m_key], (s_key, m_key)


@pytest.mark.parametrize("side", ["run_manifest", "summary"])
@pytest.mark.parametrize(("s_key", "m_key", "change"), SETTINGS, ids=SETTING_IDS)
def test_resummarize_refuses_a_run_whose_two_files_disagree_on_a_setting(fake, s_key, m_key, change, side):
    # RGRP-27 (lead decision N2): one setting changed in one file only (either file) ->
    # ValueError; no out, no out.tmp, nothing else written, the run folder unchanged
    man, out = _tv(fake)
    which = "manifest" if side == "run_manifest" else "summary"
    key = m_key if side == "run_manifest" else s_key
    path = out.files[which]
    doc = _read(path)
    doc[key] = change(doc[key])
    _write(path, doc)
    _assert_refused_and_nothing_written(fake, man, out.out_dir)


def _drop(doc, key):
    del doc[key]


def _null(doc, key):
    doc[key] = None


@pytest.mark.parametrize("edit", [_drop, _null], ids=["key-absent", "null"])
@pytest.mark.parametrize(("s_key", "m_key", "change"), SETTINGS, ids=SETTING_IDS)
def test_resummarize_refuses_a_setting_missing_from_run_manifest(fake, s_key, m_key, change, edit):
    # RGRP-28 (lead decision N2, missing value; by analogy with lead decision 2, RGRP-20):
    # a setting that run_manifest.json does not record (key absent or null) cannot be
    # cross-checked -> ValueError; nothing written, the run folder unchanged
    man, out = _tv(fake)
    path = out.files["manifest"]
    doc = _read(path)
    edit(doc, m_key)
    _write(path, doc)
    _assert_refused_and_nothing_written(fake, man, out.out_dir)


@pytest.mark.parametrize("edit", [_drop, _null], ids=["key-absent", "null"])
@pytest.mark.parametrize(("s_key", "m_key", "change"), SETTINGS, ids=SETTING_IDS)
def test_resummarize_refuses_a_setting_missing_from_summary_json(fake, s_key, m_key, change, edit):
    # RGRP-31 (lead decision on qa question Q2; mirrors RGRP-28): a setting that
    # summary.json does not record (key absent or null) -> ValueError, never KeyError or
    # TypeError; nothing written, the run folder unchanged
    man, out = _tv(fake)
    path = out.files["summary"]
    doc = _read(path)
    edit(doc, s_key)
    _write(path, doc)
    _assert_refused_and_nothing_written(fake, man, out.out_dir)


# ---- N3 through the run driver ----------------------------------------------------------------------
def test_a_tvspeech_id_with_thai_digit_offsets_stops_the_run(fake, monkeypatch):
    # RGRP-29 (lead decision N3; 0004 §5.2, as RGRP-16): a clip id with Thai-digit offsets
    # is off the pattern, so the run raises ValueError before the model loads and writes
    # no run folder
    def boom(*a, **k):
        raise AssertionError("the manifest's group keys must be checked before the model is loaded")

    man = fake.manifest("tvspeech", "tvspeech", TV_IDS | {"vidThai0006_๑๐๐_๒๐๐": TV_PASS[T_CARD]})
    monkeypatch.setattr(mod("align.model"), "load_model_a", boom)
    with pytest.raises(ValueError):
        fake.run(man, "out_tv_thai")
    assert not (fake.tmp / "out_tv_thai").exists()
