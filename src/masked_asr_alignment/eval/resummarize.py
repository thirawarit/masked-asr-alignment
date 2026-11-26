"""Re-summarize a recorded run without re-aligning (0004 decision 3, consequences step 4; §5.2).

Reads from `run_dir` only: `scores.jsonl`, `summary.json` (dataset, eps, eps_dec,
n_resamples, seed) and `run_manifest.json` (the clip manifest's sha256), plus
the clip manifest itself for the source-group keys (`eval.groups`). It loads no
model, aligns nothing and changes nothing in `run_dir`. The one output is the
JSON document written to `out`, which has no default.

The manifest must be the one the run used: a manifest of another dataset, a
manifest that lacks a scored clip, or a manifest whose sha256 differs from the
run manifest's `data_manifests[dataset].sha256` is refused (ValueError). A
rebuilt manifest means a new run, not a re-summary (0001 §9; 0004 §5.2).

Document keys: `dataset, run_dir, grouping_key, eps, eps_dec, n_resamples, seed,
n_results, summary` (the clip-level `metrics.summarize`, recomputed) and
`group_ci` (`metrics.group_cis`; None for a dataset without a key), plus
provenance: `manifest, manifest_sha256, run_git_commit, git_commit, git_dirty,
min_groups_for_ci, min_decoder_spans_for_ci`.

CLI: `python -m masked_asr_alignment.eval.resummarize --run R --manifest M --out O [--overwrite]`.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Sequence

from masked_asr_alignment.eval import groups as grouping
from masked_asr_alignment.eval import metrics
from masked_asr_alignment.eval.run_io import (
    MANIFEST_FILENAME,
    SCORES_FILENAME,
    read_score_records,
    sha256_file,
    span_results_from_records,
)

__all__ = ["resummarize", "main"]

log = logging.getLogger(__name__)

SUMMARY_FILENAME = "summary.json"


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_default(obj):
    if isinstance(obj, Path):
        return str(obj)
    if hasattr(obj, "item"):
        return obj.item()
    raise TypeError(f"not JSON serializable: {type(obj).__name__}")


def resummarize(run_dir: Path, manifest: Path, out: Path, *, overwrite: bool = False) -> dict:
    """Recompute the clip summary and the group CIs of a recorded run; write them to `out`.

    Raises FileExistsError if `out` exists and not `overwrite`, and ValueError
    for a manifest that is of another dataset, differs from the recorded one,
    or lacks a scored clip.
    """
    from masked_asr_alignment.data.manifest import read_manifest
    from masked_asr_alignment.eval.run import _git_state

    run_dir = Path(run_dir)
    manifest = Path(manifest)
    out = Path(out)
    if out.exists() and not overwrite:
        raise FileExistsError(f"{out} exists; pass overwrite=True")

    run_summary = _read_json(run_dir / SUMMARY_FILENAME)
    run_manifest = _read_json(run_dir / MANIFEST_FILENAME)
    dataset = run_summary["dataset"]
    eps, eps_dec = run_summary["eps"], run_summary["eps_dec"]
    n_resamples, seed = int(run_summary["n_resamples"]), int(run_summary["seed"])

    clips = read_manifest(manifest)
    datasets = sorted({c.dataset for c in clips})
    if datasets != [dataset]:
        raise ValueError(f"{manifest} holds {datasets}; the run in {run_dir} is {dataset!r} (0001 §8)")
    recorded = (run_manifest.get("data_manifests") or {}).get(dataset) or {}
    want_sha = recorded.get("sha256")
    got_sha = sha256_file(manifest)
    if want_sha is None:
        raise ValueError(f"{run_dir / MANIFEST_FILENAME} records no sha256 for {dataset!r}; cannot check {manifest}")
    if got_sha != want_sha:
        raise ValueError(
            f"{manifest} sha256 {got_sha} differs from the run's {want_sha} ({recorded.get('path')}); "
            "a rebuilt manifest means a new run, not a re-summary (0004 §5.2)"
        )

    results = span_results_from_records(read_score_records(run_dir / SCORES_FILENAME))
    if any(r.dataset != dataset for r in results):
        raise ValueError(f"{run_dir / SCORES_FILENAME} holds results of another dataset than {dataset!r}")
    known = {c.clip_id for c in clips}
    missing = sorted({r.clip_id for r in results} - known)
    if missing:
        raise ValueError(f"{len(missing)} scored clips are not in {manifest}, e.g. {missing[0]!r}")

    rule = grouping.grouping_key(dataset)
    summary = metrics.summarize(results, eps, eps_dec, n_resamples=n_resamples, seed=seed) if results else None
    group_ci = None
    if rule is not None and results:
        group_ci = metrics.group_cis(
            results, grouping.group_keys(clips), eps, eps_dec, n_resamples=n_resamples, seed=seed
        )

    commit, dirty = _git_state()
    doc = {
        "dataset": dataset,
        "run_dir": str(run_dir),
        "grouping_key": rule,
        "eps": eps,
        "eps_dec": eps_dec,
        "n_resamples": n_resamples,
        "seed": seed,
        "n_results": len(results),
        "summary": summary,
        "group_ci": group_ci,
        "manifest": str(manifest),
        "manifest_sha256": got_sha,
        "run_git_commit": run_summary.get("git_commit", run_manifest.get("git_commit")),
        "git_commit": commit,
        "git_dirty": dirty,
        "min_groups_for_ci": metrics.MIN_GROUPS_FOR_CI,
        "min_decoder_spans_for_ci": metrics.MIN_DECODER_SPANS_FOR_CI,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2, default=_json_default) + "\n", encoding="utf-8")
    tmp.replace(out)
    return doc


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Re-summarize a recorded run with both CIs (0004 decision 3).")
    p.add_argument("--run", type=Path, required=True, help="run folder holding scores.jsonl, summary.json, "
                                                           "run_manifest.json (read only)")
    p.add_argument("--manifest", type=Path, required=True, help="the clip manifest the run used")
    p.add_argument("--out", type=Path, required=True, help="output JSON file")
    p.add_argument("--overwrite", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    doc = resummarize(a.run, a.manifest, a.out, overwrite=a.overwrite)
    overall = (doc["group_ci"] or {}).get("overall", {})
    log.info("%s: %d spans; %s groups; win-rate group CI %s; written to %s", doc["dataset"], doc["n_results"],
             overall.get("n_groups"), overall.get("win_rate_cardinal_group_ci"), a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
