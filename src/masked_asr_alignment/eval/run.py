"""Run driver: numbers -> align -> scoring -> eval for one dataset manifest, on edge.

The model is `typhoon-ai/typhoon-asr-edge` (`align.edge`), its CTC head only.
One run is one dataset (FLEURS and TVSpeech are never pooled, 0001 §8). For each
clip of a `<dataset>.jsonl` clip manifest (data.manifest format):

1. `numbers.prenormalize(..., zwsp_as_space=False)` the transcript; find the
   spans with `detect_spans` (Arabic digits) or, for TVSpeech,
   `recover_spoken_spans` (silver labels). Clips without spans are not aligned.
2. Single-digit spans are never scored; they are counted.
3. Build every candidate with `make_candidates(..., spaced=True)` and encode it
   into edge's pieces (`align.pieces.encode_target`); a `<unk>` piece skips the
   clip (`vocab_skip`).
4. Emissions once per clip (`align.emissions.edge_log_probs`), the span score on
   the common piece window W (`scoring.span_score.score_span_edge`) and the
   digit-leak detector (`digit_leak_pieces`).
5. A main candidate that needs more frames than the clip has excludes its span
   (`too_few_frames`); a variant that does not fit is skipped and counted.

Thresholds: `eps` and `leak_threshold` default to `constants.EDGE_EPS` and
`EDGE_LEAK_THRESHOLD`. While a constant is None (not fixed yet), the run uses a
tie threshold of 0 (raw differences) and does not flag digit leaks, and writes
"unset" for that setting in summary.json and run_manifest.json.

FLEURS (0010 decision 13 (a)): `summary` and `group_ci` are over the test split;
`validation_summary` is over the dev split, with `validation_caveat`.

Outputs in `out_dir`: `scores.jsonl` (one record per candidate), `exclusions.jsonl`
(one line per excluded or flagged item), `summary.json` (metrics, counts, settings,
timings) and `run_manifest.json` (provenance: git commit, model files and their
sha256, device, constants, the data manifest's sha256).
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from masked_asr_alignment import constants as C
from masked_asr_alignment.eval import groups as grouping
from masked_asr_alignment.eval import metrics, variants
from masked_asr_alignment.eval.metrics import SpanResult
from masked_asr_alignment.eval.run_io import read_score_records, write_run_manifest, write_score_records

__all__ = ["RunOutcome", "run_dataset", "main", "main_split"]

log = logging.getLogger(__name__)

SUMMARY_FILENAME = "summary.json"
EXCLUSIONS_FILENAME = "exclusions.jsonl"
TVSPEECH = "tvspeech"
NO_FORMAT = "n/a"
SR = 16000  # load_audio returns 16 kHz mono (data.clips.TARGET_SAMPLE_RATE)
EDGE = metrics.EDGE
UNSET = "unset"
MAIN_SPLIT = "test"
VALIDATION_CAVEAT = "edge's training data includes FLEURS Thai train; validation speakers may overlap with it."

# Counted items, in report order.
EXCLUSION_REASONS = {
    "single_digit": "left out, never scored (0002 cl. 4, 13)",
    "latin_adjacent": "scored, left out of the main win rate, reported separately (0001 §3.7, 0002 cl. 2)",
    "approximation": "TVSpeech spoken approximation, not a span (0003 decision 4)",
    "vocab_skip": "span of a clip skipped because a candidate encodes with an <unk> piece (0010 decision 8)",
    "too_few_frames": "a main candidate needs more frames than the clip has; span excluded (0010 decision 7)",
    "variant_too_few_frames": "a variant needs more frames than the clip has; no record for it (0010 cl. 9)",
    "candidate_error": "make_candidates raised; span excluded and logged",
    "clip_error": "span of a clip whose audio, emissions or scoring raised; logged",
    "digit_leak": "scored; left out of the main win rate (0010 decision 10)",
    "piece_cross": "scored; W widened to whole pieces (0010 decision 9 (a))",
    "tv_arabic_digits": "scored; span of a TVSpeech clip that keeps Arabic digits as transcribed (0003 decision 3)",
}


@dataclass
class RunOutcome:
    out_dir: Path
    dataset: str
    results: list[SpanResult]
    summary: dict | None
    exclusions: dict
    timing: dict
    files: dict[str, Path] = field(default_factory=dict)
    # summary.json's "summary": `summary` with the true n_single_digit per group (qa B1)
    reported_summary: dict | None = None
    group_ci: dict | None = None
    variant_best: dict | None = None
    validation_summary: dict | None = None


# --------------------------------------------------------------------------- #
# Provenance
# --------------------------------------------------------------------------- #
def _git(args: Sequence[str]) -> str | None:
    try:
        out = subprocess.run(
            ["git", *args], cwd=Path(__file__).resolve().parent, capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def _git_state() -> tuple[str, bool | None]:
    commit = _git(["rev-parse", "HEAD"]) or "unknown"
    status = _git(["status", "--porcelain"])  # untracked source files count as dirty too
    return commit, (None if status is None else bool(status))


def _constants_snapshot() -> dict:
    return {
        "EDGE_EPS": C.EDGE_EPS,
        "EDGE_LEAK_THRESHOLD": C.EDGE_LEAK_THRESHOLD,
        "EDGE_BLANK_ID": C.EDGE_BLANK_ID,
        "EDGE_FRAME_SECONDS": C.EDGE_FRAME_SECONDS,
        "MAX_CLIP_SECONDS": C.MAX_CLIP_SECONDS,
        "BOOTSTRAP_SEED": C.BOOTSTRAP_SEED,
        "N_BOOTSTRAP": C.N_BOOTSTRAP,
        "CI_LEVEL": C.CI_LEVEL,
        "MIN_GROUPS_FOR_CI": metrics.MIN_GROUPS_FOR_CI,
    }


def _dropped_ids(manifest: Path) -> tuple[list[str], str | None]:
    meta = manifest.with_name(manifest.name.removesuffix(".jsonl") + ".meta.json")
    if not meta.is_file():
        return [], None
    data = json.loads(meta.read_text(encoding="utf-8"))
    return [str(d["clip_id"]) for d in data.get("dropped", [])], str(meta)


def main_split(results: list[SpanResult], clips, dataset: str, model: str | None) -> tuple[list, list | None]:
    """(main results, validation results or None). Edge FLEURS: main = test split (0010 decision 13 (a))."""
    if model != EDGE or not dataset.startswith("fleurs"):
        return results, None
    split = {c.clip_id: c.split for c in clips}
    main = [r for r in results if split.get(r.clip_id) == MAIN_SPLIT]
    return main, [r for r in results if split.get(r.clip_id) != MAIN_SPLIT]


# --------------------------------------------------------------------------- #
# One clip
# --------------------------------------------------------------------------- #
@dataclass
class _Counts:
    by_reason: dict[str, Counter] = field(default_factory=lambda: defaultdict(Counter))
    items: list[dict] = field(default_factory=list)
    clips: Counter = field(default_factory=Counter)

    def add(self, reason: str, clip_id: str, fmt: str, span_id: str | None = None, **detail: Any) -> None:
        self.by_reason[reason][fmt] += 1
        self.items.append({"reason": reason, "clip_id": clip_id, "span_id": span_id, "format": fmt, **detail})

    def table(self) -> dict:
        out = {}
        for reason in EXCLUSION_REASONS:
            c = self.by_reason.get(reason, Counter())
            row = {f: c[f] for f in (*metrics.FORMAT_ORDER, NO_FORMAT) if c[f]}
            row["overall"] = sum(c.values())
            out[reason] = row
        return out


def _record(clip_id, dataset, span_id, span, cand, score, *, leak_p, leak, span_pc, tv_digits) -> dict:
    return {
        "dataset": dataset,
        "clip_id": clip_id,
        "span_id": span_id,
        "format": span.format,
        "reading": cand.reading,
        "main": cand.main,
        "span_text": span.text,
        "value": span.value,
        "text": cand.text,
        "span_start": cand.span_start,
        "span_end": cand.span_end,
        "window": list(score.window),
        "sum_logprob": score.sum_logprob,
        "n_frames": score.n_frames,
        "n_blank": score.n_blank,
        "n_chars": score.n_chars,
        "n_pieces": score.n_pieces,
        "span_score": score.span_score,
        "per_char": score.per_char,
        "per_piece": score.per_piece,
        "sentence_loss": score.sentence_loss,
        "model": EDGE,
        "scorer": metrics.CTC,
        # no decoder on edge (0010 decision 5); the keys stay so old readers work
        "dec_span_ce": None,
        "dec_n_tokens": None,
        "dec_mean_ce": None,
        "dec_sentence_ce": None,
        "dec_prior_subtracted": None,
        "bpe_cross": False,
        "span_bpe_cross": False,
        "piece_cross": score.piece_cross,
        "span_piece_cross": span_pc,
        "digit_leak": leak,
        "digit_leak_p": leak_p,
        "latin_adjacent": span.latin_adjacent,
        "multi_span": span.multi_span,
        "single_digit": span.single_digit,
        "label": span.label,
        "tv_arabic_digits": tv_digits,
    }


def _process_clip(clip, root: Path, counts: _Counts, ctx: dict) -> tuple[list[dict], list[SpanResult]]:
    from masked_asr_alignment.align import emissions, pieces
    from masked_asr_alignment.align.ctc import TooFewFrames
    from masked_asr_alignment.data import audio as audio_io
    from masked_asr_alignment.numbers import (
        detect_spans,
        make_candidates,
        prenormalize,
        recover_spoken_spans,
        spoken_approximations,
        tv_arabic_digits,
    )
    from masked_asr_alignment.scoring.span_score import digit_leak_pieces, score_span_edge

    text = prenormalize(clip.transcript, zwsp_as_space=False)
    spoken = clip.dataset == TVSPEECH
    tv_digits = False
    if spoken:
        spans = recover_spoken_spans(text)
        for a, b in spoken_approximations(text):
            counts.add("approximation", clip.clip_id, NO_FORMAT, text=text[a:b])
        tv_digits = tv_arabic_digits(text)
        if tv_digits:
            counts.clips["tv_arabic_digits"] += 1
    else:
        spans = detect_spans(text)
    if not spans:
        counts.clips["no_spans"] += 1
        return [], []

    span_ids = [f"s{i}" for i in range(len(spans))]
    todo = []
    for sid, span in zip(span_ids, spans):
        if span.single_digit:
            counts.add("single_digit", clip.clip_id, span.format, sid, span_text=span.text)
            continue
        others = [o for o in spans if o is not span]
        try:
            cands = make_candidates(text, span, others, spaced=True)
        except ValueError as e:
            counts.add("candidate_error", clip.clip_id, span.format, sid, span_text=span.text, error=str(e))
            continue
        todo.append((sid, span, cands))
    if not todo:
        counts.clips["no_scored_spans"] += 1
        return [], []

    encoded = []
    bad = []
    for sid, span, cands in todo:
        encs = []
        for c in cands:
            try:
                encs.append(pieces.encode_target(c.text))
            except pieces.VocabError as e:
                bad.append(f"{sid}/{c.reading}: {e}")
        encoded.append(encs)
    if bad:
        counts.clips["vocab_skip"] += 1
        log.warning("%s: skipped, a candidate encodes with <unk>: %s", clip.clip_id, bad[0])
        for sid, span, _ in todo:
            counts.add("vocab_skip", clip.clip_id, span.format, sid, span_text=span.text, error=bad[0])
        return [], []

    try:
        audio = audio_io.load_audio(clip, root)
        lp = emissions.edge_log_probs(audio, SR)
    except Exception as e:  # noqa: BLE001 - logged and counted, see max_clip_errors
        _clip_error(clip, todo, counts, ctx, "audio/emissions", e)
        return [], []

    records: list[dict] = []
    results: list[SpanResult] = []
    for (sid, span, cands), encs in zip(todo, encoded):
        try:
            scored = score_span_edge(lp, cands, encs)
        except TooFewFrames as e:
            counts.add("too_few_frames", clip.clip_id, span.format, sid, span_text=span.text, error=str(e))
            continue
        except Exception as e:  # noqa: BLE001
            _clip_error(clip, [(sid, span, cands)], counts, ctx, "scoring", e)
            continue
        by_key = {(s.reading, s.main): s for s in scored}
        kept_cands = []
        for c in cands:
            if (c.reading, c.main) in by_key:
                kept_cands.append(c)
            else:
                counts.add("variant_too_few_frames", clip.clip_id, span.format, sid, span_text=span.text,
                           reading=c.reading)
        d, c = by_key[("digit", True)], by_key[("cardinal", True)]
        w = d.window
        if ctx["leak_threshold"] is None:  # not fixed yet: the posterior is recorded, nothing is flagged
            leak_p, _ = digit_leak_pieces(lp, w, threshold=1.0)
            leak = False
        else:
            leak_p, leak = digit_leak_pieces(lp, w, threshold=ctx["leak_threshold"])
        span_pc = bool(d.piece_cross or c.piece_cross)
        if span.latin_adjacent:
            counts.add("latin_adjacent", clip.clip_id, span.format, sid, span_text=span.text)
        if leak:
            counts.add("digit_leak", clip.clip_id, span.format, sid, span_text=span.text, digit_leak_p=leak_p)
        if span_pc:
            counts.add("piece_cross", clip.clip_id, span.format, sid, span_text=span.text)
        if tv_digits:
            counts.add("tv_arabic_digits", clip.clip_id, span.format, sid, span_text=span.text)
        for cand in kept_cands:
            s = by_key[(cand.reading, cand.main)]
            records.append(_record(clip.clip_id, clip.dataset, sid, span, cand, s, leak_p=leak_p, leak=leak,
                                   span_pc=span_pc, tv_digits=tv_digits))
        results.append(
            SpanResult(
                dataset=clip.dataset, clip_id=clip.clip_id, span_id=sid, format=span.format,
                span_score_digit=d.span_score, span_score_cardinal=c.span_score,
                per_char_digit=d.per_char, per_char_cardinal=c.per_char,
                sentence_loss_digit=d.sentence_loss, sentence_loss_cardinal=c.sentence_loss,
                digit_leak=leak, latin_adjacent=span.latin_adjacent, multi_span=span.multi_span,
                single_digit=span.single_digit, label=span.label, scorer=metrics.CTC, model=EDGE,
                per_piece_digit=d.per_piece, per_piece_cardinal=c.per_piece, piece_cross=span_pc,
            )
        )
    if results:
        counts.clips["scored"] += 1
    return records, results


def _clip_error(clip, todo, counts: _Counts, ctx: dict, stage: str, e: Exception) -> None:
    counts.clips["error"] += 1
    ctx["n_errors"] += 1
    msg = f"{type(e).__name__}: {e}"
    log.error("%s: %s failed: %s", clip.clip_id, stage, msg)
    for sid, span, _ in todo:
        counts.add("clip_error", clip.clip_id, span.format, sid, span_text=span.text, stage=stage, error=msg)
    if ctx["n_errors"] > ctx["max_clip_errors"]:
        raise RuntimeError(f"more than {ctx['max_clip_errors']} clip errors; last: {clip.clip_id}: {msg}") from e


def _reported_summary(summary: dict | None, single_digit: dict) -> dict | None:
    """The summary as written: each group's `n_single_digit` is the true count from the exclusions table."""
    if summary is None:
        return None
    out = {}
    for group, row in summary.items():
        row = dict(row)
        row["n_single_digit"] = int(single_digit.get(group, 0))
        row["n_single_digit_source"] = "exclusions.counts.single_digit (never scored, not in n_spans)"
        out[group] = row
    return out


