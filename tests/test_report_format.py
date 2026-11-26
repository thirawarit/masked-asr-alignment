"""Report-format checks for the run reports (0005 §4; PLAN-10, PROP-10a-e; PROP-08b).

0005 §4: every run report under docs/reports/ contains these literal markers.
- A `## Provenance` section. For each run used, a line `Run id: <run-id>` and a
  line `Commit: <git commit>` (and the settings; their form is not literal yet,
  catalog PLAN-23).
- A `## Dropped clips` section listing every dropped clip id; "none" if none.
- A line that starts with `Prior check:` and gives the gap in points and the
  verdict (the verdict's wording is not literal yet, PLAN-23).
- These exact caveat sentences, where they apply (CAVEATS below).

Which files: `docs/reports/*-run.md`, except any name holding "listening-list"
(the listening list of 0005 §1 is not a run report). The file name names the
report's dataset: "tvspeech" or "fleurs", exactly one.

Where the caveats apply (qa reading of "where they apply"; open question 4):
- every report: the never-pooled sentence;
- a report that uses TVSpeech data, as its own run or as the gate run of a FLEURS
  report (0002 change 6): the TVSpeech credit and the decoder-alone upper bound;
- a FLEURS report: the three FLEURS sentences.

How a line marker is read: the line, stripped, may start with a list bullet
("- " or "* "); `Run id:` and `Commit:` hold only the value, optionally in
backticks. `Commit:` is a 7-40 character lowercase hex sha. Each `Run id:` line is
followed by its own `Commit:` line before the next `Run id:` line. A run id names
its dataset: it holds "tvspeech" or "fleurs" (the run ids so far:
20261125-tvspeech-full-b69f3be, 20261126-tvspeech-full-10b351a,
20261126-fleurs-full-10b351a). The caveat sentences are matched word for word
after collapsing whitespace (a line break inside a sentence is allowed;
markdown emphasis inside it is not).

These tests fail on both current reports: they have `### Provenance`, no
`Run id:` / `Commit:` / `Prior check:` lines, no `## Dropped clips` section, and
the caveats in other words. evaluation-analyst adds the markers after the merge
(0005 §4), without changing any figure.

The `data` tests read the named run folders under data/runs/ read-only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from _helpers import mod

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = REPO_ROOT / "docs" / "reports"
KNOWN_REPORTS = {"2026-11-25-tvspeech-run.md", "2026-11-26-fleurs-run.md"}

TVSPEECH, FLEURS = "tvspeech", "fleurs"

CREDIT = "TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated."
POOLED = "TVSpeech and FLEURS results are never pooled."
NO_TRUTH = "FLEURS results are reported without ground truth."
GROUPING = "Sentence-id grouping does not cover shared speakers or articles."
TRAINED = "Whether the model was trained on FLEURS is not stated."
UPPER = ("Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech "
         "cannot be ruled out.")
CAVEATS = {
    TVSPEECH: (CREDIT, POOLED, UPPER),
    FLEURS: (CREDIT, POOLED, NO_TRUTH, GROUPING, TRAINED, UPPER),  # CREDIT, UPPER: the TVSpeech gate run
}

_BULLET = r"^\s*(?:[-*]\s+)?"
RUN_ID_LINE = re.compile(_BULLET + r"Run id:(.*)$")
COMMIT_LINE = re.compile(_BULLET + r"Commit:(.*)$")
PRIOR_LINE = re.compile(_BULLET + r"Prior check:(.*)$")
VALUE = re.compile(r"^\s*`?([^`\s]+)`?\s*$")
SHA = re.compile(r"^[0-9a-f]{7,40}$")
GAP = re.compile(r"(-?\d+(?:\.\d+)?)\s*points\b")
FLEURS_ID = re.compile(r"(?<![\w/])((?:test|dev|train)/\d+\.wav)")
TVSPEECH_ID = re.compile(r"(?<![\w-])([A-Za-z0-9_-]{11}_\d+_\d+)(?![\w-])")


def run_reports(folder: Path) -> list[Path]:
    """The run reports of 0005 §4: *-run.md, never a listening list."""
    return sorted(p for p in folder.glob("*-run.md") if "listening-list" not in p.name)


def report_dataset(path: Path) -> str:
    found = [d for d in (TVSPEECH, FLEURS) if d in path.name]
    assert len(found) == 1, f"{path.name}: the file name must name exactly one dataset, got {found}"
    return found[0]


def run_dataset_of(run_id: str) -> str:
    found = [d for d in (TVSPEECH, FLEURS) if d in run_id]
    assert len(found) == 1, f"run id {run_id!r} must name exactly one dataset, got {found}"
    return found[0]


def section(text: str, heading: str) -> list[str] | None:
    """The lines under the line `heading` (exactly) up to the next # or ## heading."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.rstrip() == heading:
            out = []
            for nxt in lines[i + 1:]:
                if re.match(r"^#{1,2}\s", nxt):
                    break
                out.append(nxt)
            return out
    return None


