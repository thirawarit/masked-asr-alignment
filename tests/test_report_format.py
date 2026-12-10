"""Report-format checks for the run reports (0005 §4; PLAN-10, PROP-10a-e; PROP-08b).

0005 §4: every run report under docs/reports/ contains these literal markers.
- A `## Provenance` section. For each run used, a line `Run id: <run-id>`, a
  line `Commit: <git commit>` and, per 0005 §6.5 (were PLAN-23), a line
  `Settings: eps=…, eps_dec=…, leak_threshold=…, n_resamples=…, seed=…`; file
  hashes as `sha256 <file>: <hex>` lines.
- A `## Dropped clips` section listing every dropped clip id; "none" if none.
- A line that starts with `Prior check:` and gives the gap in points and the
  verdict, one of `passed`, `flagged` or `undefined` (§6.5).
- These exact caveat sentences, where they apply (CAVEATS below).

Which files: `docs/reports/*-run.md`, except any name holding "listening-list"
(the listening list of 0005 §1 is not a run report). The file name names the
report's dataset: "tvspeech" or "fleurs", exactly one.

Where the caveats apply (qa reading of "where they apply", confirmed by 0005 §6.4):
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

The §6.5 lines, read the same way:
- `Settings:` holds exactly `eps=<n>, eps_dec=<n>, leak_threshold=<n>,
  n_resamples=<int>, seed=<int>` in that order (optionally in backticks), once
  in each run's block (its `Run id:` line up to the next one);
- `sha256 <file>: <64 lowercase hex>` lines sit in a run's block; `<file>` is
  relative to that run's folder, or absolute. Each run's block has at least one,
  and no elided (prefix…suffix) hash remains in `## Provenance` (qa reading:
  §6.5 sets the form of the hashes a report prints);
- the verdict is exactly one of the three words on each `Prior check:` line.

These tests fail on both current reports: they have `### Provenance`, no
`Run id:` / `Commit:` / `Prior check:` lines, no `## Dropped clips` section, and
the caveats in other words. evaluation-analyst adds the markers after the merge
(0005 §4), without changing any figure.

The `data` tests read the named run folders under data/runs/ read-only.
"""

from __future__ import annotations

import hashlib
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
# 0005 §6.5 (were PLAN-23)
SETTINGS_LINE = re.compile(_BULLET + r"Settings:(.*)$")
_NUM = r"(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"
SETTINGS_VALUE = re.compile(
    r"^\s*`?eps=" + _NUM + r", eps_dec=" + _NUM + r", leak_threshold=" + _NUM
    + r", n_resamples=(\d+), seed=(\d+)`?\s*$")
SHA_LINE_START = re.compile(_BULLET + r"`?sha256\b")
SHA_LINE = re.compile(_BULLET + r"`?sha256 `?([^`:\s][^`:]*?)`?: `?([0-9a-f]{64})`?\s*$")
VERDICT = re.compile(r"\b(passed|flagged|undefined)\b")
ELIDED_HASH = re.compile(r"[0-9a-f]{6,}(?:…|\.\.\.)[0-9a-f]{3,}")
VERDICT_OF_FLAG = {False: "passed", True: "flagged", None: "undefined"}
FLEURS_ID = re.compile(r"(?<![\w/])((?:test|dev|train)/\d+\.wav)")
TVSPEECH_ID = re.compile(r"(?<![\w-])([A-Za-z0-9_-]{11}_\d+_\d+)(?![\w-])")


def run_reports(folder: Path) -> list[Path]:
    """The model A run reports of 0005 §4: *-run.md, never a listening list.

    0010: edge run reports (`*-edge-*-run.md`) have their own markers and are checked by
    test_edge_report_format.py (no eps_dec, no decoder prior check, other FLEURS caveats).
    """
    return sorted(p for p in folder.glob("*-run.md") if "listening-list" not in p.name and "-edge-" not in p.name)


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


def run_blocks(text: str) -> list[dict]:
    """The Provenance section split at its `Run id:` lines (0005 §6.5 markers).

    Each block: run_id, settings (the `Settings:` lines' values) and sha (the
    `sha256` lines, raw). Lines of these two kinds before the first `Run id:` are
    returned in a block with run_id None.
    """
    sec = section(text, "## Provenance")
    assert sec is not None, "no `## Provenance` section"
    blocks = [{"run_id": None, "settings": [], "sha": []}]
    for line in sec:
        m = RUN_ID_LINE.match(line)
        if m:
            v = VALUE.match(m.group(1))
            blocks.append({"run_id": v.group(1) if v else m.group(1).strip(), "settings": [], "sha": []})
            continue
        m = SETTINGS_LINE.match(line)
        if m:
            blocks[-1]["settings"].append(m.group(1))
            continue
        if SHA_LINE_START.match(line):
            blocks[-1]["sha"].append(line)
    return blocks


