"""The per-clip winners file (`winners_by_clip.jsonl`) from a finished run (0008).

0008 replaces the per-span output of 0007. 0007's winner rule (decision 2),
variant rule (decision 5, clarification 2 as refined) and guards (decision 6)
still apply, to the span objects inside each clip's `spans`.

Reads, and never changes: `scores.jsonl`, `exclusions.jsonl`, `summary.json`
(dataset, eps, eps_dec, clip selection) and `run_manifest.json` (eps, eps_dec,
the manifest sha256) from `run_dir`, and the clip manifest `manifest` (each
clip's transcript and `duration_s`). It loads no model and aligns nothing. The
one output is the JSONL file written to `out`, which has no default.

The manifest (decision 1): it must hold only the run's dataset, and its sha256
must equal `run_manifest.json`'s `data_manifests[dataset].sha256`, as in
`eval.resummarize`; otherwise ValueError.

The clip text (decision 2): `source_text` is `prenormalize(transcript)`, the
text the run scored. The spans are found with the run's function
(`recover_spoken_spans` on TVSpeech, `detect_spans` otherwise), with ids s0,
s1, .... Every span must be in the run files (a score record, or an
`exclusions.jsonl` item with its span id) with the same `span_text`; a span the
run files lack, a differing span text, or a run-file span the export does not
find is ValueError (clarification 2). Each span is then replaced, right to left:
- a winner by the winning main record's `text[span_start:span_end]` (0007's
  `winner_reading`), also when a variant is flagged (0007 decision 5);
- a single digit (an exclusion item with reason `single_digit`) by the reading
  `make_candidates` builds for it, with its unit (clarification 1). If the digit
  and cardinal readings differ, the span is kept as written with status
  "excluded" and reason `single_digit_mismatch`;
- a tie or an excluded span is kept as written (`reading_text` = `span_text`).
Text outside the spans is unchanged.

One JSON line per clip, in manifest order (decision 3): `dataset`, `clip_id`,
`duration` (`duration_s` rounded to 3 decimals, decision 3b), `text`,
`source_text`, `status` ("clear", "unclear" or "no_numbers"), `unclear_spans`
(span order) and `spans`. Each span object has `span_id`, `format`,
`span_text`, `span_start` and `span_duration` (the score records' common window
W in seconds by `align.window.frames_to_seconds`, rounded to 3 decimals; null
for single-digit and excluded spans, decision 3a), `status` ("winner", "tie",
"excluded", "single_digit"), `reading`, `reading_text`, `reason`, `scorer`,
`delta` (positive means cardinal), `threshold`, `latin_adjacent`,
`digit_leak`, `bpe_cross` (span level, `span_bpe_cross`), `variant_best`,
`best_variant`, `best_variant_text`. A field with no meaning for a span is null
(0007 clarification 3; 0008 clarifications 3, 4).

Partial runs (decision 5, clarification 2): when the run selected every
manifest clip (`n_selected` equal to the manifest count), every manifest clip
is written, `no_numbers` clips included. Otherwise only the clips whose id is
in `scores.jsonl` or `exclusions.jsonl` are written, and the printed summary
says the run is partial.

Guards (decision 6, as in `eval.resummarize` and with its helpers): an `out`
equal to or inside `run_dir` (resolved) is refused with ValueError before any
other check; ValueError if the resolved `out` is an existing folder or
`<resolved out>.tmp` exists in any form; FileExistsError if `out` exists and not
`overwrite`; ValueError if summary.json and run_manifest.json do not both
record eps and eps_dec, non-null and equal; then the manifest and span checks.
All of these come before anything is written. The file is written to
`<out>.tmp` (created exclusively) and then renamed.

CLI: `python -m masked_asr_alignment.eval.winners --run R --manifest M --out O [--overwrite]`.
After writing it prints the clip counts by status, the unclear clips (up to
20, one line each with span ids and reasons, "tie" for a tie) and the path
(decision 4).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from collections import Counter
from dataclasses import dataclass, field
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
    sha256_file,
    span_results_from_records,
)

__all__ = ["export_winners", "main", "EXCLUSIONS_FILENAME"]

log = logging.getLogger(__name__)

EXCLUSIONS_FILENAME = "exclusions.jsonl"
TVSPEECH = "tvspeech"

# clip status
CLEAR, UNCLEAR, NO_NUMBERS = "clear", "unclear", "no_numbers"
# span status
WINNER, TIE, EXCLUDED, SINGLE_DIGIT = "winner", metrics.TIE, "excluded", "single_digit"
SINGLE_DIGIT_MISMATCH = "single_digit_mismatch"
MAX_LISTED = 20

_NULL_UNSCORED = (
    "span_start", "span_duration", "reading", "scorer", "delta", "threshold",
    "digit_leak", "bpe_cross", "variant_best", "best_variant", "best_variant_text",
)


@dataclass
class _Export:
    path: Path
    rows: list[dict]
    n_manifest: int
    n_selected: int | None
    partial: bool
    counts: Counter = field(default_factory=Counter)


def _checked_eps(run_dir: Path, run_summary: dict, run_manifest: dict) -> tuple[float, float]:
    """eps and eps_dec, after checking summary.json and run_manifest.json both record them, non-null and equal."""
    s_path, m_path = run_dir / SUMMARY_FILENAME, run_dir / MANIFEST_FILENAME
    problems = []
    edge = run_summary.get("model") == metrics.EDGE
    for key in ("eps", "eps_dec"):
        s_val, m_val = run_summary.get(key), run_manifest.get(key)
        if edge and key == "eps_dec":  # edge has no decoder: eps_dec is null in both files
            if s_val is not None or m_val is not None:
                problems.append(f"an edge run must record eps_dec null, got {s_val!r} / {m_val!r}")
            continue
        if s_val is None:
            problems.append(f"{s_path} records no {key!r}")
        if m_val is None:
            problems.append(f"{m_path} records no {key!r}")
        if s_val is not None and m_val is not None and s_val != m_val:
            problems.append(f"{key!r} is {s_val!r} in {s_path.name} but {m_val!r} in {m_path.name}")
    if problems:
        raise ValueError("cannot export winners: " + "; ".join(problems))
    eps = run_summary["eps"]
    return (0.0 if eps == UNSET else eps), run_summary["eps_dec"]


def _checked_manifest(run_dir: Path, manifest: Path, dataset: str, run_manifest: dict) -> list:
    """The manifest's clips, after checking they are the run's dataset and the sha256 is the run's (decision 1)."""
    from masked_asr_alignment.data.manifest import read_manifest

    clips = read_manifest(manifest)
    datasets = sorted({c.dataset for c in clips})
    if datasets != [dataset]:
        raise ValueError(f"{manifest} holds {datasets}; the run in {run_dir} is {dataset!r}")
    recorded = (run_manifest.get("data_manifests") or {}).get(dataset) or {}
    want_sha = recorded.get("sha256")
    if want_sha is None:
        raise ValueError(f"{run_dir / MANIFEST_FILENAME} records no sha256 for {dataset!r}; cannot check {manifest}")
    got_sha = sha256_file(manifest)
    if got_sha != want_sha:
        raise ValueError(
            f"{manifest} sha256 {got_sha} differs from the run's {want_sha} ({recorded.get('path')}); "
            "give the manifest the run used"
        )
    return clips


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


