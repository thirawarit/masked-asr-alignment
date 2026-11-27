"""Recompute the frame-level CTC paths of the animation clips, read-only.

`scores.jsonl` stores the scores, not the per-frame paths. For each clip in
`clips.ALL_CLIPS` (or the ones named with --clip), this script rebuilds the
candidates and the forced alignment with the project's own code, with the run's
settings:

- candidates: `numbers.prenormalize`, `recover_spoken_spans` (TVSpeech) or
  `detect_spans` (FLEURS), `make_candidates` with the other spans as context,
  exactly as `eval.run._process_clip` does;
- emissions: `align.emissions.clip_log_probs` (fp32, MPS when available);
- paths: `align.ctc.force_align` and `char_frame_ranges`;
- windows: `align.window.candidate_window` and `common_window`;
- scores: `scoring.span_score.score_span` and `digit_leak`.

It then checks the recomputed candidate texts, windows, span scores, sentence
losses and leak posterior against the recorded run's `scores.jsonl` and stops
if any differs. Nothing is written under `data/`; the output goes to
`clips.anim_data_dir()` (default `<repo>/media/animation_data/`, git-ignored).

Run (from the repo root of this worktree):

    MASKED_ASR_DATA_DIR=<main>/data MASKED_ASR_MODELS_DIR=<main>/models \
        uv run --frozen python animations/extract_alignment.py
"""

from __future__ import annotations

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

from clips import ALL_CLIPS, BY_KEY, REPO, ClipRef, anim_data_dir, anim_data_path, data_dir, run_dir  # noqa: E402

CONTEXT_CHARS = 3  # characters of left and right context shown in the trellis
MARGIN_FRAMES = 3  # extra frames on each side of the trellis
TOL = 1e-9  # recomputed vs recorded; the recorded runs are deterministic


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_head() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def recorded_span(run: Path, clip_id: str, span_id: str) -> list[dict]:
    """All recorded candidate records of one span, in file order."""
    out = []
    with open(run / "scores.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["clip_id"] == clip_id and r["span_id"] == span_id:
                out.append(r)
    if not out:
        raise SystemExit(f"{clip_id} {span_id}: no records in {run / 'scores.jsonl'}")
    return out


def _close(a: float, b: float) -> bool:
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=TOL)