def provenance_runs(text: str) -> list[tuple[str, str]]:
    """[(run id, commit)] from the `## Provenance` section; asserts the marker rules."""
    sec = section(text, "## Provenance")
    assert sec is not None, "no `## Provenance` section"
    runs: list[list[str | None]] = []
    for line in sec:
        m = RUN_ID_LINE.match(line)
        if m:
            v = VALUE.match(m.group(1))
            assert v, f"`Run id:` line must hold only the id: {line!r}"
            runs.append([v.group(1), None])
            continue
        m = COMMIT_LINE.match(line)
        if m:
            v = VALUE.match(m.group(1))
            assert v and SHA.match(v.group(1)), f"`Commit:` line must hold only a hex sha: {line!r}"
            assert runs, f"`Commit:` line before any `Run id:` line: {line!r}"
            assert runs[-1][1] is None, f"two `Commit:` lines for run {runs[-1][0]}"
            runs[-1][1] = v.group(1)
    assert runs, "no `Run id:` line in the Provenance section"
    for rid, commit in runs:
        assert commit is not None, f"run {rid}: no `Commit:` line after its `Run id:` line"
    return [(rid, commit) for rid, commit in runs]


def prior_lines(text: str) -> list[str]:
    return [m.group(0) for m in map(PRIOR_LINE.match, text.splitlines()) if m]


def dropped_ids(lines: list[str]) -> set[str]:
    body = "\n".join(lines)
    return set(FLEURS_ID.findall(body)) | set(TVSPEECH_ID.findall(body))


REPORTS = run_reports(REPORTS_DIR)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _caveat_cases():
    for p in REPORTS:
        found = [d for d in (TVSPEECH, FLEURS) if d in p.name]
        if len(found) != 1:  # RPT-00 fails on the name; keep collection going
            yield pytest.param(p, None, id=f"{p.name}::no-dataset")
            continue
        for sentence in CAVEATS[found[0]]:
            yield pytest.param(p, sentence, id=f"{p.name}::{sentence[:40]}")


# ---- which files ------------------------------------------------------------------------------
def test_the_run_reports_are_found_and_name_their_dataset():
    # RPT-00 (0005 §4): both existing run reports are checked; each file name names one dataset
    names = {p.name for p in REPORTS}
    assert KNOWN_REPORTS <= names
    for p in REPORTS:
        report_dataset(p)