UNSET = "unset"  # a threshold not fixed yet; the run used 0
MODEL_A_FRAME_SECONDS = 0.02  # old model A runs: records without a `model` key, no `frame_seconds`


def run_frame_seconds(run_summary: Mapping[str, Any], run_manifest: Mapping[str, Any]) -> float:
    """Seconds per frame of a run: its recorded `frame_seconds`; else 0.08 for an edge run
    (`model` "edge" in either file); else 0.02 (an old model A run)."""
    for doc in (run_summary, run_manifest):
        if doc.get("frame_seconds"):
            return float(doc["frame_seconds"])
    if metrics.EDGE in (run_summary.get("model"), run_manifest.get("model")):
        from masked_asr_alignment.constants import EDGE_FRAME_SECONDS

        return float(EDGE_FRAME_SECONDS)
    return MODEL_A_FRAME_SECONDS


def _seconds(window: Sequence[int], frame_seconds: float) -> tuple[float, float]:
    """(span_start, span_duration) in seconds, 3 decimals, from W in frames [start, end) (decision 3a)."""
    from masked_asr_alignment.align.window import frames_to_seconds

    start_s, end_s = frames_to_seconds((int(window[0]), int(window[1])), frame_seconds=frame_seconds)
    return round(start_s, 3), round(end_s - start_s, 3)