def parse_settings(value: str) -> dict:
    m = SETTINGS_VALUE.match(value)
    assert m, f"`Settings:` must read `eps=…, eps_dec=…, leak_threshold=…, n_resamples=…, seed=…`: {value!r}"
    eps, eps_dec, leak, n_res, seed = m.groups()
    return {"eps": float(eps), "eps_dec": float(eps_dec), "leak_threshold": float(leak),
            "n_resamples": int(n_res), "seed": int(seed)}


def parse_sha(line: str) -> tuple[str, str]:
    m = SHA_LINE.match(line)
    assert m, f"hash line must read `sha256 <file>: <64 lowercase hex>`: {line!r}"
    return m.group(1), m.group(2)


def verdict(line: str) -> str:
    words = set(VERDICT.findall(line))
    assert len(words) == 1, f"`Prior check:` line needs exactly one of passed / flagged / undefined: {line!r}"
    return words.pop()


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
    # P2 (user-approved 2026-12-02): skip only when the whole docs/ is absent (the Docker
    # image). An empty or missing docs/reports/ still fails: this test is the guard against
    # the parametrized siblings below silently skipping on an empty parameter set.
    if not (REPO_ROOT / "docs").is_dir():
        pytest.skip("no docs/ in this tree (the Docker image holds only src/ and tests/)")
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
    # the reports are history: their runs exist only on the machine that made them, not in a fresh setup
    named = {rid for p in REPORTS for rid, _ in provenance_runs(_read(p))}
    if not all((root / rid).is_dir() for rid in named):
        pytest.skip(f"the recorded runs the reports name are not under {root}")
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


# ---- settings, verdict and hash lines (0005 §6.5, were PLAN-23) -------------------------------
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_each_run_has_one_settings_line(path):
    # RPT-10 (0005 §4, §6.5): in `## Provenance`, every run's block (its `Run id:` line up to
    # the next one) holds exactly one `Settings: eps=…, eps_dec=…, leak_threshold=…,
    # n_resamples=…, seed=…` line, in that order; none stands before the first run
    blocks = run_blocks(_read(path))
    assert not blocks[0]["settings"], "`Settings:` line before any `Run id:` line"
    assert len(blocks) > 1, "no `Run id:` line in the Provenance section"
    for b in blocks[1:]:
        assert len(b["settings"]) == 1, f"run {b['run_id']}: {len(b['settings'])} `Settings:` lines"
        parse_settings(b["settings"][0])


@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_prior_check_line_gives_one_verdict_word(path):
    # RPT-12 (0005 §4, §6.5): every `Prior check:` line holds exactly one of the verdict
    # words passed, flagged, undefined (as whole words, lowercase)
    lines = prior_lines(_read(path))
    assert lines, "no line starts with `Prior check:`"
    for line in lines:
        verdict(line)


@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_provenance_hashes_are_sha256_lines(path):
    # RPT-14 (0005 §6.5; PROP-10e): every hash in `## Provenance` is a full
    # `sha256 <file>: <64 hex>` line inside a run's block; no elided (prefix…suffix) hash
    # remains there; each run's block has at least one such line (qa reading: the run
    # files' hashes are what 0001 §9 provenance and PROP-10e are about)
    text = _read(path)
    blocks = run_blocks(text)
    assert not blocks[0]["sha"], "`sha256` line before any `Run id:` line"
    assert len(blocks) > 1, "no `Run id:` line in the Provenance section"
    for b in blocks[1:]:
        assert b["sha"], f"run {b['run_id']}: no `sha256 <file>: <hex>` line"
        for line in b["sha"]:
            parse_sha(line)
    elided = [ln for ln in section(text, "## Provenance") if ELIDED_HASH.search(ln)]
    assert not elided, f"elided hashes in Provenance: {elided[:2]}"


def _run_dir_of(block: dict, root: Path) -> Path:
    run = root / block["run_id"]
    assert (run / "summary.json").is_file(), f"{run} has no summary.json"
    return run


@pytest.mark.data
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_settings_equal_the_recorded_settings(path, data_path):
    # RPT-11 (0005 §4, §6.5; 0001 §9): each run's `Settings:` values equal its summary.json
    # eps, eps_dec, leak_threshold, n_resamples and seed
    root = _runs_root(data_path)
    blocks = run_blocks(_read(path))[1:]
    assert blocks, "no `Run id:` line in the Provenance section"
    for b in blocks:
        assert len(b["settings"]) == 1, b["run_id"]
        got = parse_settings(b["settings"][0])
        doc = _summary(_run_dir_of(b, root))
        assert got == {k: doc[k] for k in ("eps", "eps_dec", "leak_threshold", "n_resamples", "seed")}, b["run_id"]