# --------------------------------------------------------------------------- #
# Driver
# --------------------------------------------------------------------------- #
def run_dataset(
    manifest: Path,
    out_dir: Path,
    *,
    model: str = EDGE,
    data_root: Path | None = None,
    clip_ids: Sequence[str] | None = None,
    limit: int | None = None,
    eps: float | None = None,
    leak_threshold: float | None = None,
    n_resamples: int = C.N_BOOTSTRAP,
    seed: int = C.BOOTSTRAP_SEED,
    max_clip_errors: int = 10,
    overwrite: bool = False,
    progress: Callable[[int, int, str, float], None] | None = None,
) -> RunOutcome:
    """Score one dataset manifest with edge and write the run files to `out_dir`.

    `clip_ids` and `limit` select clips (manifest order). `eps` and
    `leak_threshold` default to the edge constants; None there means "unset"
    (tie threshold 0, no leak flag). Raises FileExistsError if `out_dir`
    already holds a run, unless `overwrite`.
    """
    from masked_asr_alignment.align import edge
    from masked_asr_alignment.align.model import torch_provenance
    from masked_asr_alignment.data.manifest import read_manifest
    from masked_asr_alignment.data.paths import data_root as find_data_root

    if model != EDGE:
        raise ValueError(f"model {model!r}: only {EDGE!r} is supported")
    eps = C.EDGE_EPS if eps is None else eps
    leak_threshold = C.EDGE_LEAK_THRESHOLD if leak_threshold is None else leak_threshold
    eps_setting: float | str = UNSET if eps is None else float(eps)
    leak_setting: float | str = UNSET if leak_threshold is None else float(leak_threshold)
    eps_used = 0.0 if eps is None else float(eps)

    manifest = Path(manifest).resolve()
    out_dir = Path(out_dir)
    if (out_dir / "scores.jsonl").exists() and not overwrite:
        raise FileExistsError(f"{out_dir} already holds a run; pass overwrite=True (--overwrite)")
    root = find_data_root(data_root)
    all_clips = read_manifest(manifest)
    datasets = sorted({c.dataset for c in all_clips})
    if len(datasets) != 1:
        raise ValueError(f"one run is one dataset; {manifest} holds {datasets}")
    dataset = datasets[0]
    n_manifest = len(all_clips)
    # 0004 §3, §5.2: source-group keys from the whole manifest, checked before any model work
    grouping_rule = grouping.grouping_key(dataset)
    group_map = grouping.group_keys(all_clips) if grouping_rule is not None else None
    clips = all_clips
    if clip_ids is not None:
        wanted = set(clip_ids)
        clips = [c for c in clips if c.clip_id in wanted]
        missing = wanted - {c.clip_id for c in clips}
        if missing:
            raise ValueError(f"clip ids not in the manifest: {sorted(missing)[:5]}")
    if limit is not None:
        clips = clips[:limit]

    t0 = time.perf_counter()
    m = edge.load_edge()
    record = dict(m.record)
    t_load = time.perf_counter() - t0
    ctx = {"leak_threshold": leak_threshold, "n_errors": 0, "max_clip_errors": max_clip_errors}

    counts = _Counts()
    records: list[dict] = []
    results: list[SpanResult] = []
    clip_seconds: dict[str, float] = {}
    for i, clip in enumerate(clips):
        t = time.perf_counter()
        recs, res = _process_clip(clip, root, counts, ctx)
        dt = time.perf_counter() - t
        if res or recs:
            clip_seconds[clip.clip_id] = dt
        records.extend(recs)
        results.extend(res)
        if progress is not None:
            progress(i + 1, len(clips), clip.clip_id, dt)
    t_total = time.perf_counter() - t0

    main_res, val_res = main_split(results, all_clips, dataset, EDGE)
    summary = metrics.summarize(main_res, eps_used, None, n_resamples=n_resamples, seed=seed) if main_res else None
    val_summary = (
        metrics.summarize(val_res, eps_used, None, n_resamples=n_resamples, seed=seed) if val_res else None
    )
    group_ci = (
        metrics.group_cis(main_res, group_map, eps_used, None, n_resamples=n_resamples, seed=seed)
        if main_res and group_map is not None
        else None
    )
    commit, dirty = _git_state()
    scored_times = list(clip_seconds.values())
    timing = {
        "model_load_s": t_load,
        "total_s": t_total,
        "n_aligned_clips": len(scored_times),
        "mean_s_per_aligned_clip": float(np.mean(scored_times)) if scored_times else None,
        "median_s_per_aligned_clip": float(np.median(scored_times)) if scored_times else None,
        "max_s_per_aligned_clip": float(np.max(scored_times)) if scored_times else None,
    }
    exclusions = {
        "counts": counts.table(),
        "reasons": EXCLUSION_REASONS,
        "clips": {
            "n_manifest": n_manifest,
            "n_selected": len(clips),
            "n_no_spans": counts.clips["no_spans"],
            "n_no_scored_spans": counts.clips["no_scored_spans"],
            "n_vocab_skip": counts.clips["vocab_skip"],
            "n_error": counts.clips["error"],
            "n_tv_arabic_digits": counts.clips["tv_arabic_digits"] if dataset == TVSPEECH else None,
            "n_scored": counts.clips["scored"],
        },
    }

    files = {"scores": write_score_records(out_dir, records)}
    variant_best = (
        variants.summarize_variant_best(read_score_records(files["scores"]), eps_used, None) if results else None
    )
    exc_path = out_dir / EXCLUSIONS_FILENAME
    exc_path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in counts.items), encoding="utf-8")
    files["exclusions"] = exc_path
    reported = _reported_summary(summary, exclusions["counts"]["single_digit"])
    labels = {
        "model": EDGE,
        "model_id": C.EDGE_ID,
        "model_revision": record.get("revision"),
        "frame_seconds": C.EDGE_FRAME_SECONDS,
        "frames_per_second": C.EDGE_FRAMES_PER_SECOND,
    }
    fleurs = dataset.startswith("fleurs")
    summary_doc = {
        "dataset": dataset,
        **labels,
        "n_results": len(results),
        "eps": eps_setting,
        "eps_dec": None,
        "leak_threshold": leak_setting,
        "git_commit": commit,
        "git_dirty": dirty,
        "n_resamples": n_resamples,
        "seed": seed,
        "main_split": MAIN_SPLIT if fleurs else None,
        "summary": reported,
        "validation_summary": val_summary,
        "validation_caveat": VALIDATION_CAVEAT if fleurs else None,
        "grouping_key": grouping_rule,
        "group_ci": group_ci,
        "variant_best": variant_best,
        "exclusions": exclusions,
        "prior_check": None,
        "timing": timing,
    }
    sum_path = out_dir / SUMMARY_FILENAME
    sum_path.write_text(json.dumps(summary_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    files["summary"] = sum_path

    dropped, meta_path = _dropped_ids(manifest)
    files["manifest"] = write_run_manifest(
        out_dir,
        git_commit=commit,
        model_revisions={C.EDGE_ID: record.get("revision")},
        eps=eps_setting,
        eps_dec=None,
        leak_threshold=leak_setting,
        dropped_clip_ids=dropped,
        data_manifests={dataset: manifest},
        extra={
            **labels,
            "git_dirty": dirty,
            "dataset": dataset,
            "data_meta": meta_path,
            "weights": {C.EDGE_ID: record},
            "constants": _constants_snapshot(),
            "n_resamples": n_resamples,
            "bootstrap_seed": seed,
            "device": m.device,
            "dtype": "float32",
            **torch_provenance(m.device),  # 0009 dec. 5: torch_version, cuda_version, gpu_name, tf32
            "selection": {"clip_ids": None if clip_ids is None else list(clip_ids), "limit": limit,
                          "n_selected": len(clips), "n_manifest": n_manifest},
            "exclusion_counts": exclusions["counts"],
            "created_unix": time.time(),
        },
    )
    return RunOutcome(out_dir, dataset, results, summary, exclusions, timing, files, reported, group_ci,
                      variant_best, val_summary)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score one dataset manifest with typhoon-asr-edge.")
    p.add_argument("--manifest", type=Path, required=True, help="<dataset>.jsonl clip manifest")
    p.add_argument("--out", type=Path, required=True, help="output directory for the run files")
    p.add_argument("--data-root", type=Path, default=None)
    p.add_argument("--clip-id", action="append", default=None, help="score only these clips (repeatable)")
    p.add_argument("--limit", type=int, default=None, help="score only the first N clips")
    p.add_argument("--eps", type=float, default=None, help="tie threshold (default constants.EDGE_EPS)")
    p.add_argument("--leak-threshold", type=float, default=None,
                   help="digit-leak threshold (default constants.EDGE_LEAK_THRESHOLD)")
    p.add_argument("--overwrite", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    def progress(i: int, n: int, clip_id: str, dt: float) -> None:
        if i == n or i % 25 == 0:
            log.info("%d/%d clips (%s, %.2f s)", i, n, clip_id, dt)

    out = run_dataset(a.manifest, a.out, data_root=a.data_root, clip_ids=a.clip_id, limit=a.limit,
                      eps=a.eps, leak_threshold=a.leak_threshold, overwrite=a.overwrite, progress=progress)
    overall = (out.summary or {}).get("overall", {})
    log.info("%s: %d spans scored; win_rate_cardinal=%s; files in %s",
             out.dataset, len(out.results), overall.get("win_rate_cardinal"), out.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