def _scored_spans(records: Sequence[Mapping[str, Any]], eps: float, eps_dec: float,
                  frame_seconds: float) -> dict[tuple[str, str], dict]:
    """(clip_id, span_id) -> the span object of a scored span (winner or tie), by 0007's rules."""
    mains = {(r["dataset"], r["clip_id"], r["span_id"], r["reading"]): r for r in records if r["main"]}
    best = _best_variants(records, eps, eps_dec)
    out = {}
    for res in span_results_from_records(records):
        key = (res.dataset, res.clip_id, res.span_id)
        d, c = mains[(*key, metrics.DIGIT)], mains[(*key, metrics.CARDINAL)]
        decided = metrics.winner(res, eps, eps_dec)
        if res.scorer == metrics.DECODER:
            delta, threshold = metrics.decoder_delta(res), eps_dec
        else:
            delta, threshold = metrics.delta(res), eps
        span_text = d.get("span_text")
        if decided == metrics.TIE:
            status, reading, reading_text = TIE, None, span_text
        else:
            win = d if decided == metrics.DIGIT else c
            status, reading = WINNER, decided
            reading_text = win["text"][win["span_start"]:win["span_end"]]
        start_s, dur_s = _seconds(d["window"], frame_seconds)
        v = best.get(key)
        out[(res.clip_id, res.span_id)] = {
            "span_id": res.span_id,
            "format": res.format,
            "span_text": span_text,
            "span_start": start_s,
            "span_duration": dur_s,
            "status": status,
            "reading": reading,
            "reading_text": reading_text,
            "reason": None,
            "scorer": res.scorer,
            "delta": delta,
            "threshold": threshold,
            "latin_adjacent": res.latin_adjacent,
            "digit_leak": res.digit_leak,
            "bpe_cross": res.bpe_cross,
            "variant_best": v is not None,
            "best_variant": None if v is None else v["reading"],
            "best_variant_text": None if v is None else v["text"],
        }
    return out


def _unscored_span(sid: str, fmt: str, span_text: str, status: str, reading_text: str,
                   reason: str | None, latin_adjacent: bool | None) -> dict:
    obj = {"span_id": sid, "format": fmt, "span_text": span_text, "status": status, "reading_text": reading_text,
           "reason": reason, "latin_adjacent": latin_adjacent}
    obj.update({k: None for k in _NULL_UNSCORED})
    return {k: obj[k] for k in (
        "span_id", "format", "span_text", "span_start", "span_duration", "status", "reading", "reading_text",
        "reason", "scorer", "delta", "threshold", "latin_adjacent", "digit_leak", "bpe_cross",
        "variant_best", "best_variant", "best_variant_text",
    )}


