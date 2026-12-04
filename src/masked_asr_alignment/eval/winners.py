"""The per-span winners file (`winners_by_span.jsonl`) from a finished run (0007).

Reads from `run_dir` only: `scores.jsonl`, `exclusions.jsonl`, `summary.json`
(dataset, eps, eps_dec) and `run_manifest.json` (eps, eps_dec, to cross-check
summary.json). It loads no model, aligns nothing and changes nothing in
`run_dir`. The one output is the JSONL file written to `out`, which has no
default.

Rows (0007 decision 3), one JSON line per span:
- the scored spans first, in record order. `status` is "winner" or "tie" by
  `metrics.winner` with the run's eps and eps_dec (the span's deciding scorer; a
  tie is |Δ| < ε or |ΔDEC| < ε_dec, strictly). `delta` is `metrics.delta` (CTC) or
  `metrics.decoder_delta` (decoder), positive meaning cardinal, and `threshold`
  is ε or ε_dec. `winner_text` is the winning main record's `text`, and
  `winner_reading` is `winner_text[span_start:span_end]` with that record's
  offsets; both are null on a tie. `bpe_cross` is the span-level flag
  (`span_bpe_cross`). `latin_adjacent` spans are kept and flagged (decision 4);
- then the excluded spans: an item of `exclusions.jsonl` with a `span_id` whose
  span has no score record, one row per span however many items it has, in
  file order (clarification 1). `reason` is the first item's reason. Every
  score, text, flag and variant field is null (clarification 3). Items without
  a `span_id`, and items about scored spans, add no row.

Variants (decision 5, clarification 2): the text is always the main winner's.
`variant_best` is the `eval.variants` rule-2 flag; `best_variant` and
`best_variant_text` name the variant that beats both main readings by the
largest margin under the deciding scorer, equal margins going to the earlier
record, and are null when `variant_best` is false. The margin is taken over the
better of the two main readings, on the measure `variants._judge` uses (lead
decision 2026-12-04), not the rule-1 margin against the paired main reading.

Guards (decision 6), as in `eval.resummarize` and with its helpers: an `out`
equal to or inside `run_dir` (resolved) is refused with ValueError before any
other check; ValueError if the resolved `out` is an existing folder or
`<resolved out>.tmp` exists in any form; FileExistsError if `out` exists and not
`overwrite`; ValueError if summary.json and run_manifest.json do not both
record eps and eps_dec, non-null and equal. All of these come before anything
is written. The file is written to `<out>.tmp` (created exclusively) and then
renamed.

CLI: `python -m masked_asr_alignment.eval.winners --run R --out O [--overwrite]`.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

from masked_asr_alignment.eval import metrics
from masked_asr_alignment.eval import variants as var_rule
from masked_asr_alignment.eval.resummarize import (
    SUMMARY_FILENAME,
    _json_default,
    _read_json,
    _resolved_out,
    _tmp_path,
    _write_atomic,
)
from masked_asr_alignment.eval.run_io import (
    MANIFEST_FILENAME,
    SCORES_FILENAME,
    read_score_records,
    span_results_from_records,
)

__all__ = ["export_winners", "main", "EXCLUSIONS_FILENAME"]

log = logging.getLogger(__name__)

EXCLUSIONS_FILENAME = "exclusions.jsonl"
WINNER = "winner"
EXCLUDED = "excluded"

_FLAGS = ("latin_adjacent", "digit_leak", "bpe_cross", "multi_span")
_NULL_WHEN_EXCLUDED = (
    "winner", "winner_text", "winner_reading", "digit_text", "cardinal_text",
    "scorer", "delta", "threshold", *_FLAGS, "variant_best", "best_variant", "best_variant_text",
)


def _checked_eps(run_dir: Path, run_summary: dict, run_manifest: dict) -> tuple[float, float]:
    """eps and eps_dec, after checking summary.json and run_manifest.json both record them, non-null and equal."""
    s_path, m_path = run_dir / SUMMARY_FILENAME, run_dir / MANIFEST_FILENAME
    problems = []
    for key in ("eps", "eps_dec"):
        s_val, m_val = run_summary.get(key), run_manifest.get(key)
        if s_val is None:
            problems.append(f"{s_path} records no {key!r}")
        if m_val is None:
            problems.append(f"{m_path} records no {key!r}")
        if s_val is not None and m_val is not None and s_val != m_val:
            problems.append(f"{key!r} is {s_val!r} in {s_path.name} but {m_val!r} in {m_path.name}")
    if problems:
        raise ValueError("cannot export winners: " + "; ".join(problems))
    return run_summary["eps"], run_summary["eps_dec"]


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _margin_over_better_main(span, rec: Mapping[str, Any], measure: str) -> float:
    """How far a variant beats the better main reading, on `measure` as `variants._judge` chose it.

    CTC span score: higher is better, margin = variant - max(main). Decoder CE: lower
    is better, margin = min(main) - variant. Positive means the variant is better.
    """
    v = float(rec[measure])
    d, c = var_rule._value(span.digit, measure, span.key), var_rule._value(span.cardinal, measure, span.key)
    if measure == var_rule.SPAN_SCORE:
        return v - max(d, c)
    return min(d, c) - v


def _best_variants(records: Sequence[Mapping[str, Any]], eps: float, eps_dec: float) -> dict[tuple, dict]:
    """(dataset, clip_id, span_id) -> the variant record beating both main readings by the largest margin.

    Uses the `eval.variants` rules: a variant qualifies when it beats the better
    main reading by more than the threshold (rule 2); among those, the largest
    margin over the better main reading wins (lead decision on 0007, not the
    rule-1 margin against the paired main), equal margins going to the earlier
    record. Spans without a qualifying variant are absent.
    """
    if not records:
        return {}
    out = {}
    for span in var_rule._spans(records):
        best, best_margin = None, None
        for rec in span.variants:
            judged = var_rule._judge(span, rec, eps, eps_dec)
            if judged is None or not judged.beats_both:
                continue
            margin = _margin_over_better_main(span, rec, judged.comparison.measure)
            if best is None or margin > best_margin:  # strict: an equal margin keeps the earlier record
                best, best_margin = rec, margin
        if best is not None:
            out[span.key] = best
    return out


def _scored_rows(records: Sequence[Mapping[str, Any]], eps: float, eps_dec: float) -> list[dict]:
    mains = {(r["dataset"], r["clip_id"], r["span_id"], r["reading"]): r for r in records if r["main"]}
    best = _best_variants(records, eps, eps_dec)
    rows = []
    for res in span_results_from_records(records):
        key = (res.dataset, res.clip_id, res.span_id)
        d, c = mains[(*key, metrics.DIGIT)], mains[(*key, metrics.CARDINAL)]
        decided = metrics.winner(res, eps, eps_dec)
        if res.scorer == metrics.DECODER:
            delta, threshold = metrics.decoder_delta(res), eps_dec
        else:
            delta, threshold = metrics.delta(res), eps
        if decided == metrics.TIE:
            status, winner_text, winner_reading = metrics.TIE, None, None
        else:
            win = d if decided == metrics.DIGIT else c
            status, winner_text = WINNER, win["text"]
            winner_reading = winner_text[win["span_start"]:win["span_end"]]
        v = best.get(key)
        rows.append({
            "dataset": res.dataset,
            "clip_id": res.clip_id,
            "span_id": res.span_id,
            "format": res.format,
            "span_text": d.get("span_text"),
            "value": d.get("value"),
            "status": status,
            "winner": None if decided == metrics.TIE else decided,
            "winner_text": winner_text,
            "winner_reading": winner_reading,
            "digit_text": d["text"],
            "cardinal_text": c["text"],
            "scorer": res.scorer,
            "delta": delta,
            "threshold": threshold,
            "latin_adjacent": res.latin_adjacent,
            "digit_leak": res.digit_leak,
            "bpe_cross": res.bpe_cross,
            "multi_span": res.multi_span,
            "variant_best": v is not None,
            "best_variant": None if v is None else v["reading"],
            "best_variant_text": None if v is None else v["text"],
            "reason": None,
        })
    return rows


def _excluded_rows(items: Sequence[Mapping[str, Any]], scored: set[tuple[str, str]], dataset: str) -> list[dict]:
    rows, seen = [], set()
    for x in items:
        sid = x.get("span_id")
        if sid is None:
            continue
        key = (x.get("clip_id"), sid)
        if key in scored or key in seen:
            continue
        seen.add(key)
        row = {
            "dataset": x.get("dataset", dataset),
            "clip_id": x.get("clip_id"),
            "span_id": sid,
            "format": x.get("format"),
            "span_text": x.get("span_text"),
            "value": x.get("value"),
            "status": EXCLUDED,
        }
        row.update({k: None for k in _NULL_WHEN_EXCLUDED})
        row["reason"] = x.get("reason")
        rows.append(row)
    return rows


def export_winners(run_dir: Path, out: Path, *, overwrite: bool = False) -> Path:
    """Write the per-span winners file of the run in `run_dir` to `out`; return the path written (resolved).

    Raises ValueError, before anything else and with nothing written, if `out`
    resolved is `run_dir` resolved or inside it; then ValueError if the
    resolved `out` is an existing folder or `<resolved out>.tmp` exists, and
    FileExistsError if `out` exists and not `overwrite`; then ValueError if
    summary.json and run_manifest.json do not both record eps and eps_dec,
    non-null and equal.
    """
    run_dir = Path(run_dir)
    out = Path(out)
    out_r = _resolved_out(run_dir, out)  # first, so nothing is ever written in run_dir
    if out_r.is_dir():
        raise ValueError(f"out {out} resolves to {out_r}, an existing folder; give a file path")
    tmp = _tmp_path(out_r)
    if os.path.lexists(tmp):
        raise ValueError(f"{tmp} exists (file, folder or symlink); remove it first, it is never written through")
    if out_r.exists() and not overwrite:
        raise FileExistsError(f"{out} exists; pass overwrite=True")

    run_summary = _read_json(run_dir / SUMMARY_FILENAME)
    run_manifest = _read_json(run_dir / MANIFEST_FILENAME)
    eps, eps_dec = _checked_eps(run_dir, run_summary, run_manifest)

    records = read_score_records(run_dir / SCORES_FILENAME)
    rows = _scored_rows(records, eps, eps_dec)
    scored = {(r["clip_id"], r["span_id"]) for r in rows}
    dataset = run_summary.get("dataset", run_manifest.get("dataset"))
    rows += _excluded_rows(_read_jsonl(run_dir / EXCLUSIONS_FILENAME), scored, dataset)

    text = "".join(json.dumps(r, ensure_ascii=False, default=_json_default) + "\n" for r in rows)
    _write_atomic(out_r, text)
    return out_r


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Write the per-span winners file of a finished run (0007).")
    p.add_argument("--run", type=Path, required=True, help="run folder holding scores.jsonl, exclusions.jsonl, "
                                                           "summary.json, run_manifest.json (read only)")
    p.add_argument("--out", type=Path, required=True, help="output JSONL file, outside the run folder")
    p.add_argument("--overwrite", action="store_true", help="replace an existing output file")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    path = export_winners(a.run, a.out, overwrite=a.overwrite)
    with path.open(encoding="utf-8") as f:
        counts = Counter(json.loads(line)["status"] for line in f if line.strip())
    log.info("%d spans (%s); written to %s", sum(counts.values()),
             ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