def test_the_listening_list_is_not_a_run_report(tmp_path):
    # RPT-00b (0005 §1, §4; self-check of the selection): the listening list is excluded
    # by name, also if it were ever named *-run.md
    for name in ("2026-11-26-listening-list.md", "2026-11-27-listening-list-run.md", "2026-11-26-fleurs-run.md",
                 "2026-11-25-tvspeech-run.md", "notes.md", "2026-11-26-fleurs-run.md.bak"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    assert [p.name for p in run_reports(tmp_path)] == ["2026-11-25-tvspeech-run.md", "2026-11-26-fleurs-run.md"]


# ---- literal markers (PROP-10a-e) -------------------------------------------------------------
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_provenance_section_with_run_id_and_commit_lines(path):
    # RPT-01 (0005 §4; PROP-10a, 10e marker rule): `## Provenance`, and for each run a
    # `Run id:` line followed by its `Commit:` line
    runs = provenance_runs(_read(path))
    assert len({rid for rid, _ in runs}) == len(runs), "a run id is named twice"


@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_provenance_names_the_runs_of_the_report_dataset(path):
    # RPT-02 (0005 §4 "for each run used"; 0002 change 6): every run id names its dataset; a
    # TVSpeech report names a TVSpeech run; a FLEURS report names a FLEURS run and the
    # TVSpeech gate run whose prior check it relies on
    ds = report_dataset(path)
    used = {run_dataset_of(rid) for rid, _ in provenance_runs(_read(path))}
    assert ds in used
    if ds == FLEURS:
        assert TVSPEECH in used, "a FLEURS report must name its TVSpeech gate run"


@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_dropped_clips_section(path):
    # RPT-03 (0005 §4; PROP-10a): a `## Dropped clips` section that lists clip ids or says "none"
    sec = section(_read(path), "## Dropped clips")
    assert sec is not None, "no `## Dropped clips` section"
    body = "\n".join(sec)
    assert dropped_ids(sec) or re.search(r"\bnone\b", body, re.IGNORECASE), "section lists no id and no 'none'"


@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_prior_check_line_gives_the_gap_in_points(path):
    # RPT-04 (0005 §4; PROP-10c): a line starting `Prior check:` with the gap in points
    lines = prior_lines(_read(path))
    assert lines, "no line starts with `Prior check:`"
    for line in lines:
        assert GAP.search(line), f"no '<gap> points' in {line!r}"


@pytest.mark.parametrize("path, sentence", list(_caveat_cases()))
def test_exact_caveat_sentences(path, sentence):
    # RPT-05 (0005 §4; PROP-10b, 10d): each sentence word for word
    assert sentence is not None, f"{path.name} names no dataset"
    flat = " ".join(_read(path).split())
    assert sentence in flat


# ---- the markers against the run folders (data) ---------------------------------------------
def _runs_root(data_path: Path) -> Path:
    root = data_path / "runs"
    if not root.is_dir():
        pytest.skip(f"{root} not present")
    return root


def _summary(run: Path) -> dict:
    return json.loads((run / "summary.json").read_text(encoding="utf-8"))


def _named_runs(path: Path, data_path: Path) -> list[tuple[str, str, Path]]:
    root = _runs_root(data_path)
    out = []
    for rid, commit in provenance_runs(_read(path)):
        run = root / rid
        assert (run / "summary.json").is_file() and (run / "run_manifest.json").is_file(), f"{run} has no run files"
        out.append((rid, commit, run))
    return out


@pytest.mark.data
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_named_runs_exist_with_their_dataset_and_commit(path, data_path):
    # RPT-06 (0001 §9; PROP-10e, commit part): each named run folder exists, holds a run of
    # the dataset its id names, and the `Commit:` line is (a prefix of) the commit that
    # summary.json and run_manifest.json record
    for rid, commit, run in _named_runs(path, data_path):
        doc = _summary(run)
        man = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
        if run_dataset_of(rid) == TVSPEECH:
            assert doc["dataset"] == TVSPEECH, rid
        else:
            assert doc["dataset"].startswith(FLEURS), rid
        assert doc["git_commit"].startswith(commit) and man["git_commit"].startswith(commit), rid


@pytest.mark.data
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_dropped_clips_equal_the_named_runs_dropped_ids(path, data_path):
    # RPT-07 (0001 §2 decision 4, §9; PROP-10a): the ids in `## Dropped clips` are exactly
    # the union of `dropped_clip_ids` of the named runs' run_manifest.json; "none" if empty
    want: set[str] = set()
    for _, _, run in _named_runs(path, data_path):
        want |= set(json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))["dropped_clip_ids"])
    sec = section(_read(path), "## Dropped clips")
    assert sec is not None, "no `## Dropped clips` section"
    assert dropped_ids(sec) == want
    if not want:
        assert re.search(r"\bnone\b", "\n".join(sec), re.IGNORECASE)


@pytest.mark.data
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_prior_check_gap_equals_the_recorded_gap(path, data_path):
    # RPT-08 (0002 change 6; PROP-10c): the gap on every `Prior check:` line equals, to the
    # printed decimals, `prior_check.gap_points` of each named TVSpeech run; in a FLEURS
    # report it also equals the named FLEURS run's `fleurs_report_gate.gap_points`
    gaps = []
    for rid, _, run in _named_runs(path, data_path):
        doc = _summary(run)
        if run_dataset_of(rid) == TVSPEECH:
            gaps.append(doc["prior_check"]["gap_points"])
        else:
            gaps.append(doc["fleurs_report_gate"]["gap_points"])
    assert gaps and all(g is not None for g in gaps)
    lines = prior_lines(_read(path))
    assert lines, "no line starts with `Prior check:`"
    for line in lines:
        printed = GAP.search(line)
        assert printed, line
        text = printed.group(1)
        decimals = len(text.split(".")[1]) if "." in text else 0
        for g in gaps:
            assert round(g, decimals) == float(text), (line, g)


@pytest.mark.data
@pytest.mark.parametrize("path", [p for p in REPORTS if FLEURS in p.name], ids=lambda p: p.name)
def test_fleurs_report_lists_every_variant_best_clip(path, data_path):
    # RPT-09 (0005 §3.2 "the report lists every flagged span with its clip id"; PROP-08b):
    # every span `eval.variants.variant_best_spans` flags in a named FLEURS run appears
    # in the report by its full clip id
    text = _read(path)
    fleurs_runs = [run for rid, _, run in _named_runs(path, data_path) if run_dataset_of(rid) == FLEURS]
    assert fleurs_runs
    for run in fleurs_runs:
        doc = _summary(run)
        recs = mod("eval.run_io").read_score_records(run / "scores.jsonl")
        flagged = mod("eval.variants").variant_best_spans(recs, doc["eps"], doc["eps_dec"])
        for clip_id, span_id in flagged:
            assert clip_id in text, (run.name, clip_id, span_id)