def _single_digit_span(sid: str, text: str, span, others: Sequence) -> dict:
    """A single digit: make_candidates' reading with its unit (clarification 1, 3)."""
    from masked_asr_alignment.numbers import make_candidates

    readings = {c.reading: c.text[c.span_start:c.span_end] for c in make_candidates(text, span, others) if c.main}
    d, c = readings.get(metrics.DIGIT), readings.get(metrics.CARDINAL)
    if d is None or d != c:
        return _unscored_span(sid, span.format, span.text, EXCLUDED, span.text, SINGLE_DIGIT_MISMATCH, None)
    return _unscored_span(sid, span.format, span.text, SINGLE_DIGIT, d, None, span.latin_adjacent)


def _clip_row(clip, spoken: bool, scored: Mapping, items: Mapping, run_dir: Path) -> dict:
    from masked_asr_alignment.numbers import detect_spans, prenormalize, recover_spoken_spans

    source = prenormalize(clip.transcript)
    found = recover_spoken_spans(source) if spoken else detect_spans(source)
    span_objs = []
    for i, span in enumerate(found):
        sid = f"s{i}"
        key = (clip.clip_id, sid)
        recorded = [x.get("span_text") for x in items.get(key, []) if x.get("span_text") is not None]
        if key in scored:
            recorded.append(scored[key]["span_text"])
        elif key not in items:
            raise ValueError(
                f"{clip.clip_id}/{sid} {span.text!r} is found in the manifest text but is not in the run files "
                f"in {run_dir}; a changed span rule means a new run"
            )
        bad = [t for t in recorded if t != span.text]
        if bad:
            raise ValueError(
                f"{clip.clip_id}/{sid}: the manifest text gives {span.text!r} but the run files in {run_dir} "
                f"give {bad[0]!r}; a changed span rule means a new run"
            )
        if key in scored:
            span_objs.append(scored[key])
            continue
        first = items[key][0]
        if first.get("reason") == SINGLE_DIGIT:
            span_objs.append(_single_digit_span(sid, source, span, [o for o in found if o is not span]))
        else:
            span_objs.append(_unscored_span(sid, first.get("format") or span.format, span.text, EXCLUDED,
                                            span.text, first.get("reason"), None))
    n_found = len(found)
    extra = sorted(sid for (cid, sid) in (*scored, *items) if cid == clip.clip_id
                   and not (sid.startswith("s") and sid[1:].isdigit() and int(sid[1:]) < n_found))
    if extra:
        raise ValueError(
            f"{clip.clip_id}: the run files in {run_dir} hold span {extra[0]!r}, which the manifest text does not "
            "give; a changed span rule means a new run"
        )

    text = source
    for span, obj in sorted(zip(found, span_objs), key=lambda p: p[0].start, reverse=True):  # right to left
        text = text[:span.start] + obj["reading_text"] + text[span.end:]
    unclear = [o["span_id"] for o in span_objs if o["status"] in (TIE, EXCLUDED)]
    status = NO_NUMBERS if not span_objs else (UNCLEAR if unclear else CLEAR)
    return {
        "dataset": clip.dataset,
        "clip_id": clip.clip_id,
        "duration": round(float(clip.duration_s), 3),
        "text": text,
        "source_text": source,
        "status": status,
        "unclear_spans": unclear,
        "spans": span_objs,
    }


def _n_selected(run_summary: dict, run_manifest: dict) -> int | None:
    sel = ((run_summary.get("exclusions") or {}).get("clips") or {}).get("n_selected")
    if sel is None:
        sel = (run_manifest.get("selection") or {}).get("n_selected")
    return sel


