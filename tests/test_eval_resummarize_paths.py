"""Phase B of the N1-N3 fix (2026-11-26): `out` paths that are ancestors of run_dir, or that
pass through run_dir on the way to somewhere else.

The N1 check (lead decision N1; RGRP-24, RGRP-30) refuses an `out` that, resolved, is
run_dir or inside it. Two other kinds of `out` are not refused by that rule, and
0004 consequences, step 4 ("changes nothing in run_dir") still holds for them:

- An ancestor of run_dir (the run's parent folder, or the folder above it, as
  `data/runs/` is for a real run). RGRP-32: with overwrite=False it raises and
  nothing changes anywhere. RGRP-33: with overwrite=True it raises (the final rename
  of a file onto a non-empty folder fails) and the run folder, a sibling run folder
  and a sibling file are byte-identical.
- An `out` whose written form goes through run_dir (`<run>/..`, `<run>/new/../..`,
  `<run>/new/../../x.json`, or `..` with the working directory in the run folder),
  so it resolves outside run_dir. RGRP-34: whatever the outcome, the run folder and
  its siblings are byte-identical: no stray `...tmp` file, no new folder.

Layout used here: `<tmp>/area/runs/out_tv` (the run), `<tmp>/area/runs/out_tv_other`
(a sibling run), `<tmp>/area/runs/note.txt` (a sibling file). Uses the fake model of
tests/test_eval_run.py (no model, no data).
"""

from __future__ import annotations

from pathlib import Path

import pytest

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


ANCESTORS = {
    "parent": lambda run: run.parent,
    "grandparent": lambda run: run.parent.parent,
    "run-slash-dotdot": lambda run: run / "..",
    "run-slash-dotdot-dotdot": lambda run: run / ".." / "..",
}


@pytest.mark.parametrize("name", list(ANCESTORS))
def test_an_ancestor_out_without_overwrite_raises_and_changes_nothing(fake, name):
    # RGRP-32 (lead decision N1; 0004 consequences, step 4): an `out` that is an ancestor
    # of run_dir exists, so overwrite=False raises (today FileExistsError) and nothing is
    # written anywhere: the whole test folder is byte-identical, and no `<out>.tmp` appears
    # next to the resolved ancestor
    man, run, _ = _layout(fake)
    out = ANCESTORS[name](run)
    assert out.resolve() in run.resolve().parents
    before = _snapshot(fake.tmp)
    with pytest.raises(REFUSALS):
        rs().resummarize(run, man, out, overwrite=False)
    assert _snapshot(fake.tmp) == before
    resolved = out.resolve()
    assert not resolved.with_name(resolved.name + ".tmp").exists()


@pytest.mark.parametrize("name", ["parent", "grandparent"])
def test_an_ancestor_out_with_overwrite_raises_and_leaves_the_runs_unchanged(fake, name):
    # RGRP-33 (lead decision N1; 0004 consequences, step 4): with overwrite=True an
    # ancestor `out` still raises (a file cannot replace a non-empty folder), and nothing
    # in the run folder, the sibling run folder or the sibling file is deleted, replaced,
    # moved or added; the ancestor itself is still a folder
    man, run, _ = _layout(fake)
    out = ANCESTORS[name](run)
    before = _runs_area(run)
    with pytest.raises(REFUSALS):
        rs().resummarize(run, man, out, overwrite=True)
    assert _runs_area(run) == before
    assert out.is_dir()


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
    # path, so the write must be too): an `out` whose written form goes through run_dir
    # but resolves outside it may be refused or written, but the run folder and the
    # sibling run folder are byte-identical afterwards, the sibling file is unchanged,
    # and the folder holding the runs gains nothing but the requested `out` itself:
    # no `...tmp` file and no `new/` folder inside the run folder, no stray `.tmp` beside it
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