def extract(ref: ClipRef) -> dict:
    import torch

    from masked_asr_alignment.align.ctc import char_frame_ranges, force_align
    from masked_asr_alignment.align.emissions import clip_log_probs
    from masked_asr_alignment.align.model import device, head_symbols
    from masked_asr_alignment.align.vocab import encode_target
    from masked_asr_alignment.align.window import candidate_window
    from masked_asr_alignment.constants import EPS, EPS_DEC, FRAME_SECONDS, LEAK_THRESHOLD
    from masked_asr_alignment.data.audio import load_audio
    from masked_asr_alignment.data.manifest import read_manifest
    from masked_asr_alignment.numbers import detect_spans, make_candidates, prenormalize, recover_spoken_spans
    from masked_asr_alignment.scoring.span_score import DIGIT_SYMBOLS, digit_leak, score_span

    run = run_dir(ref.run_id)
    rm = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    settings = {"eps": rm["eps"], "eps_dec": rm["eps_dec"], "leak_threshold": rm["leak_threshold"]}
    if settings != {"eps": EPS, "eps_dec": EPS_DEC, "leak_threshold": LEAK_THRESHOLD}:
        raise SystemExit(f"{ref.run_id}: run settings {settings} differ from the constants")
    (dataset, man), = rm["data_manifests"].items()
    manifest = Path(man["path"])
    if _sha256(manifest) != man["sha256"]:
        raise SystemExit(f"{manifest}: sha256 differs from the run manifest")
    clip = next((c for c in read_manifest(manifest) if c.clip_id == ref.clip_id), None)
    if clip is None:
        raise SystemExit(f"{ref.clip_id} not in {manifest}")
    records = recorded_span(run, ref.clip_id, ref.span_id)

    # Candidates, as in eval.run._process_clip.
    text = prenormalize(clip.transcript)
    spans = recover_spoken_spans(text) if dataset == "tvspeech" else detect_spans(text)
    span = spans[int(ref.span_id.removeprefix("s"))]
    cands = make_candidates(text, span, [o for o in spans if o is not span])
    if [(c.reading, c.main, c.text) for c in cands] != [(r["reading"], r["main"], r["text"]) for r in records]:
        raise SystemExit(f"{ref.clip_id} {ref.span_id}: recomputed candidates differ from the recorded ones")

    symbols = head_symbols()
    audio = load_audio(clip, data_dir())
    lp = clip_log_probs(audio, 16000)
    n_frames = lp.shape[0]
    scores = score_span(lp, cands, symbols)
    w = tuple(scores[0].window)
    leak_p, leak = digit_leak(lp, w, symbols, threshold=settings["leak_threshold"])

    # Check against the recorded run.
    checks = []
    for s, r in zip(scores, records):
        for key in ("sum_logprob", "span_score", "per_char", "sentence_loss"):
            checks.append((f"{s.reading}.{key}", getattr(s, key), r[key]))
        if list(s.window) != r["window"] or s.n_blank != r["n_blank"] or s.n_frames != r["n_frames"]:
            raise SystemExit(f"{ref.clip_id} {ref.span_id} {s.reading}: window or counts differ from the record")
    checks.append(("digit_leak_p", leak_p, records[0]["digit_leak_p"]))
    bad = [(k, a, b) for k, a, b in checks if not _close(a, b)]
    if bad or leak != records[0]["digit_leak"]:
        raise SystemExit(f"{ref.clip_id} {ref.span_id}: recomputed values differ from the record: {bad[:3]}")
    max_diff = max(abs(float(a) - float(b)) for _, a, b in checks)

    lp_cpu = lp.detach().to("cpu", torch.float32)
    digit_ids = [i for i, s in enumerate(symbols) if s in DIGIT_SYMBOLS]
    digit_post = lp_cpu[:, digit_ids].exp().max(dim=1).values  # per frame, as in digit_leak over W

    # Per candidate: the full path, character frame ranges and own window.
    per_cand = []
    for c, s, r in zip(cands, scores, records):
        ids = encode_target(c.text, symbols)
        path = force_align(lp_cpu, ids)
        ranges = char_frame_ranges(path, len(ids))
        own = candidate_window(ranges, c.span_start, c.span_end, n_frames)
        path_lp = lp_cpu[torch.arange(n_frames), torch.tensor(path)].tolist()
        if abs(math.fsum(path_lp[w[0]:w[1]]) - s.sum_logprob) > 1e-6:
            raise SystemExit(f"{ref.clip_id} {c.reading}: path log-probs over W do not add up to sum_logprob")
        per_cand.append({"cand": c, "score": s, "record": r, "ids": ids, "path": path, "ranges": ranges, "own": own,
                         "path_lp": path_lp})

    mains = [p for p in per_cand if p["cand"].main]
    lo = min(p["ranges"][max(p["cand"].span_start - CONTEXT_CHARS, 0)][0] for p in mains)
    hi = max(p["ranges"][min(p["cand"].span_end + CONTEXT_CHARS, len(p["ids"])) - 1][1] for p in mains)
    d0, d1 = max(0, min(lo, w[0]) - MARGIN_FRAMES), min(n_frames, max(hi, w[1]) + MARGIN_FRAMES)
    greedy = lp_cpu[d0:d1].argmax(dim=1).tolist()

    cand_out = []
    for p in per_cand:
        c = p["cand"]
        r0, r1 = max(c.span_start - CONTEXT_CHARS, 0), min(c.span_end + CONTEXT_CHARS, len(p["ids"]))
        cand_out.append(
            {
                "reading": c.reading,
                "main": c.main,
                "text": c.text,
                "span_start": c.span_start,
                "span_end": c.span_end,
                "chars": list(c.text),
                "ids": p["ids"],
                "path": p["path"],
                "char_ranges": [list(x) for x in p["ranges"]],
                "own_window": list(p["own"]),
                "path_logprob": [round(x, 6) for x in p["path_lp"]],
                "trellis_rows": [r0, r1],
                # log-prob of each shown character's symbol at each shown frame (rows r0..r1-1, frames d0..d1-1)
                "trellis_logprob": [[round(float(lp_cpu[t, p["ids"][i]]), 4) for t in range(d0, d1)]
                                    for i in range(r0, r1)],
                "recorded": p["record"],
            }
        )

    return {
        "key": ref.key,
        "story": ref.story,
        "dataset": dataset,
        "run_id": ref.run_id,
        "run_git_commit": rm["git_commit"],
        "scores_sha256": _sha256(run / "scores.jsonl"),
        "manifest_sha256": man["sha256"],
        "clip_id": ref.clip_id,
        "span_id": ref.span_id,
        "transcript": clip.transcript,
        "prenormalized": text,
        "duration_s": clip.duration_s,
        "frame_seconds": FRAME_SECONDS,
        "n_frames": n_frames,
        "window": list(w),
        "settings": settings,
        "digit_leak_p": leak_p,
        "digit_leak": leak,
        "blank_logprob": [round(float(lp_cpu[t, 0]), 4) for t in range(d0, d1)],
        "digit_posterior": [round(float(x), 5) for x in digit_post.tolist()],
        "display_frames": [d0, d1],
        "greedy_symbols": [symbols[i] if i != 0 else "" for i in greedy],
        "candidates": cand_out,
        "check": {"n_values": len(checks), "max_abs_diff": max_diff, "candidates_equal": True},
        "extracted_by": {"git_commit": _git_head(), "device": device(), "unix": time.time()},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--clip", action="append", choices=sorted(BY_KEY), help="clip key (repeatable); default all")
    a = ap.parse_args(argv)
    out_dir = anim_data_dir().resolve()
    # Nothing is ever written under a data folder: neither the data root in use
    # (MASKED_ASR_DATA_DIR or the one found upwards) nor this checkout's data/.
    forbidden = {data_dir().resolve(), (REPO / "data").resolve()}
    hit = forbidden.intersection([out_dir, *out_dir.parents])
    if hit:
        raise SystemExit(f"refusing to write under the data folder {sorted(map(str, hit))[0]}: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    for ref in [BY_KEY[k] for k in a.clip] if a.clip else ALL_CLIPS:
        t = time.perf_counter()
        doc = extract(ref)
        path = anim_data_path(ref)
        path.write_text(json.dumps(doc, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{ref.key}: {ref.clip_id} {ref.span_id} -> {path} "
              f"({doc['check']['n_values']} values match the record, max |diff| {doc['check']['max_abs_diff']:.2e}; "
              f"{time.perf_counter() - t:.1f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
