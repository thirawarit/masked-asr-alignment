"""Phase B of the N1-N3 fix (2026-11-26): `out` paths that are ancestors of run_dir, that
pass through run_dir on the way to somewhere else, that are existing folders, or whose
`<out>.tmp` already exists.

The N1 check (lead decision N1; RGRP-24, RGRP-30) refuses an `out` that, resolved, is
run_dir or inside it. The lead's answers to the Phase B questions (2026-11-26) add:

- B1 is blocking: "nothing is written" includes adding entries to the run folder, and
  every filesystem step must use the resolved `out`. RGRP-34: an `out` whose written
  form goes through run_dir (`<run>/..`, `<run>/new/../..`, `<run>/new/../../x.json`,
  or `..` with the working directory in the run folder) leaves the run folder and its
  siblings byte-identical, whatever the outcome.
- PLAN-19: if the resolved `out` exists and is a folder, ValueError before any
  computation, whatever `overwrite` says; nothing is written, not even
  `<ancestor>.tmp`. RGRP-32 (ancestors, overwrite=False), RGRP-33 (ancestors,
  overwrite=True), RGRP-35 (other folders).
- PLAN-20: if `<resolved out>.tmp` exists (os.path.lexists: a file, a folder, a live or
  a dangling symlink), ValueError before any computation (RGRP-36); and the tmp file is
  created exclusively (mode "x"), so a link planted after that check is not followed
  either (RGRP-37). A planted link to `<run>/summary.json` leaves it untouched.

"Before any computation" is checked by making `metrics.summarize` and
`metrics.group_cis` fail the test if they are called.

Layout used here: `<tmp>/area/runs/out_tv` (the run), `<tmp>/area/runs/out_tv_other`
(a sibling run), `<tmp>/area/runs/note.txt` (a sibling file). Uses the fake model of
tests/test_eval_run.py (no model, no data).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from _helpers import mod
from test_eval_resummarize_hardening import _snapshot, rs
from test_eval_run import Fake
from test_eval_run_groups import TV_IDS

# FileExistsError, IsADirectoryError and the rename's EINVAL are all OSError
REFUSALS = (ValueError, OSError)


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return Fake(tmp_path, monkeypatch)


def _layout(fake):
    man = fake.manifest("tvspeech", "tvspeech", TV_IDS)
    run = fake.run(man, "area/runs/out_tv").out_dir
    sibling = fake.run(man, "area/runs/out_tv_other").out_dir
    (run.parent / "note.txt").write_text("a sibling file\n", encoding="utf-8")
    return man, run, sibling


def _runs_area(run: Path) -> dict[str, str]:
    """The run folder, its sibling run folder and its sibling file (the folder holding them)."""
    return _snapshot(run.parent)


def _no_computation(monkeypatch):
    """Fail the test if resummarize gets as far as computing the summary or the group CIs."""
    def boom(*a, **k):
        raise AssertionError("the refusal must come before any computation")

    metrics = mod("eval.metrics")
    monkeypatch.setattr(metrics, "summarize", boom)
    monkeypatch.setattr(metrics, "group_cis", boom)


def _tmp_of(out: Path) -> Path:
    r = out.resolve()
    return r.with_name(r.name + ".tmp")


# ---- PLAN-19: an `out` that resolves to an existing folder ------------------------------------------
ANCESTORS = {
    "parent": lambda run: run.parent,
    "grandparent": lambda run: run.parent.parent,
    "run-slash-dotdot": lambda run: run / "..",
    "run-slash-dotdot-dotdot": lambda run: run / ".." / "..",
}


@pytest.mark.parametrize("name", list(ANCESTORS))
def test_an_ancestor_out_without_overwrite_raises_and_changes_nothing(fake, monkeypatch, name):
    # RGRP-32 (lead answer on PLAN-19; 0004 consequences, step 4): an `out` that is an
    # ancestor of run_dir is an existing folder, so overwrite=False raises ValueError
    # before any computation (first version: any ValueError or OSError, i.e. the
    # FileExistsError of dccb66e; now stricter). The whole test folder is byte-identical
    # and no `<out>.tmp` appears next to the resolved ancestor
    man, run, _ = _layout(fake)
    out = ANCESTORS[name](run)
    assert out.resolve() in run.resolve().parents
    _no_computation(monkeypatch)
    before = _snapshot(fake.tmp)
    with pytest.raises(ValueError):
        rs().resummarize(run, man, out, overwrite=False)
    assert _snapshot(fake.tmp) == before
    assert not os.path.lexists(_tmp_of(out))


@pytest.mark.parametrize("name", list(ANCESTORS))
def test_an_ancestor_out_with_overwrite_raises_and_changes_nothing(fake, monkeypatch, name):
    # RGRP-33 (lead answer on PLAN-19; 0004 consequences, step 4): with overwrite=True an
    # ancestor `out` raises ValueError before any computation (first version: any
    # ValueError or OSError after the computation, only the runs area pinned, 2 ancestors;
    # now stricter and 4 ancestors). Nothing is written anywhere: the whole test folder is
    # byte-identical, no `<ancestor>.tmp`, and the ancestor is still a folder
    man, run, _ = _layout(fake)
    out = ANCESTORS[name](run)
    _no_computation(monkeypatch)
    before = _snapshot(fake.tmp)
    with pytest.raises(ValueError):
        rs().resummarize(run, man, out, overwrite=True)
    assert _snapshot(fake.tmp) == before
    assert not os.path.lexists(_tmp_of(out))
    assert out.is_dir()


def _sibling_run_folder(fake, run, sibling, monkeypatch):
    return sibling


def _empty_folder_elsewhere(fake, run, sibling, monkeypatch):
    d = fake.tmp / "elsewhere" / "empty"
    d.mkdir(parents=True)
    return d


def _symlink_to_a_folder(fake, run, sibling, monkeypatch):
    d = fake.tmp / "elsewhere" / "target"
    d.mkdir(parents=True)
    link = fake.tmp / "elsewhere" / "link_to_folder"
    link.symlink_to(d, target_is_directory=True)
    return link


def _relative_folder(fake, run, sibling, monkeypatch):
    (fake.tmp / "elsewhere").mkdir()
    monkeypatch.chdir(fake.tmp)
    return Path("elsewhere")


FOLDERS = [_sibling_run_folder, _empty_folder_elsewhere, _symlink_to_a_folder, _relative_folder]
FOLDER_IDS = ["sibling-run-folder", "empty-folder-elsewhere", "symlink-to-a-folder", "relative-folder"]


@pytest.mark.parametrize("overwrite", [False, True], ids=["no-overwrite", "overwrite"])
@pytest.mark.parametrize("case", FOLDERS, ids=FOLDER_IDS)
def test_an_out_that_is_an_existing_folder_is_refused_before_any_computation(fake, monkeypatch, case, overwrite):
    # RGRP-35 (lead answer on PLAN-19): an `out` that resolves to an existing folder that
    # is not an ancestor of run_dir (a sibling run, an empty folder, a symlink to a
    # folder, a relative path) raises ValueError before any computation, whatever
    # `overwrite` says; the whole test folder is byte-identical (no `<out>.tmp`)
    man, run, sibling = _layout(fake)
    out = case(fake, run, sibling, monkeypatch)
    assert out.resolve().is_dir()
    _no_computation(monkeypatch)
    before = _snapshot(fake.tmp)
    with pytest.raises(ValueError):
        rs().resummarize(run, man, out, overwrite=overwrite)
    assert _snapshot(fake.tmp) == before
    assert not os.path.lexists(_tmp_of(out))


# ---- B1: an `out` written through the run folder ----------------------------------------------------
def _cwd_in_run_dotdot(run, monkeypatch):
    monkeypatch.chdir(run)
    return Path("..")


THROUGH_RUN = [
    ("run-slash-dotdot", lambda run, mp: run / "..", True),
    ("run-slash-dotdot-dotdot", lambda run, mp: run / ".." / "..", True),
    ("run-new-dotdot-dotdot", lambda run, mp: run / "new" / ".." / "..", False),
    ("run-new-dotdot-dotdot-overwrite", lambda run, mp: run / "new" / ".." / "..", True),
    ("run-new-dotdot-dotdot-file", lambda run, mp: run / "new" / ".." / ".." / "x.json", False),
    ("run-new-dotdot-dotdot-sibling-run", lambda run, mp: run / "new" / ".." / ".." / "out_tv_other", False),
    ("cwd-in-run-dotdot", lambda run, mp: _cwd_in_run_dotdot(run, mp), True),
]


@pytest.mark.parametrize(("make_out", "overwrite"), [c[1:] for c in THROUGH_RUN], ids=[c[0] for c in THROUGH_RUN])
def test_an_out_written_through_the_run_folder_changes_nothing_in_it(fake, monkeypatch, make_out, overwrite):
    # RGRP-34 (0004 consequences, step 4; lead decision N1: the check is on the resolved
    # path, so the write must be too; B1, confirmed blocking by the lead): an `out` whose
    # written form goes through run_dir but resolves outside it may be refused or written,
    # but the run folder and the sibling run folder are byte-identical afterwards, the
    # sibling file is unchanged, and the folder holding the runs gains nothing but the
    # requested `out` itself: no `...tmp` file and no `new/` folder inside the run folder,
    # no stray `.tmp` beside it
    man, run, sibling = _layout(fake)
    out = make_out(run, monkeypatch)
    resolved = out.resolve()
    assert resolved != run.resolve() and run.resolve() not in resolved.parents  # not an RGRP-24 case
    before_run, before_sibling, before_area = _snapshot(run), _snapshot(sibling), _runs_area(run)
    try:
        rs().resummarize(run, man, out, overwrite=overwrite)
    except REFUSALS:
        pass
    assert _snapshot(run) == before_run
    assert _snapshot(sibling) == before_sibling
    after_area = _runs_area(run)
    if resolved.parent == run.parent.resolve() and resolved.name not in before_area:
        after_area.pop(resolved.name, None)  # the requested document, if it was written
    assert after_area == before_area


# ---- PLAN-20: an existing `<resolved out>.tmp` -------------------------------------------------------
# Each case makes `<tmp>/area/resum.json.tmp` and returns the `out` argument.
def _tmp_is_a_file(fake, run):
    (fake.tmp / "area" / "resum.json.tmp").write_text("someone else's file\n", encoding="utf-8")
    return fake.tmp / "area" / "resum.json"


def _tmp_is_a_folder(fake, run):
    (fake.tmp / "area" / "resum.json.tmp").mkdir()
    return fake.tmp / "area" / "resum.json"


def _tmp_is_a_live_link_to_summary(fake, run):
    (fake.tmp / "area" / "resum.json.tmp").symlink_to(run / "summary.json")
    return fake.tmp / "area" / "resum.json"


def _tmp_is_a_dangling_link_into_run(fake, run):
    (fake.tmp / "area" / "resum.json.tmp").symlink_to(run / "planted.json")
    return fake.tmp / "area" / "resum.json"


def _tmp_is_a_live_link_elsewhere(fake, run):
    target = fake.tmp / "area" / "victim.txt"
    target.write_text("a file outside the run\n", encoding="utf-8")
    (fake.tmp / "area" / "resum.json.tmp").symlink_to(target)
    return fake.tmp / "area" / "resum.json"


def _tmp_found_through_the_resolved_out(fake, run):
    (fake.tmp / "area" / "resum.json.tmp").symlink_to(run / "summary.json")
    (fake.tmp / "area" / "x").mkdir()
    return fake.tmp / "area" / "x" / ".." / "resum.json"


TMP_CASES = [
    _tmp_is_a_file, _tmp_is_a_folder, _tmp_is_a_live_link_to_summary, _tmp_is_a_dangling_link_into_run,
    _tmp_is_a_live_link_elsewhere, _tmp_found_through_the_resolved_out,
]
TMP_IDS = [
    "file", "folder", "live-link-to-run-summary", "dangling-link-into-run", "live-link-elsewhere",
    "unresolved-out-path",
]


@pytest.mark.parametrize("overwrite", [False, True], ids=["no-overwrite", "overwrite"])
@pytest.mark.parametrize("case", TMP_CASES, ids=TMP_IDS)
def test_an_existing_tmp_path_is_refused_before_any_computation(fake, monkeypatch, case, overwrite):
    # RGRP-36 (lead answer on PLAN-20): if `<resolved out>.tmp` exists in the
    # os.path.lexists sense (file, folder, live or dangling symlink), ValueError before any
    # computation, whatever `overwrite` says; the whole test folder is byte-identical:
    # summary.json untouched, no `planted.json` in the run, the link target outside the
    # run untouched, the existing tmp entry left as it was, no `out`
    man, run, _ = _layout(fake)
    out = case(fake, run)
    assert os.path.lexists(_tmp_of(out)) and not os.path.lexists(out.resolve())
    _no_computation(monkeypatch)
    before = _snapshot(fake.tmp)
    summary = (run / "summary.json").read_bytes()
    with pytest.raises(ValueError):
        rs().resummarize(run, man, out, overwrite=overwrite)
    assert (run / "summary.json").read_bytes() == summary
    assert _snapshot(fake.tmp) == before
    assert not os.path.lexists(out.resolve())


@pytest.mark.parametrize(
    "target_name", ["summary.json", "planted.json"], ids=["live-link-to-run-summary", "dangling-link-into-run"]
)
def test_a_tmp_link_planted_after_the_check_is_not_followed(fake, monkeypatch, target_name):
    # RGRP-37 (lead answer on PLAN-20, second guard: the tmp file is created exclusively,
    # mode "x"): a symlink at `<out>.tmp` into the run folder that appears after the
    # pre-check, while the summary is being computed, makes the write fail (ValueError or
    # OSError) instead of following the link; the run folder is byte-identical (summary.json
    # untouched, no `planted.json`) and no `out` is written
    man, run, _ = _layout(fake)
    out = fake.tmp / "area" / "resum.json"
    tmp = _tmp_of(out)
    metrics = mod("eval.metrics")
    real = metrics.summarize

    def plant_then_summarize(*a, **k):
        if not os.path.lexists(tmp):
            tmp.symlink_to(run / target_name)
        return real(*a, **k)

    monkeypatch.setattr(metrics, "summarize", plant_then_summarize)
    before_run = _snapshot(run)
    with pytest.raises(REFUSALS):
        rs().resummarize(run, man, out)
    assert os.path.lexists(tmp), "the computation never ran, so the planted link was not tested"
    assert _snapshot(run) == before_run
    assert not os.path.lexists(out)