def _export(run_dir: Path, manifest: Path, out: Path, *, overwrite: bool = False) -> _Export:
    run_dir = Path(run_dir)
    manifest = Path(manifest)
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
    dataset = run_summary.get("dataset", run_manifest.get("dataset"))
    if dataset is None:
        raise ValueError(f"{run_dir / SUMMARY_FILENAME} records no 'dataset'")
    clips = _checked_manifest(run_dir, manifest, dataset, run_manifest)

    records = read_score_records(run_dir / SCORES_FILENAME)
    scored = _scored_spans(records, eps, eps_dec, run_frame_seconds(run_summary, run_manifest))
    excl = _read_jsonl(run_dir / EXCLUSIONS_FILENAME)
    items: dict[tuple[str, str], list[dict]] = {}
    for x in excl:
        if x.get("span_id") is not None:
            items.setdefault((x.get("clip_id"), x["span_id"]), []).append(x)
    in_run = {r["clip_id"] for r in records} | {x.get("clip_id") for x in excl}
    known = {c.clip_id for c in clips}
    missing = sorted(cid for cid in in_run - known if cid is not None)
    if missing:
        raise ValueError(f"the run files in {run_dir} hold clips not in {manifest}, e.g. {missing[0]!r}")

    n_selected = _n_selected(run_summary, run_manifest)
    partial = n_selected != len(clips)
    chosen = [c for c in clips if c.clip_id in in_run] if partial else clips
    spoken = dataset == TVSPEECH
    rows = [_clip_row(c, spoken, scored, items, run_dir) for c in chosen]

    text = "".join(json.dumps(r, ensure_ascii=False, default=_json_default) + "\n" for r in rows)
    _write_atomic(out_r, text)
    return _Export(out_r, rows, len(clips), n_selected, partial, Counter(r["status"] for r in rows))


def export_winners(run_dir: Path, manifest: Path, out: Path, *, overwrite: bool = False) -> Path:
    """Write the per-clip winners file of the run in `run_dir` to `out`; return the path written (resolved).

    Raises ValueError, before anything else and with nothing written, if `out`
    resolved is `run_dir` resolved or inside it; then ValueError if the
    resolved `out` is an existing folder or `<resolved out>.tmp` exists, and
    FileExistsError if `out` exists and not `overwrite`; then ValueError if
    summary.json and run_manifest.json do not both record eps and eps_dec,
    non-null and equal, if `manifest` is not the run's (dataset, sha256), or if
    the spans found in the manifest text and the run files' spans differ.
    """
    return _export(run_dir, manifest, out, overwrite=overwrite).path


def _summary_lines(ex: _Export) -> list[str]:
    n = len(ex.rows)
    lines = [f"winners by clip: {n} clips ("
             + ", ".join(f"{s} {ex.counts.get(s, 0)}" for s in (CLEAR, UNCLEAR, NO_NUMBERS)) + ")"]
    if ex.partial:
        sel = "an unknown number" if ex.n_selected is None else str(ex.n_selected)
        lines.append(f"partial run: it selected {sel} of {ex.n_manifest} manifest clips; the file covers only "
                     f"the {n} clips in the run files, and clips without numbers outside them are not written")
    unclear = [r for r in ex.rows if r["status"] == UNCLEAR]
    if unclear:
        shown = unclear[:MAX_LISTED]
        lines.append(f"unclear clips, kept as written at the listed spans ({len(shown)} of {len(unclear)} shown):")
        for r in shown:
            by_id = {sp["span_id"]: sp for sp in r["spans"]}
            parts = [f"{sid} {'tie' if by_id[sid]['status'] == TIE else by_id[sid]['reason']}"
                     for sid in r["unclear_spans"]]
            lines.append(f"  {r['clip_id']}: " + ", ".join(parts))
    lines.append(f"written to {ex.path} (full list there)")
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Write the per-clip winners file of a finished run (0008).")
    p.add_argument("--run", type=Path, required=True, help="run folder holding scores.jsonl, exclusions.jsonl, "
                                                           "summary.json, run_manifest.json (read only)")
    p.add_argument("--manifest", type=Path, required=True, help="the clip manifest the run used (sha256 checked)")
    p.add_argument("--out", type=Path, required=True, help="output JSONL file, outside the run folder")
    p.add_argument("--overwrite", action="store_true", help="replace an existing output file")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ex = _export(a.run, a.manifest, a.out, overwrite=a.overwrite)
    print("\n".join(_summary_lines(ex)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
