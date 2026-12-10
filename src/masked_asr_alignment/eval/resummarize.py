"""Re-summarize a recorded run without re-aligning (0004 decision 3, consequences step 4; §5.2).

Reads from `run_dir` only: `scores.jsonl`, `summary.json` (dataset, eps, eps_dec,
n_resamples, seed, leak_threshold, git_commit) and `run_manifest.json` (eps,
eps_dec, n_resamples, bootstrap_seed and leak_threshold, to cross-check
summary.json; the clip manifest's sha256), plus the clip manifest itself for
the source-group keys (`eval.groups`). It loads no model, aligns nothing and
changes nothing in `run_dir`. The one output is the JSON document written to
`out`, which has no default.

The manifest must be the one the run used: a manifest of another dataset, a
manifest that lacks a scored clip, or a manifest whose sha256 differs from the
run manifest's `data_manifests[dataset].sha256` is refused (ValueError). A
rebuilt manifest means a new run, not a re-summary (0001 §9; 0004 §5.2).

Hardening (lead decisions on qa notes N1, N2): an `out` equal to or inside
`run_dir` (both resolved: symlinks, `..`, relative to the working directory)
is refused with ValueError before any other check, so nothing is written; and
a run whose summary.json and run_manifest.json do not both record eps,
eps_dec, n_resamples, seed (`bootstrap_seed` there) and leak_threshold, non-null
and equal, is refused with ValueError.

Paths (qa B1, lead decisions PLAN-19, PLAN-20): `out` is resolved once, and
every filesystem step (existence check, mkdir, tmp file, rename) uses the
resolved path, so a written form through `run_dir` (`<run>/..`) never touches
it. Before any computation, ValueError if the resolved `out` is an existing
folder (whatever `overwrite` says) or if `<resolved out>.tmp` exists in any
form, a dangling or live symlink included (`os.path.lexists`). The tmp file is
then created exclusively (mode "x"). Side effect of resolving: if `out` is a
symlink to a file outside the run folder, that target file is replaced, not
the link.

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
import os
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


def _resolved_out(run_dir: Path, out: Path) -> Path:
    """`out` resolved once (symlinks, `..`, the working directory); ValueError if it is `run_dir` or inside it (qa N1).

    Compares resolved path parts, not string prefixes, so a sibling such as
    `<run>-resum/` or `<run>2.json` is allowed. The caller uses the returned
    path for every filesystem step (existence check, mkdir, tmp file, rename),
    so a written form that passes through `run_dir` (`<run>/..`,
    `<run>/new/../..`) never touches it (qa B1, RGRP-34).
    """
    run_r = run_dir.resolve()
    out_r = out.resolve()
    if out_r == run_r or run_r in out_r.parents:
        raise ValueError(
            f"out {out} resolves to {out_r}, which is in the run folder {run_r}; "
            "a re-summary changes nothing in run_dir (0004 consequences, step 4)"
        )
    return out_r


def _tmp_path(out_r: Path) -> Path:
    return out_r.with_name(out_r.name + ".tmp")


def _write_atomic(out_r: Path, text: str) -> None:
    """Write `text` to `<out_r>.tmp`, created exclusively (never through an existing entry), then rename onto `out_r`."""
    out_r.parent.mkdir(parents=True, exist_ok=True)
    tmp = _tmp_path(out_r)
    # PLAN-20, second guard: mode "x" is O_CREAT | O_EXCL, so it fails on any existing entry
    # and follows no symlink. Past this line the tmp file is ours, so removing it on failure
    # is safe.
    fh = open(tmp, "x", encoding="utf-8")
    try:
        with fh:
            fh.write(text)
        tmp.replace(out_r)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


# summary.json key -> run_manifest.json key (lead decision on qa note N2)
_SETTINGS = {
    "eps": "eps",
    "eps_dec": "eps_dec",
    "n_resamples": "n_resamples",
    "seed": "bootstrap_seed",
    "leak_threshold": "leak_threshold",
}


def _checked_settings(run_dir: Path, run_summary: dict, run_manifest: dict) -> dict:
    """The five run settings, after checking both files record them, non-null and equal (qa N2).

    Only the top-level settings of run_manifest.json are compared, not its
    `constants` snapshot (the code defaults). ValueError otherwise, never
    KeyError or TypeError.
    """
    s_path, m_path = run_dir / SUMMARY_FILENAME, run_dir / MANIFEST_FILENAME
    problems = []
    edge = run_summary.get("model") == metrics.EDGE
    for s_key, m_key in _SETTINGS.items():
        s_val, m_val = run_summary.get(s_key), run_manifest.get(m_key)
        if edge and s_key == "eps_dec":  # edge has no decoder: eps_dec is null in both files
            if s_val is not None or m_val is not None:
                problems.append(f"an edge run must record eps_dec null, got {s_val!r} / {m_val!r}")
            continue
        if s_val is None:
            problems.append(f"{s_path} records no {s_key!r}")
        if m_val is None:
            problems.append(f"{m_path} records no {m_key!r}")
        if s_val is not None and m_val is not None and s_val != m_val:
            problems.append(f"{s_key!r} is {s_val!r} in {s_path.name} but {m_key!r} is {m_val!r} in {m_path.name}")
    if problems:
        raise ValueError("cannot re-summarize: " + "; ".join(problems))
    return {s_key: run_summary[s_key] for s_key in _SETTINGS}


def resummarize(run_dir: Path, manifest: Path, out: Path, *, overwrite: bool = False) -> dict:
    """Recompute the clip summary and the group CIs of a recorded run; write them to `out`.

    Raises ValueError, before anything else and with nothing written, if `out`
    resolved is `run_dir` resolved or inside it (qa N1). Then ValueError if the
    resolved `out` is an existing folder (PLAN-19) or `<resolved out>.tmp`
    exists in any form (PLAN-20), and FileExistsError if `out` exists and not
    `overwrite`; all of these come before any computation, and every write
    uses the resolved path (qa B1). ValueError if summary.json and
    run_manifest.json do not both record eps, eps_dec, n_resamples, seed
    (`bootstrap_seed`) and leak_threshold with equal values (qa N2), and for a
    manifest that is of another dataset, differs from the recorded one, or
    lacks a scored clip.
    """
    from masked_asr_alignment.data.manifest import read_manifest
    from masked_asr_alignment.eval.run import _git_state, main_split

    run_dir = Path(run_dir)
    manifest = Path(manifest)
    out = Path(out)
    # N1: first, before any existence or overwrite check, so nothing is ever written there.
    # From here on only the resolved path is used on the filesystem (qa B1).
    out_r = _resolved_out(run_dir, out)
    if out_r.is_dir():  # PLAN-19: whatever `overwrite` says, before any computation
        raise ValueError(f"out {out} resolves to {out_r}, an existing folder; give a file path")
    tmp = _tmp_path(out_r)
    if os.path.lexists(tmp):  # PLAN-20: an existing entry, a live or a dangling symlink
        raise ValueError(f"{tmp} exists (file, folder or symlink); remove it first, it is never written through")
    if out_r.exists() and not overwrite:
        raise FileExistsError(f"{out} exists; pass overwrite=True")

    run_summary = _read_json(run_dir / SUMMARY_FILENAME)
    run_manifest = _read_json(run_dir / MANIFEST_FILENAME)
    settings = _checked_settings(run_dir, run_summary, run_manifest)
    dataset = run_summary["dataset"]
    eps, eps_dec = settings["eps"], settings["eps_dec"]
    if eps == "unset":  # a threshold not fixed yet; the run used 0
        eps = 0.0
    n_resamples, seed = int(settings["n_resamples"]), int(settings["seed"])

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

    # edge FLEURS: the main result is the test split (0010 decision 13 (a))
    results, _ = main_split(results, clips, dataset, run_summary.get("model"))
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
    _write_atomic(out_r, json.dumps(doc, ensure_ascii=False, indent=2, default=_json_default) + "\n")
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
