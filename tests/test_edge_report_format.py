"""0010: report markers for edge run reports (decisions 1, 12, 13, 14), and the
never-pooled rule between model A and edge reports.

Owner: evaluation-analyst (docs/reports/). No edge report exists yet: the tests over
real reports skip until the first one lands (step 5 of 0010's order of work); the
self-checks run the checker on synthetic reports now.

Which files: an edge run report is `docs/reports/*-edge-*-run.md` (qa proposal), named
with exactly one dataset ("tvspeech" or "fleurs"). `test_report_format.py` (0005 §4,
model A) leaves these files out, because three of its markers do not fit edge: the
`Settings:` line has eps_dec, the FLEURS caveat "Whether the model was trained on FLEURS
is not stated." is false for edge (decision 13), and the prior check needs the decoder.

Markers of an edge run report (qa proposal; the literal sentences of decisions 13 and 14
are verbatim, the rest is proposed and listed as catalog question 3):
- a line `Model: typhoon-ai/typhoon-asr-edge @ <full 40-hex revision>, 12.5 frames per second`
  (decision 12: "Every report states the model, revision and frame rate");
- `## Provenance` with `Run id:` / `Commit:` per run, as in 0005 §4, and per run one line
  `Settings: eps=<n>, leak_threshold=<n>, n_resamples=<int>, seed=<int>` (no eps_dec);
- `## Dropped clips`, as in 0005 §4;
- the caveats: every edge report "TVSpeech and FLEURS results are never pooled.",
  "Model A and edge results are never pooled." (proposed wording of decision 12) and the
  decision 14 sentence; with TVSpeech data, the TVSpeech credit; a FLEURS report "FLEURS
  results are reported without ground truth.", "Sentence-id grouping does not cover shared
  speakers or articles." and a `## Validation split` section holding the decision 13
  sentence; never "Whether the model was trained on FLEURS is not stated."
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import _edge_helpers as E
from test_report_format import (
    COMMIT_LINE,
    CREDIT,
    GROUPING,
    NO_TRUTH,
    POOLED,
    RUN_ID_LINE,
    TRAINED,
    VALUE,
    _BULLET,
    provenance_runs,
    run_reports,
    section,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = REPO_ROOT / "docs" / "reports"

MODELS_POOLED = "Model A and edge results are never pooled."
MODEL_LINE = re.compile(_BULLET + r"Model:\s*`?typhoon-ai/typhoon-asr-edge`?\s*@\s*`?([0-9a-f]{40})`?,\s*"
                        r"12\.5 frames per second\b")
EDGE_SETTINGS_LINE = re.compile(_BULLET + r"Settings:(.*)$")
_NUM = r"(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"
EDGE_SETTINGS_VALUE = re.compile(r"^\s*`?eps=" + _NUM + r", leak_threshold=" + _NUM
                                 + r", n_resamples=(\d+), seed=(\d+)`?\s*$")


def edge_reports(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*-edge-*-run.md") if "listening-list" not in p.name)


def dataset_of(path: Path) -> str:
    found = [d for d in ("tvspeech", "fleurs") if d in path.name]
    assert len(found) == 1, f"{path.name}: the file name must name exactly one dataset, got {found}"
    return found[0]


def edge_settings(text: str) -> list[tuple[str, dict]]:
    """[(run id, settings)] from the Provenance run blocks; asserts one Settings line per run."""
    sec = section(text, "## Provenance")
    assert sec is not None, "no `## Provenance` section"
    blocks: list[list] = []
    for line in sec:
        m = RUN_ID_LINE.match(line)
        if m:
            v = VALUE.match(m.group(1))
            blocks.append([v.group(1) if v else m.group(1).strip(), []])
            continue
        m = EDGE_SETTINGS_LINE.match(line)
        if m:
            assert blocks, f"`Settings:` before any `Run id:`: {line!r}"
            blocks[-1][1].append(m.group(1))
    out = []
    for rid, lines in blocks:
        assert len(lines) == 1, f"run {rid}: {len(lines)} `Settings:` lines"
        m = EDGE_SETTINGS_VALUE.match(lines[0])
        assert m, f"run {rid}: `Settings:` must read `eps=…, leak_threshold=…, n_resamples=…, seed=…`: {lines[0]!r}"
        eps, leak, n_res, seed = m.groups()
        out.append((rid, {"eps": float(eps), "leak_threshold": float(leak), "n_resamples": int(n_res),
                          "seed": int(seed)}))
    return out


def check_edge_report(text: str, dataset: str) -> None:
    """Assert every 0010 marker of an edge run report of `dataset` ("tvspeech" or "fleurs")."""
    models = [MODEL_LINE.match(line) for line in text.splitlines()]
    models = [m for m in models if m]
    assert models, "no `Model: typhoon-ai/typhoon-asr-edge @ <revision>, 12.5 frames per second` line"
    assert all(m.group(1) == E.EDGE_REVISION for m in models), [m.group(1) for m in models]
    runs = provenance_runs(text)
    assert dataset in {("tvspeech" if "tvspeech" in rid else "fleurs" if "fleurs" in rid else "?") for rid, _ in runs}
    edge_settings(text)
    assert section(text, "## Dropped clips") is not None, "no `## Dropped clips` section"
    flat = " ".join(text.split())
    need = [POOLED, MODELS_POOLED, E.NUMBER_STYLE_CAVEAT]
    uses_tv = dataset == "tvspeech" or any("tvspeech" in rid for rid, _ in runs)
    if uses_tv:
        need.append(CREDIT)
    if dataset == "fleurs":
        need += [NO_TRUTH, GROUPING]
        val = section(text, "## Validation split")
        assert val is not None, "a FLEURS edge report needs a `## Validation split` section (decision 13 (a))"
        assert E.VALIDATION_CAVEAT in " ".join(" ".join(val).split()), "the decision 13 caveat is not in it"
    missing = [s for s in need if s not in flat]
    assert not missing, f"missing caveats: {missing}"
    assert TRAINED not in flat, "edge was trained on FLEURS Thai train; that sentence is false for edge"


# ---- the selection ------------------------------------------------------------------------------
def test_edge_reports_are_selected_by_name_and_left_out_of_the_model_a_checks(tmp_path):
    # ERPT-00 (decision 1: model A reports stay as history; decision 12): `*-edge-*-run.md` files
    # are edge reports; 0005 §4's checker (test_report_format.run_reports) takes only the others
    names = ["2026-11-25-tvspeech-run.md", "2026-11-26-fleurs-run.md", "2026-12-20-edge-tvspeech-run.md",
             "2026-12-21-edge-fleurs-run.md", "2026-12-21-edge-listening-list-run.md", "notes.md"]
    for n in names:
        (tmp_path / n).write_text("x", encoding="utf-8")
    assert [p.name for p in edge_reports(tmp_path)] == ["2026-12-20-edge-tvspeech-run.md",
                                                        "2026-12-21-edge-fleurs-run.md"]
    assert [p.name for p in run_reports(tmp_path)] == ["2026-11-25-tvspeech-run.md", "2026-11-26-fleurs-run.md"]


# ---- self-checks of the checker on synthetic reports ----------------------------------------------
def _report(dataset: str) -> str:
    runs = ["20261220-edge-tvspeech-full-abc1234"]
    if dataset == "fleurs":
        runs.insert(0, "20261221-edge-fleurs-full-abc1234")
    prov = "\n".join(f"- Run id: `{r}`\n- Commit: `abc1234`\n- Settings: eps=0.03, leak_threshold=0.4, "
                     f"n_resamples=1000, seed=20261121\n- sha256 summary.json: {'a' * 64}" for r in runs)
    fleurs = ""
    if dataset == "fleurs":
        fleurs = (f"\n{NO_TRUTH}\n{GROUPING}\n\n## Validation split\nThe dev clips, reported separately. "
                  f"Caveat: {E.VALIDATION_CAVEAT}\n")
    return (f"# Edge {dataset} run\n\nModel: typhoon-ai/typhoon-asr-edge @ {E.EDGE_REVISION}, 12.5 frames per "
            f"second (80 ms)\n\n{POOLED}\n{MODELS_POOLED}\n{E.NUMBER_STYLE_CAVEAT}\n{CREDIT}\n{fleurs}\n"
            f"## Provenance\n{prov}\n\n## Dropped clips\nnone\n")


@pytest.mark.parametrize("dataset", ["tvspeech", "fleurs"])
def test_the_checker_accepts_a_complete_report(dataset):
    # SELF-E01 (qa's own checker): a synthetic report with every marker passes
    check_edge_report(_report(dataset), dataset)


MUTANTS = {
    "no model line": lambda t: re.sub(r"(?m)^Model:.*$", "", t),
    "short revision": lambda t: t.replace(E.EDGE_REVISION, E.EDGE_REVISION[:7]),
    "no frame rate": lambda t: t.replace("12.5 frames per second", "80 ms frames"),
    "model A's FLEURS sentence": lambda t: t + f"\n{TRAINED}\n",
    "no number-style caveat": lambda t: t.replace(E.NUMBER_STYLE_CAVEAT, ""),
    "no models-pooled sentence": lambda t: t.replace(MODELS_POOLED, ""),
    "eps_dec in Settings": lambda t: t.replace("eps=0.03, leak", "eps=0.03, eps_dec=0.5, leak"),
    "no dropped clips": lambda t: t.replace("## Dropped clips", "## Dropped"),
}


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_the_checker_rejects_a_broken_report(name):
    # SELF-E02 (qa's own checker): each mutant of the complete FLEURS report fails
    with pytest.raises(AssertionError):
        check_edge_report(MUTANTS[name](_report("fleurs")), "fleurs")


def test_the_checker_needs_the_validation_section_in_fleurs_reports():
    # SELF-E03 (decision 13 (a)): a FLEURS report without `## Validation split` fails; a
    # TVSpeech report does not need one
    t = _report("fleurs").replace("## Validation split", "## Other")
    with pytest.raises(AssertionError):
        check_edge_report(t, "fleurs")
    assert "## Validation split" not in _report("tvspeech")


# ---- the real edge reports (skip until the first one exists) -------------------------------------
REPORTS = edge_reports(REPORTS_DIR)


def _edge_reports_or_skip() -> list[Path]:
    if not REPORTS:
        pytest.skip("no edge run report yet (0010 order of work, step 5)")
    return REPORTS


def test_every_edge_report_has_the_markers():
    # ERPT-01 (decisions 12, 13, 14): every marker above, in every edge run report
    for p in _edge_reports_or_skip():
        check_edge_report(p.read_text(encoding="utf-8"), dataset_of(p))


@pytest.mark.data
def test_edge_reports_name_edge_runs_with_their_settings(data_path):
    # ERPT-02 (decision 12; 0005 §4): each named run folder is an edge run at the pinned
    # revision; its Settings line equals its summary.json; a FLEURS run's main split is test
    reports = _edge_reports_or_skip()
    root = data_path / "runs"
    for p in reports:
        text = p.read_text(encoding="utf-8")
        settings = dict(edge_settings(text))
        for rid, commit in provenance_runs(text):
            run = root / rid
            s = json.loads((run / "summary.json").read_text(encoding="utf-8"))
            man = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
            assert man["model"] == s["model"] == "edge", rid
            assert man["model_revision"] == E.EDGE_REVISION, rid
            assert s["git_commit"].startswith(commit), rid
            assert settings[rid] == {k: s[k] for k in ("eps", "leak_threshold", "n_resamples", "seed")}, rid
            if "fleurs" in rid:
                assert s["main_split"] == "test", rid


@pytest.mark.data
def test_model_a_reports_name_only_model_a_runs(data_path):
    # ERPT-03 (decision 1: model A runs are history; decision 12: never pooled): every run a
    # model A report names is a model A run (no `model` key, or "model_a")
    root = data_path / "runs"
    if not root.is_dir():
        pytest.skip(f"{root} not present")
    a_reports = run_reports(REPORTS_DIR)
    assert a_reports
    named = {rid for p in a_reports for rid, _ in provenance_runs(p.read_text(encoding="utf-8"))}
    if not all((root / rid).is_dir() for rid in named):
        pytest.skip(f"the recorded model A runs are not under {root} (history, not in a fresh setup)")
    for p in a_reports:
        for rid, _ in provenance_runs(p.read_text(encoding="utf-8")):
            man = json.loads((root / rid / "run_manifest.json").read_text(encoding="utf-8"))
            assert man.get("model", "model_a") == "model_a", (p.name, rid)
