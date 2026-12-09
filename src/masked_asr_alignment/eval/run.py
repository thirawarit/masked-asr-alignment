"""Run driver: numbers -> align -> scoring -> eval for one dataset manifest.

One run is one dataset (FLEURS and TVSpeech are never pooled, 0001 §8). For
each clip of a `<dataset>.jsonl` clip manifest (data.manifest format):

1. `numbers.prenormalize` the transcript; find the spans with
   `detect_spans` (Arabic digits) or, for TVSpeech, `recover_spoken_spans`
   (silver labels), and count `spoken_approximations` and `tv_arabic_digits`
   (0003 decisions 3-4). Clips without spans are not aligned.
2. Single-digit spans are never scored; they are counted (0002 cl. 4, 13).
3. Build every candidate with `make_candidates`; if any target fails the §3.6
   vocabulary check the clip is skipped and its spans are counted (`vocab_skip`).
4. Emissions once per clip (`align.emissions.clip_log_probs`), CTC span scores
   on the common window W (`scoring.span_score.score_span`), the digit-leak
   detector, and the teacher-forced decoder on every candidate, with the
   prior-subtracted score on 1 s of silence (0002 changes 1-2).
5. A main candidate over the decoder token limit excludes its span under
   `decoder_too_long`; the run continues (lead decision on qa N4).

Outputs in `out_dir` (never `data/runs/` unless asked):
- `scores.jsonl`: one record per candidate (`run_io.REQUIRED_RECORD_KEYS` plus
  the span fields `run_io.span_results_from_records` needs);
- `exclusions.jsonl`: one line per excluded or flagged item, with the reason;
- `summary.json`: `metrics.summarize` with each group's `n_single_digit` set to
  the true count from the exclusions table (qa B1), the counted exclusions per
  format, the run settings (eps, eps_dec, leak threshold, git commit), the
  TVSpeech prior check (0002 change 6) or the FLEURS report gate, and timings;
  plus `grouping_key` and `group_ci`, the second, group-level CI over source
  groups (0004 decision 3, §5.2; both None for a dataset without a key). The
  keys come from the clip manifest (`eval.groups`); a TVSpeech id off the
  pattern or a FLEURS clip without a sentence id stops the run (ValueError)
  before the model is loaded; and `variant_best`, the 0005 §3.2 flag
  (`eval.variants.summarize_variant_best` over the records as written; None
  when nothing was scored), which changes no figure in `summary` or `group_ci`;
- `run_manifest.json`: git commit, model revisions, weights sha256 (copied from
  the local download records), the spec constants, dropped clip ids, the data
  manifest sha256 (PLAN-16).

Prior check (0002 change 6): on TVSpeech the run computes `metrics.prior_check`
and logs a STOP banner when it flags (or cannot be computed). A FLEURS run
reads the TVSpeech `summary.json` given as `prior_check_summary`; unless that
check comes from a run that selected every TVSpeech manifest clip, did not
flag, and used the same eps, eps_dec, leak threshold and git commit, the FLEURS
summary is marked not reportable (`fleurs_report_gate.reportable` is False). An
undefined check (`flag` None) is a STOP. The gate shows the TVSpeech `n_error`.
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

__all__ = ["RunOutcome", "run_dataset", "main"]

log = logging.getLogger(__name__)

SUMMARY_FILENAME = "summary.json"
EXCLUSIONS_FILENAME = "exclusions.jsonl"
TVSPEECH = "tvspeech"
NO_FORMAT = "n/a"
SR = 16000  # load_audio returns 16 kHz mono (data.clips.TARGET_SAMPLE_RATE)
SILENCE_SECONDS = 1.0  # prior-subtracted score (0002 change 2)

# Counted items, in report order. "scored" says whether the span is still in the results.
EXCLUSION_REASONS = {
    "single_digit": "left out, never scored (0002 cl. 4, 13)",
    "latin_adjacent": "scored, left out of the main win rate, reported separately (0001 §3.7, 0002 cl. 2)",
    "approximation": "TVSpeech spoken approximation, not a span (0003 decision 4)",
    "vocab_skip": "span of a clip skipped by the §3.6 vocabulary check",
    "decoder_too_long": "a main candidate exceeds the decoder token limit; span excluded (lead decision, qa N4)",
    "candidate_error": "make_candidates raised; span excluded and logged",
    "clip_error": "span of a clip whose audio, emissions or scoring raised; logged",
    "bpe_cross": "scored; decoder decision uses the sentence CE (0002 change 4)",
    "tv_arabic_digits": "scored; span of a TVSpeech clip that keeps Arabic digits as transcribed (0003 decision 3)",
}


@dataclass
class RunOutcome:
    out_dir: Path
    dataset: str
    results: list[SpanResult]
    summary: dict | None
    exclusions: dict
    prior_check: dict | None
    report_gate: dict | None
    timing: dict
    files: dict[str, Path] = field(default_factory=dict)
    # summary.json's "summary": `summary` with the true n_single_digit per group (qa B1)
    reported_summary: dict | None = None
    # summary.json's "group_ci": metrics.group_cis over source groups (0004 decision 3); None without a key
    group_ci: dict | None = None
    # summary.json's "variant_best": variants.summarize_variant_best over the run's records (0005 §3.2);
    # None when nothing was scored
    variant_best: dict | None = None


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


def _download_record(repo_dir: Path, filename: str) -> dict:
    """The `hf download` record of one file: commit and etag (the LFS sha256 for weights)."""
    meta = repo_dir / ".cache" / "huggingface" / "download" / f"{filename}.metadata"
    lines = meta.read_text(encoding="utf-8").splitlines()
    return {"file": f"{repo_dir.name}/{filename}", "revision": lines[0].strip(), "sha256": lines[1].strip()}


def _weights_records() -> dict:
    from masked_asr_alignment.align.model import ENCODER_DIRNAME, HEAD_DIRNAME, models_dir

    root = models_dir()
    out = {
        C.ENCODER_ID: _download_record(root / ENCODER_DIRNAME, "model.safetensors"),
        C.HEAD_ID: _download_record(root / HEAD_DIRNAME, "head.safetensors"),
    }
    pins = {C.ENCODER_ID: C.ENCODER_REVISION, C.HEAD_ID: C.HEAD_REVISION}
    for repo, rec in out.items():
        if rec["revision"] != pins[repo]:
            raise RuntimeError(f"{rec['file']} download record names {rec['revision']}, pinned {pins[repo]}")
        rec["sha256_source"] = "copied from the local hf download record (etag line); not recomputed"
    return out


def _constants_snapshot() -> dict:
    return {
        "EPS": C.EPS,
        "EPS_DEC": C.EPS_DEC,
        "LEAK_THRESHOLD": C.LEAK_THRESHOLD,
        "PRIOR_GAP_POINTS": C.PRIOR_GAP_POINTS,
        "BOOTSTRAP_SEED": C.BOOTSTRAP_SEED,
        "N_BOOTSTRAP": C.N_BOOTSTRAP,
        "CI_LEVEL": C.CI_LEVEL,
        "MAX_CLIP_SECONDS": C.MAX_CLIP_SECONDS,
        "MIN_DECODER_SPANS_FOR_CI": metrics.MIN_DECODER_SPANS_FOR_CI,
        "MIN_GROUPS_FOR_CI": metrics.MIN_GROUPS_FOR_CI,
    }


def _dropped_ids(manifest: Path) -> tuple[list[str], str | None]:
    meta = manifest.with_name(manifest.name.removesuffix(".jsonl") + ".meta.json")
    if not meta.is_file():
        return [], None
    data = json.loads(meta.read_text(encoding="utf-8"))
    return [str(d["clip_id"]) for d in data.get("dropped", [])], str(meta)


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


class _DecoderTooLong(Exception):
    pass


def _decoder_scores(audio: np.ndarray, cand, silence: np.ndarray, max_tokens: int):
    from masked_asr_alignment.scoring.decoder_score import (
        PROMPT,
        decoder_span_score,
        decoder_token_logprobs,
        token_char_offsets,
    )

    n_tokens = len(PROMPT) + len(token_char_offsets(cand.text))
    if n_tokens > max_tokens:
        raise _DecoderTooLong(f"{cand.reading}: {n_tokens} decoder tokens > {max_tokens}")
    try:
        lps, offs = decoder_token_logprobs(audio, SR, cand.text)
        silent, silent_offs = decoder_token_logprobs(silence, SR, cand.text)
    except ValueError as e:
        if "exceed the limit" in str(e):  # scoring.decoder_score's own token-limit check
            raise _DecoderTooLong(f"{cand.reading}: {e}") from e
        raise
    if silent_offs != offs:
        raise RuntimeError("token offsets differ between the clip and the silent input")
    return decoder_span_score(cand, lps, offs, silent)


def _record(clip_id, dataset, span_id, span, cand, score, *, scorer, leak_p, leak, span_bpe, tv_digits) -> dict:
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
        "span_score": score.span_score,
        "per_char": score.per_char,
        "sentence_loss": score.sentence_loss,
        "scorer": scorer,
        "dec_span_ce": score.dec_span_ce,
        "dec_n_tokens": score.dec_n_tokens,
        "dec_mean_ce": score.dec_mean_ce,
        "dec_sentence_ce": score.dec_sentence_ce,
        "dec_prior_subtracted": score.dec_prior_subtracted,
        "bpe_cross": score.bpe_cross,
        "span_bpe_cross": span_bpe,
        "digit_leak": leak,
        "digit_leak_p": leak_p,
        "latin_adjacent": span.latin_adjacent,
        "multi_span": span.multi_span,
        "single_digit": span.single_digit,
        "label": span.label,
        "tv_arabic_digits": tv_digits,
    }


def _process_clip(clip, root: Path, symbols, counts: _Counts, ctx: dict) -> tuple[list[dict], list[SpanResult]]:
    from masked_asr_alignment.align.emissions import clip_log_probs
    from masked_asr_alignment.align.vocab import VocabError, encode_target
    from masked_asr_alignment.data.audio import load_audio
    from masked_asr_alignment.numbers import (
        detect_spans,
        make_candidates,
        prenormalize,
        recover_spoken_spans,
        spoken_approximations,
        tv_arabic_digits,
    )
    from masked_asr_alignment.scoring.decoder_score import attach_decoder
    from masked_asr_alignment.scoring.span_score import digit_leak, score_span

    text = prenormalize(clip.transcript)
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
            cands = make_candidates(text, span, others)
        except ValueError as e:
            counts.add("candidate_error", clip.clip_id, span.format, sid, span_text=span.text, error=str(e))
            continue
        todo.append((sid, span, cands))
    if not todo:
        counts.clips["no_scored_spans"] += 1
        return [], []

    bad = []
    for sid, span, cands in todo:
        for c in cands:
            try:
                encode_target(c.text, symbols)
            except VocabError as e:
                bad.append(f"{sid}/{c.reading}: {e}")
    if bad:
        counts.clips["vocab_skip"] += 1
        log.warning("%s: skipped by the §3.6 vocabulary check: %s", clip.clip_id, bad[0])
        for sid, span, _ in todo:
            counts.add("vocab_skip", clip.clip_id, span.format, sid, span_text=span.text, error=bad[0])
        return [], []

    try:
        audio = load_audio(clip, root)
        lp = clip_log_probs(audio, SR)
    except Exception as e:  # noqa: BLE001 - logged and counted, see max_clip_errors
        _clip_error(clip, todo, counts, ctx, "audio/emissions", e)
        return [], []

    records: list[dict] = []
    results: list[SpanResult] = []
    for sid, span, cands in todo:
        try:
            ctc = score_span(lp, cands, symbols)
            w = ctc[0].window
            leak_p, leak = digit_leak(lp, w, symbols, threshold=ctx["leak_threshold"])
            scored = []
            too_long = None
            for c, s in zip(cands, ctc):
                try:
                    scored.append(attach_decoder(s, _decoder_scores(audio, c, ctx["silence"], ctx["max_tokens"])))
                except _DecoderTooLong as e:
                    if c.main:
                        too_long = str(e)
                        break
                    counts.items.append(
                        {"reason": "variant_decoder_too_long", "clip_id": clip.clip_id, "span_id": sid,
                         "format": span.format, "reading": c.reading, "error": str(e)}
                    )
                    scored.append(s)  # variant keeps its CTC values; decoder fields stay empty
        except Exception as e:  # noqa: BLE001
            _clip_error(clip, [(sid, span, cands)], counts, ctx, "scoring", e)
            continue
        if too_long is not None:
            counts.add("decoder_too_long", clip.clip_id, span.format, sid, span_text=span.text, error=too_long)
            continue
        by_reading = {(s.reading, s.main): s for s in scored}
        d, c = by_reading[("digit", True)], by_reading[("cardinal", True)]
        span_bpe = bool(d.bpe_cross or c.bpe_cross)  # 0002 cl. 16
        scorer = metrics.DECODER if leak else metrics.CTC
        if span.latin_adjacent:
            counts.add("latin_adjacent", clip.clip_id, span.format, sid, span_text=span.text)
        if span_bpe:
            counts.add("bpe_cross", clip.clip_id, span.format, sid, span_text=span.text)
        if tv_digits:
            counts.add("tv_arabic_digits", clip.clip_id, span.format, sid, span_text=span.text)
        for cand, s in zip(cands, scored):
            records.append(
                _record(clip.clip_id, clip.dataset, sid, span, cand, s, scorer=scorer, leak_p=leak_p, leak=leak,
                        span_bpe=span_bpe, tv_digits=tv_digits)
            )
        results.append(
            SpanResult(
                dataset=clip.dataset, clip_id=clip.clip_id, span_id=sid, format=span.format,
                span_score_digit=d.span_score, span_score_cardinal=c.span_score,
                per_char_digit=d.per_char, per_char_cardinal=c.per_char,
                sentence_loss_digit=d.sentence_loss, sentence_loss_cardinal=c.sentence_loss,
                digit_leak=leak, latin_adjacent=span.latin_adjacent, multi_span=span.multi_span,
                single_digit=span.single_digit, label=span.label, scorer=scorer,
                dec_ce_digit=d.dec_span_ce, dec_ce_cardinal=c.dec_span_ce,
                dec_sentence_ce_digit=d.dec_sentence_ce, dec_sentence_ce_cardinal=c.dec_sentence_ce,
                dec_mean_ce_digit=d.dec_mean_ce, dec_mean_ce_cardinal=c.dec_mean_ce,
                bpe_cross=span_bpe,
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


# --------------------------------------------------------------------------- #
# Prior check and the FLEURS report gate (0002 change 6)
# --------------------------------------------------------------------------- #
def _prior_check(results: list[SpanResult], eps_dec: float) -> dict:
    if not results:
        out = {"flag": None, "reason": "no scored spans"}
    else:
        out = metrics.prior_check(results, eps_dec)
        out["by_format"] = {
            f: metrics.prior_check([r for r in results if r.format == f], eps_dec)
            for f in metrics.FORMAT_ORDER
            if any(r.format == f for r in results)
        }
    out["stop"] = out["flag"] is not False
    if out["stop"]:
        log.warning(
            "PRIOR CHECK %s (0002 change 6): the lead must stop and bring the prior-subtracted score "
            "to the user before any FLEURS result is reported. gap_points=%s",
            "FLAGGED" if out["flag"] else "UNDEFINED", out.get("gap_points"),
        )
    else:
        log.info("prior check passed: gap_points=%.2f <= %.1f", out["gap_points"], out["max_gap_points"])
    return out


def _report_gate(prior_summary: Path | None, settings: dict) -> dict:
    """Whether FLEURS results may be reported (0002 change 6; lead decisions on qa N2, N4).

    Reportable only if the TVSpeech `summary.json` exists, comes from a run that
    selected every manifest clip, did not flag the prior check, and was made with
    the same eps, eps_dec, leak threshold and git commit as this run (`settings`).
    Clip errors in the TVSpeech run do not block, but their count is shown.
    """
    gate: dict[str, Any] = {"tvspeech_summary": None if prior_summary is None else str(prior_summary)}
    if prior_summary is None:
        gate.update(prior_check_flag=None, reportable=False, reason="no TVSpeech prior check given")
    else:
        doc = json.loads(Path(prior_summary).read_text(encoding="utf-8"))
        pc = doc.get("prior_check") or {}
        clips = (doc.get("exclusions") or {}).get("clips") or {}
        n_manifest = clips.get("n_manifest")
        full = doc.get("dataset") == TVSPEECH and n_manifest is not None and clips.get("n_selected") == n_manifest
        passed = pc.get("flag") is False
        mismatches = {
            k: {"tvspeech": doc.get(k, "missing"), "this_run": v}
            for k, v in settings.items()
            if doc.get(k, "missing") != v
        }
        reasons = ["prior check passed" if passed else "prior check flagged or undefined"]
        if not full:
            reasons.append("not a full TVSpeech run")
        if mismatches:
            reasons.append("settings differ from the TVSpeech run: " + ", ".join(sorted(mismatches)))
        gate.update(
            prior_check_flag=pc.get("flag"),
            gap_points=pc.get("gap_points"),
            full_tvspeech_run=full,
            tvspeech_n_selected=clips.get("n_selected"),
            tvspeech_n_manifest=n_manifest,
            tvspeech_n_error=clips.get("n_error"),
            settings_match=not mismatches,
            settings_mismatches=mismatches,
            reportable=passed and full and not mismatches,
            reason="; ".join(reasons),
        )
    if not gate["reportable"]:
        log.warning("FLEURS results are NOT reportable (0002 change 6): %s", gate["reason"])
    return gate


def _reported_summary(summary: dict | None, single_digit: dict) -> dict | None:
    """The summary as written to summary.json: each group's `n_single_digit` is the
    true count from the exclusions table (0001 §8; lead decision on qa B1).

    Single-digit spans are never scored, so `metrics.summarize` never sees them.
    `n_spans` is left as summarize counts it (scored spans only). A format whose
    spans are all single-digit has no group; its count is in the exclusions table.
    """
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
    data_root: Path | None = None,
    clip_ids: Sequence[str] | None = None,
    limit: int | None = None,
    eps: float = C.EPS,
    eps_dec: float = C.EPS_DEC,
    leak_threshold: float = C.LEAK_THRESHOLD,
    n_resamples: int = C.N_BOOTSTRAP,
    seed: int = C.BOOTSTRAP_SEED,
    prior_check_summary: Path | None = None,
    max_clip_errors: int = 10,
    overwrite: bool = False,
    progress: Callable[[int, int, str, float], None] | None = None,
) -> RunOutcome:
    """Score one dataset manifest and write the run files to `out_dir`.

    `clip_ids` and `limit` select clips (manifest order). Raises
    FileExistsError if `out_dir` already holds a run, unless `overwrite`.
    """
    from masked_asr_alignment.align.model import head_symbols, load_model_a, torch_provenance
    from masked_asr_alignment.data.manifest import read_manifest
    from masked_asr_alignment.data.paths import data_root as find_data_root

    manifest = Path(manifest).resolve()
    out_dir = Path(out_dir)
    if (out_dir / "scores.jsonl").exists() and not overwrite:
        raise FileExistsError(f"{out_dir} already holds a run; pass overwrite=True")
    root = find_data_root(data_root)
    clips = read_manifest(manifest)
    datasets = sorted({c.dataset for c in clips})
    if len(datasets) != 1:
        raise ValueError(f"one run is one dataset; {manifest} holds {datasets}")
    dataset = datasets[0]
    n_manifest = len(clips)
    # 0004 §3, §5.2: source-group keys from the whole manifest, checked before any model work
    grouping_rule = grouping.grouping_key(dataset)
    group_map = grouping.group_keys(clips) if grouping_rule is not None else None
    if clip_ids is not None:
        wanted = set(clip_ids)
        clips = [c for c in clips if c.clip_id in wanted]
        missing = wanted - {c.clip_id for c in clips}
        if missing:
            raise ValueError(f"clip ids not in the manifest: {sorted(missing)[:5]}")
    if limit is not None:
        clips = clips[:limit]

    t0 = time.perf_counter()
    model = load_model_a()
    symbols = head_symbols()
    if list(symbols) != list(model.symbols):
        raise RuntimeError("head symbols differ from the loaded model's symbols")
    t_load = time.perf_counter() - t0
    ctx = {
        "leak_threshold": leak_threshold,
        "silence": np.zeros(int(SR * SILENCE_SECONDS), dtype=np.float32),
        "max_tokens": int(model.whisper.config.max_target_positions),
        "n_errors": 0,
        "max_clip_errors": max_clip_errors,
    }

    counts = _Counts()
    records: list[dict] = []
    results: list[SpanResult] = []
    clip_seconds: dict[str, float] = {}
    for i, clip in enumerate(clips):
        t = time.perf_counter()
        recs, res = _process_clip(clip, root, symbols, counts, ctx)
        dt = time.perf_counter() - t
        if res or recs:
            clip_seconds[clip.clip_id] = dt
        records.extend(recs)
        results.extend(res)
        if progress is not None:
            progress(i + 1, len(clips), clip.clip_id, dt)
    t_total = time.perf_counter() - t0

    summary = metrics.summarize(results, eps, eps_dec, n_resamples=n_resamples, seed=seed) if results else None
    group_ci = (
        metrics.group_cis(results, group_map, eps, eps_dec, n_resamples=n_resamples, seed=seed)
        if results and group_map is not None
        else None
    )
    prior = _prior_check(results, eps_dec) if dataset == TVSPEECH else None
    commit, dirty = _git_state()
    settings = {"eps": eps, "eps_dec": eps_dec, "leak_threshold": leak_threshold, "git_commit": commit}
    gate = _report_gate(prior_check_summary, settings) if dataset.startswith("fleurs") else None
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
        "n_variant_decoder_too_long": sum(1 for x in counts.items if x["reason"] == "variant_decoder_too_long"),
    }

    files = {"scores": write_score_records(out_dir, records)}
    # 0005 §3.2: the flag, from the records as written; it changes no main figure or CI
    variant_best = (
        variants.summarize_variant_best(read_score_records(files["scores"]), eps, eps_dec) if results else None
    )
    exc_path = out_dir / EXCLUSIONS_FILENAME
    exc_path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in counts.items), encoding="utf-8")
    files["exclusions"] = exc_path
    reported = _reported_summary(summary, exclusions["counts"]["single_digit"])
    summary_doc = {
        "dataset": dataset,
        "n_results": len(results),
        "leak_threshold": leak_threshold,
        "git_commit": commit,
        "git_dirty": dirty,
        "eps": eps,
        "eps_dec": eps_dec,
        "n_resamples": n_resamples,
        "seed": seed,
        "summary": reported,
        "grouping_key": grouping_rule,
        "group_ci": group_ci,
        "variant_best": variant_best,
        "exclusions": exclusions,
        "prior_check": prior,
        "fleurs_report_gate": gate,
        "timing": timing,
    }
    sum_path = out_dir / SUMMARY_FILENAME
    sum_path.write_text(json.dumps(summary_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    files["summary"] = sum_path

    dropped, meta_path = _dropped_ids(manifest)
    files["manifest"] = write_run_manifest(
        out_dir,
        git_commit=commit,
        model_revisions={C.ENCODER_ID: C.ENCODER_REVISION, C.HEAD_ID: C.HEAD_REVISION},
        eps=eps,
        eps_dec=eps_dec,
        leak_threshold=leak_threshold,
        dropped_clip_ids=dropped,
        data_manifests={dataset: manifest},
        extra={
            "git_dirty": dirty,
            "dataset": dataset,
            "data_meta": meta_path,
            "weights": _weights_records(),
            "constants": _constants_snapshot(),
            "n_resamples": n_resamples,
            "bootstrap_seed": seed,
            "device": model.device,
            "dtype": "float32",
            **torch_provenance(model.device),  # 0009 dec. 5: torch_version, cuda_version, gpu_name, tf32
            "selection": {"clip_ids": None if clip_ids is None else list(clip_ids), "limit": limit,
                          "n_selected": len(clips), "n_manifest": n_manifest},
            "exclusion_counts": exclusions["counts"],
            "prior_check_flag": None if prior is None else prior["flag"],
            "fleurs_report_gate": gate,
            "created_unix": time.time(),
        },
    )
    return RunOutcome(
        out_dir, dataset, results, summary, exclusions, prior, gate, timing, files, reported, group_ci, variant_best
    )


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score one dataset manifest (numbers -> align -> scoring -> eval).")
    p.add_argument("--manifest", type=Path, required=True, help="<dataset>.jsonl clip manifest")
    p.add_argument("--out", type=Path, required=True, help="output directory for the run files")
    p.add_argument("--data-root", type=Path, default=None)
    p.add_argument("--clip-id", action="append", default=None, help="score only these clips (repeatable)")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--prior-check-summary", type=Path, default=None,
                   help="summary.json of the TVSpeech run (required before FLEURS results are reportable)")
    p.add_argument("--overwrite", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    def progress(i: int, n: int, clip_id: str, dt: float) -> None:
        if i == n or i % 25 == 0:
            log.info("%d/%d clips (%s, %.2f s)", i, n, clip_id, dt)

    out = run_dataset(a.manifest, a.out, data_root=a.data_root, clip_ids=a.clip_id, limit=a.limit,
                      prior_check_summary=a.prior_check_summary, overwrite=a.overwrite, progress=progress)
    overall = (out.summary or {}).get("overall", {})
    log.info("%s: %d spans scored; win_rate_cardinal=%s; files in %s",
             out.dataset, len(out.results), overall.get("win_rate_cardinal"), out.out_dir)
    if out.prior_check is not None and out.prior_check["stop"]:
        log.warning("STOP: prior check flag=%s (0002 change 6)", out.prior_check["flag"])
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