@pytest.mark.data
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_prior_check_verdict_equals_the_recorded_flag(path, data_path):
    # RPT-13 (0002 change 6; 0005 §6.5): the verdict word on every `Prior check:` line
    # matches each named run's flag: TVSpeech `prior_check.flag`, FLEURS
    # `fleurs_report_gate.prior_check_flag` (False -> passed, True -> flagged, None -> undefined)
    want = set()
    for rid, _, run in _named_runs(path, data_path):
        doc = _summary(run)
        if run_dataset_of(rid) == TVSPEECH:
            flag = doc["prior_check"]["flag"]
        else:
            flag = doc["fleurs_report_gate"]["prior_check_flag"]
        want.add(VERDICT_OF_FLAG[flag])
    assert len(want) == 1, f"the named runs disagree on the prior check: {want}"
    lines = prior_lines(_read(path))
    assert lines, "no line starts with `Prior check:`"
    for line in lines:
        assert verdict(line) == next(iter(want)), line


@pytest.mark.data
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_provenance_hashes_match_the_run_files(path, data_path):
    # RPT-15 (0001 §9; 0005 §6.5; PROP-10e, hash part): each `sha256 <file>: <hex>` line
    # names a file (relative to its run's folder, or absolute) that exists and has that sha256
    root = _runs_root(data_path)
    blocks = run_blocks(_read(path))[1:]
    assert blocks and all(b["sha"] for b in blocks), "a run has no `sha256` line"
    for b in blocks:
        run = _run_dir_of(b, root)
        for line in b["sha"]:
            name, hexd = parse_sha(line)
            f = Path(name) if Path(name).is_absolute() else run / name
            assert f.is_file(), (b["run_id"], name)
            assert hashlib.sha256(f.read_bytes()).hexdigest() == hexd, (b["run_id"], name)


# ---- every printed hash, anywhere in the report (Phase B of the 0005 build) -------------------
FULL_HASH = re.compile(r"(?<![0-9a-f])([0-9a-f]{64})(?![0-9a-f])")
SHORT_HASH = re.compile(r"(?<![0-9a-f])([0-9a-f]{8})(?:…|\.\.\.)([0-9a-f]{4})(?![0-9a-f])")
HASHED_DIRS = ("runs", "results")  # small git-ignored outputs, hashed in full
MANIFEST_DIR = ("interim", "manifests")
MAX_HASHED_BYTES = 64 * 1024 * 1024


def _known_hashes(data_path: Path) -> set[str]:
    """sha256 of every file under data/runs/, data/results/ and data/interim/manifests/
    (each under 64 MB), plus every 64-hex value recorded in a run's run_manifest.json
    (the model weights' sha256, copied there from the local download records)."""
    known: set[str] = set()
    roots = [data_path / d for d in HASHED_DIRS] + [data_path.joinpath(*MANIFEST_DIR)]
    for root in roots:
        if not root.is_dir():
            continue
        for f in sorted(root.rglob("*")):
            if f.is_file() and f.stat().st_size <= MAX_HASHED_BYTES:
                known.add(hashlib.sha256(f.read_bytes()).hexdigest())
    runs = data_path / "runs"
    if runs.is_dir():
        for man in sorted(runs.glob("*/run_manifest.json")):
            known |= set(FULL_HASH.findall(man.read_text(encoding="utf-8")))
    return known


@pytest.mark.data
@pytest.mark.parametrize("path", REPORTS, ids=lambda p: p.name)
def test_every_printed_hash_matches_a_local_file(path, data_path):
    # RPT-16 (0001 §9; PROP-10e): every sha256 a run report prints, in any section, is the
    # hash of a file under the data root's runs/, results/ or interim/manifests/, or a
    # sha256 recorded in a run_manifest.json; an elided hash (8 hex…4 hex) matches the
    # prefix and suffix of one such hash. Added in qa Phase B of the 0005 build: FLEURS
    # report v1 and v2 printed `compare_vs_b69f3be.json` as `a0b60d9a…5715`, while the
    # file's hash ends in 1715; no test read hashes outside the Provenance run blocks.
    # This checks that a printed hash belongs to some local file, not to the file named
    # next to it (RPT-15 does that for the run blocks).
    _runs_root(data_path)
    known = _known_hashes(data_path)
    text = _read(path)
    bad = []
    for n, line in enumerate(text.splitlines(), 1):
        for h in FULL_HASH.findall(line):
            if h not in known:
                bad.append((n, h))
        for pre, suf in SHORT_HASH.findall(line):
            if not any(k.startswith(pre) and k.endswith(suf) for k in known):
                bad.append((n, f"{pre}…{suf}"))
    assert not bad, f"{path.name}: printed hashes that match no local file: {bad[:5]}"
