"""0008: the per-clip winners file (`winners_by_clip.jsonl`) from a finished run.

Spec: `docs/decisions/0008-winners-by-clip-export.md` (Accepted 2026-12-04), which
replaces the per-span output of `docs/decisions/0007-winners-by-span-export.md`.
0007 decisions 2 (winner rule), 5 (variants), 6 (guards) and its clarifications
still apply, to the span objects inside each clip's `spans`.

Public interface proposed by qa (catalog, "0008"):
- `masked_asr_alignment.eval.winners.export_winners(run_dir, manifest, out, *, overwrite=False) -> Path`
  reads `scores.jsonl`, `exclusions.jsonl`, `summary.json` and `run_manifest.json`
  from `run_dir` and the clip manifest `manifest`; writes one JSON line per clip
  to `out` (tmp file, then rename) and returns the path written.
- `masked_asr_alignment.eval.winners.main(argv) -> int`, the CLI
  `python -m masked_asr_alignment.eval.winners --run R --manifest M --out O [--overwrite]`,
  which prints the 0008 decision 4 summary after writing.

Refusals (nothing is written): ValueError for an `out` equal to or inside
`run_dir` (resolved, checked first), for eps / eps_dec missing, null or unequal
between summary.json and run_manifest.json, for a manifest of another dataset
or whose sha256 differs from (or is not recorded in) `run_manifest.json`, and for
a span whose text differs from the run's `span_text`; FileExistsError for an
existing `out` without `overwrite`.

The fake runs are built in `tmp_path` the way `eval.run._process_clip` builds a
run: `prenormalize`, then `detect_spans` (or `recover_spoken_spans` for
`tvspeech`), span ids s0, s1, ..., single-digit spans as `single_digit`
exclusion items, `make_candidates` for the records, with hand-chosen synthetic
scores and windows. The expected clip texts are hand-written. eps and eps_dec are
0.25 and 0.5 (exact in binary; eps is not the code default). No model, no audio.

The lead's "Clarifications after qa Phase A" in 0008 (2026-12-04) are pinned by
WINC-33 … 36: a single digit takes `make_candidates`' reading with its unit
(cl. 1); "in the run files" means the clip id is in scores.jsonl or
exclusions.jsonl, and a span the run files lack is refused (cl. 2); the
single-digit span fields (cl. 3). The `single_digit_mismatch` case of cl. 1 is
not tested: it cannot be built without faking `make_candidates`.

qa readings, adopted by the lead in cl. 4:
- `unclear_spans` lists span ids in span order;
- on a tie and a winner `reason` is null (0007 dec. 3); excluded spans carry
  their exclusion reason;
- a tie and an excluded span have `reading` null and `reading_text` equal to
  their `span_text` (what went into `text`);
- the printed summary is matched loosely: each status with its count, one line
  per listed unclear clip holding its span ids and reasons ("tie" for a tie),
  exactly min(20, n) unclear clips named, the output path, and the word
  "partial" for a partial run.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from _helpers import mod

EPS, EPS_DEC = 0.25, 0.5
FLEURS = "fleurs_th_th"
TV = "tvspeech"

CLIP_FIELDS = {"dataset", "clip_id", "duration", "text", "source_text", "status", "unclear_spans", "spans"}
SPAN_FIELDS = {
    "span_id", "format", "span_text", "span_start", "span_duration", "status", "reading", "reading_text",
    "reason", "scorer", "delta", "threshold", "latin_adjacent", "digit_leak", "bpe_cross",
    "variant_best", "best_variant", "best_variant_text",
}


def w():
    return mod("eval.winners")


# --------------------------------------------------------------------------- #
# Plans: what the fake run recorded for each span
# --------------------------------------------------------------------------- #
def ctc(d, c, window, **kw):
    """A CTC-decided span: `d`, `c` are the main CTC span scores; W = `window` (frames)."""
    return {"kind": "scored", "scorer": "ctc", "d": d, "c": c, "window": window, **kw}


def dec(d, c, d_ce, c_ce, window, *, d_sent=20.0, c_sent=20.0, **kw):
    """A decoder-decided (digit_leak) span: span CE `d_ce`, `c_ce`; sentence CE `d_sent`, `c_sent`."""
    return {"kind": "scored", "scorer": "decoder", "d": d, "c": c, "d_ce": d_ce, "c_ce": c_ce,
            "d_sent": d_sent, "c_sent": c_sent, "window": window, **kw}


def excl(reason):
    return {"kind": "excluded", "reason": reason}


def _clip(clip_id, dataset, transcript, duration_s):
    return {"clip_id": clip_id, "dataset": dataset, "split": "test", "transcript": transcript,
            "duration_s": duration_s, "sample_rate": 16000, "n_samples": int(round(duration_s * 16000)),
            "audio_path": f"raw/{dataset}/{clip_id}.wav", "license": "test", "source_revision": "r0"}


# The main fake run (FLEURS-like: Arabic digits, `detect_spans`), in manifest order (not sorted).
MAIN_CLIPS = [
    _clip("f09", FLEURS, "ราคา 120 บาท เวลา 10:30 น.", 4.56789),
    _clip("f03", FLEURS, "อายุ 30 ปี", 2.1),
    _clip("f04", FLEURS, "ได้ 40 และ 50 คะแนน", 3.0),
    _clip("f07", FLEURS, "มี 60 กับ 70 คน", 3.33333),
    _clip("f08", FLEURS, "ราว 80 คน", 1.9996),
    _clip("f02", FLEURS, "ได้90คะแนน", 1.23449),
    _clip("f05", FLEURS, "รุ่น iPhone 15 ออกแล้ว", 2.5),
    _clip("f06", FLEURS, "นัด 10:00 นาฬิกา", 2.0),
    _clip("f10", FLEURS, "มี 5 คน และ 25 คน", 3.7),
    _clip("f11", FLEURS, "ไม่มีตัวเลขเลย", 1.5),
    _clip("f12", FLEURS, "จ่าย 50 บาท", 1.8),
    _clip("f13", FLEURS, "ที่ 35 กับ 45", 2.2),
    _clip("f14", FLEURS, "ห้อง 7", 1.1),
    _clip("f15", FLEURS, "ไม่มีตัวเลขอีก", 0.98761),
    _clip("f16", FLEURS, "เบอร์ 081-234-5678", 4.0),
    _clip("f17", FLEURS, "ซื้อ 300 บาท", 1.6),
    _clip("f18", FLEURS, "ที่ 35 กับ 45", 2.4),
]

MAIN_PLAN = {
    ("f09", "s0"): ctc(-1.0, -0.5, [25, 61]),                    # price, cardinal, Δ +0.5
    ("f09", "s1"): ctc(-0.25, -1.0, [70, 133]),                  # time, digit, Δ -0.75
    ("f03", "s0"): ctc(-1.0, -0.875, [10, 40]),                  # CTC tie, |Δ| 0.125 < ε
    ("f04", "s0"): ctc(-1.0, -0.75, [12, 30]),                   # Δ == +ε -> cardinal (strict)
    ("f04", "s1"): ctc(-0.5, -0.75, [40, 58]),                   # Δ == -ε -> digit
    ("f07", "s0"): dec(-0.25, -1.0, 3.0, 1.0, [8, 30], d_sent=10.0, c_sent=12.0),   # ΔDEC +2 against CTC
    ("f07", "s1"): dec(-1.0, -0.25, 1.0, 1.5, [36, 60], d_sent=12.0, c_sent=10.0),  # ΔDEC == -ε_dec
    ("f08", "s0"): dec(-1.0, -0.25, 1.25, 1.0, [5, 25]),        # decoder tie, CTC clear
    ("f02", "s0"): dec(-0.25, -1.0, 1.0, 4.0, [4, 22], d_sent=10.0, c_sent=7.0, c_bpe=True),  # bpe_cross
    ("f05", "s0"): ctc(-0.25, -1.0, [30, 45]),                   # latin_adjacent, digit
    ("f06", "s0"): ctc(-1.0, -0.5, [6, 40], variants={"cardinal_mong": -0.2, "cardinal_jud": -0.125}),
    ("f10", "s1"): ctc(-1.0, -0.5, [50, 70]),                    # s0 is a single digit
    ("f12", "s0"): excl("vocab_skip"),
    ("f13", "s0"): excl("decoder_too_long"),
    ("f13", "s1"): ctc(-1.0, -0.5, [44, 66]),
    ("f16", "s0"): excl("clip_error"),
    ("f17", "s0"): excl("candidate_error"),
    ("f18", "s0"): ctc(-0.5, -0.5, [10, 30]),                    # tie, Δ 0
    ("f18", "s1"): excl("clip_error"),
}

# clip -> (status, unclear_spans, text)
EXPECTED_CLIPS = {
    "f09": ("clear", [], "ราคา หนึ่งร้อยยี่สิบบาท เวลา หนึ่งศูนย์จุดสามศูนย์นาฬิกา"),
    "f03": ("unclear", ["s0"], "อายุ 30 ปี"),
    "f04": ("clear", [], "ได้ สี่สิบ และ ห้าศูนย์ คะแนน"),
    "f07": ("clear", [], "มี หกสิบ กับ เจ็ดศูนย์ คน"),
    "f08": ("unclear", ["s0"], "ราว 80 คน"),
    "f02": ("clear", [], "ได้เก้าสิบคะแนน"),
    "f05": ("clear", [], "รุ่น iPhone หนึ่งห้า ออกแล้ว"),
    "f06": ("clear", [], "นัด สิบนาฬิกา"),
    "f10": ("clear", [], "มี ห้า คน และ ยี่สิบห้า คน"),
    "f11": ("no_numbers", [], "ไม่มีตัวเลขเลย"),
    "f12": ("unclear", ["s0"], "จ่าย 50 บาท"),
    "f13": ("unclear", ["s0"], "ที่ 35 กับ สี่สิบห้า"),
    "f14": ("clear", [], "ห้อง เจ็ด"),
    "f15": ("no_numbers", [], "ไม่มีตัวเลขอีก"),
    "f16": ("unclear", ["s0"], "เบอร์ 081-234-5678"),
    "f17": ("unclear", ["s0"], "ซื้อ 300 บาท"),
    "f18": ("unclear", ["s0", "s1"], "ที่ 35 กับ 45"),
}

# (clip, span) -> (status, reading, scorer, delta, threshold) for the scored spans
EXPECTED_SCORED = {
    ("f09", "s0"): ("winner", "cardinal", "ctc", 0.5, EPS),
    ("f09", "s1"): ("winner", "digit", "ctc", -0.75, EPS),
    ("f03", "s0"): ("tie", None, "ctc", 0.125, EPS),
    ("f04", "s0"): ("winner", "cardinal", "ctc", 0.25, EPS),
    ("f04", "s1"): ("winner", "digit", "ctc", -0.25, EPS),
    ("f07", "s0"): ("winner", "cardinal", "decoder", 2.0, EPS_DEC),
    ("f07", "s1"): ("winner", "digit", "decoder", -0.5, EPS_DEC),
    ("f08", "s0"): ("tie", None, "decoder", 0.25, EPS_DEC),
    ("f02", "s0"): ("winner", "cardinal", "decoder", 3.0, EPS_DEC),
    ("f05", "s0"): ("winner", "digit", "ctc", -0.75, EPS),
    ("f06", "s0"): ("winner", "cardinal", "ctc", 0.5, EPS),
    ("f10", "s1"): ("winner", "cardinal", "ctc", 0.5, EPS),
    ("f13", "s1"): ("winner", "cardinal", "ctc", 0.5, EPS),
    ("f18", "s0"): ("tie", None, "ctc", 0.0, EPS),
}

# (clip, span) -> reading_text for the winners, hand-written
EXPECTED_READING_TEXT = {
    ("f09", "s0"): "หนึ่งร้อยยี่สิบบาท",
    ("f09", "s1"): "หนึ่งศูนย์จุดสามศูนย์นาฬิกา",
    ("f04", "s0"): "สี่สิบ",
    ("f04", "s1"): "ห้าศูนย์",
    ("f07", "s0"): "หกสิบ",
    ("f07", "s1"): "เจ็ดศูนย์",
    ("f02", "s0"): "เก้าสิบ",
    ("f05", "s0"): "หนึ่งห้า",
    ("f06", "s0"): "สิบนาฬิกา",
    ("f10", "s1"): "ยี่สิบห้า",
    ("f13", "s1"): "สี่สิบห้า",
}

EXPECTED_EXCLUDED = {  # (clip, span) -> (reason, format, span_text)
    ("f12", "s0"): ("vocab_skip", "price", "50 บาท"),
    ("f13", "s0"): ("decoder_too_long", "plain", "35"),
    ("f16", "s0"): ("clip_error", "phone", "081-234-5678"),
    ("f17", "s0"): ("candidate_error", "price", "300 บาท"),
    ("f18", "s1"): ("clip_error", "plain", "45"),
}

EXPECTED_SINGLE_DIGIT = {  # (clip, span) -> (span_text, Thai word)
    ("f10", "s0"): ("5", "ห้า"),
    ("f14", "s0"): ("7", "เจ็ด"),
}

# The TVSpeech fake run (`recover_spoken_spans`)
TV_CLIPS = [
    _clip("t1", TV, "ราคาร้อยยี่สิบบาท", 1.5),
    _clip("t2", TV, "มีห้าคนกับยี่สิบห้าคน", 2.0),
    _clip("t3", TV, "สามสี่คน", 1.2),          # an approximation: not a span (0003 dec. 4)
    _clip("t4", TV, "ไม่มีเลข", 0.9),
]
TV_PLAN = {
    ("t1", "s0"): ctc(-0.25, -1.0, [10, 40]),   # digit
    ("t2", "s1"): ctc(-0.25, -1.0, [30, 50]),   # digit; s0 ห้า is a single digit
}

# Single digits with a unit, a decimal, a leading zero, and next to a Latin word (clarifications 1, 3):
# clip -> (transcript, span_text, Thai reading with its unit, expected text, latin_adjacent)
SINGLE_DIGIT_CASES = {
    "g1": ("จ่าย 5 บาท", "5 บาท", "ห้าบาท", "จ่าย ห้าบาท", False),
    "g2": ("ยาว 2.4 เมตร", "2.4", "สองจุดสี่", "ยาว สองจุดสี่ เมตร", False),
    "g3": ("รุ่น iPhone 7", "7", "เจ็ด", "รุ่น iPhone เจ็ด", True),
    "g4": ("ห้อง 05", "05", "ศูนย์ห้า", "ห้อง ศูนย์ห้า", False),
}
SD_CLIPS = [_clip(cid, FLEURS, case[0], 1.0) for cid, case in SINGLE_DIGIT_CASES.items()]


# --------------------------------------------------------------------------- #
# The fake run builder (mirrors eval.run._process_clip / run_dataset)
# --------------------------------------------------------------------------- #
def _record(clip, sid, span, cand, spec):
    if cand.main:
        side = "d" if cand.reading == "digit" else "c"
        score = spec[side]
        ce = spec.get(f"{side}_ce", 2.0)
        sent = spec.get(f"{side}_sent", 20.0)
        bpe = bool(spec.get(f"{side}_bpe", False))
    else:
        score = (spec.get("variants") or {}).get(cand.reading, -5.0)
        ce, sent, bpe = 9.0, 99.0, False
    n_chars = cand.span_end - cand.span_start
    n_frames = spec["window"][1] - spec["window"][0]
    leak = spec["scorer"] == "decoder"
    return {
        "dataset": clip["dataset"], "clip_id": clip["clip_id"], "span_id": sid, "format": span.format,
        "reading": cand.reading, "main": cand.main, "span_text": span.text, "value": span.value,
        "text": cand.text, "span_start": cand.span_start, "span_end": cand.span_end,
        "window": list(spec["window"]),
        "sum_logprob": score * n_frames, "n_frames": n_frames, "n_blank": 4, "n_chars": n_chars,
        "span_score": score, "per_char": score * n_frames / n_chars, "sentence_loss": 30.0,
        "scorer": spec["scorer"],
        "dec_span_ce": ce, "dec_n_tokens": 3, "dec_mean_ce": ce / 3,
        "dec_sentence_ce": sent, "dec_prior_subtracted": 0.0,
        "bpe_cross": bpe, "span_bpe_cross": bool(spec.get("d_bpe") or spec.get("c_bpe")),
        "digit_leak": leak, "digit_leak_p": 0.9 if leak else 0.1,
        "latin_adjacent": span.latin_adjacent, "multi_span": span.multi_span, "single_digit": False,
        "label": span.label, "tv_arabic_digits": False,
    }


def _jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _write_json(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build(root: Path, clips, plan, *, selected=None, name="run1"):
    """Write a clip manifest and a fake run of it; return (run_dir, manifest path)."""
    from masked_asr_alignment.numbers import (
        detect_spans,
        make_candidates,
        prenormalize,
        recover_spoken_spans,
        spoken_approximations,
    )

    dataset = clips[0]["dataset"]
    manifest = root / "manifests" / f"{name}.jsonl"
    _jsonl(manifest, clips)
    chosen = clips if selected is None else [c for c in clips if c["clip_id"] in set(selected)]
    records, items = [], []
    n_scored = 0
    for clip in chosen:
        text = prenormalize(clip["transcript"])
        if dataset == TV:
            spans = recover_spoken_spans(text)
            for a, b in spoken_approximations(text):
                items.append({"reason": "approximation", "clip_id": clip["clip_id"], "span_id": None,
                              "format": "n/a", "text": text[a:b]})
        else:
            spans = detect_spans(text)
        for i, span in enumerate(spans):
            sid = f"s{i}"
            if span.single_digit:
                items.append({"reason": "single_digit", "clip_id": clip["clip_id"], "span_id": sid,
                              "format": span.format, "span_text": span.text})
                continue
            spec = plan[(clip["clip_id"], sid)]
            if spec["kind"] == "excluded":
                items.append({"reason": spec["reason"], "clip_id": clip["clip_id"], "span_id": sid,
                              "format": span.format, "span_text": span.text, "error": "fake"})
                continue
            others = [o for o in spans if o is not span]
            for cand in make_candidates(text, span, others):
                records.append(_record(clip, sid, span, cand, spec))
            n_scored += 1
            if span.latin_adjacent:  # a flag item for a scored span: adds nothing (0007 cl. 1)
                items.append({"reason": "latin_adjacent", "clip_id": clip["clip_id"], "span_id": sid,
                              "format": span.format, "span_text": span.text})
    run = root / "runs" / name
    run.mkdir(parents=True)
    _jsonl(run / "scores.jsonl", records)
    _jsonl(run / "exclusions.jsonl", items)
    clip_counts = {"n_manifest": len(clips), "n_selected": len(chosen)}
    _write_json(run / "summary.json", {
        "dataset": dataset, "n_results": n_scored, "eps": EPS, "eps_dec": EPS_DEC, "n_resamples": 50,
        "seed": 7, "leak_threshold": 0.5, "git_commit": "abc1234", "summary": {},
        "exclusions": {"counts": {}, "clips": clip_counts},
    })
    _write_json(run / "run_manifest.json", {
        "git_commit": "abc1234", "model_revisions": {}, "eps": EPS, "eps_dec": EPS_DEC, "leak_threshold": 0.5,
        "dropped_clip_ids": [], "data_manifests": {dataset: {"path": str(manifest), "sha256": _sha(manifest)}},
        "dataset": dataset, "n_resamples": 50, "bootstrap_seed": 7,
        "selection": {"clip_ids": None if selected is None else list(selected), "limit": None, **clip_counts},
    })
    return run, manifest


def _snapshot(root: Path) -> dict[str, str]:
    snap = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            snap[rel] = "link:" + os.readlink(p)
        elif p.is_dir():
            snap[rel] = "dir"
        else:
            snap[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def _spans(rows) -> dict[tuple[str, str], dict]:
    return {(r["clip_id"], sp["span_id"]): sp for r in rows for sp in r["spans"]}


@pytest.fixture
def main_run(tmp_path):
    return _build(tmp_path, MAIN_CLIPS, MAIN_PLAN)


@pytest.fixture
def rows(main_run, tmp_path):
    run, manifest = main_run
    return _rows(w().export_winners(run, manifest, tmp_path / "out" / "winners_by_clip.jsonl"))


# --------------------------------------------------------------------------- #
# Clip lines (dec. 2, 3)
# --------------------------------------------------------------------------- #
def test_one_line_per_clip_with_the_0008_fields(main_run, tmp_path):
    # WINC-01 (dec. 3, 6): returns the file written; one line per manifest clip, each with every
    # 0008 clip field and every span field; dataset and clip_id from the manifest; no `<out>.tmp`
    run, manifest = main_run
    out = tmp_path / "winners_by_clip.jsonl"
    ret = w().export_winners(run, manifest, out)
    assert Path(ret).resolve() == out.resolve()
    rows = _rows(out)
    assert len(rows) == len(MAIN_CLIPS)
    for r in rows:
        assert CLIP_FIELDS <= set(r), sorted(CLIP_FIELDS - set(r))
        assert r["dataset"] == FLEURS
        assert isinstance(r["spans"], list) and isinstance(r["unclear_spans"], list)
        for sp in r["spans"]:
            assert SPAN_FIELDS <= set(sp), (r["clip_id"], sorted(SPAN_FIELDS - set(sp)))
    assert not out.with_name(out.name + ".tmp").exists()


def test_clips_in_manifest_order_and_spans_in_span_order(rows):
    # WINC-02 (dec. 3, 5): a run that selected every clip gives every manifest clip, no_numbers
    # clips included, in manifest order (not sorted); span ids s0, s1, ... in order, as in the run
    assert [r["clip_id"] for r in rows] == [c["clip_id"] for c in MAIN_CLIPS]
    for r in rows:
        assert [sp["span_id"] for sp in r["spans"]] == [f"s{i}" for i in range(len(r["spans"]))], r["clip_id"]


def test_clip_status_and_unclear_spans(rows):
    # WINC-03 (dec. 2, 3, 4): "clear" when every span has a winner or is a single digit;
    # "unclear" with at least one tie or excluded span, listed in unclear_spans (span order);
    # "no_numbers" with no span
    got = {r["clip_id"]: (r["status"], r["unclear_spans"]) for r in rows}
    assert got == {k: (status, unclear) for k, (status, unclear, _) in EXPECTED_CLIPS.items()}
    for r in rows:
        kept = [sp["span_id"] for sp in r["spans"] if sp["status"] in ("tie", "excluded")]
        assert r["unclear_spans"] == kept, r["clip_id"]


def test_text_is_built_right_to_left_and_text_outside_spans_is_unchanged(rows):
    # WINC-04 (dec. 2): source_text is prenormalize(transcript) (f09's "น." becomes นาฬิกา);
    # every winner is replaced in clips with several spans; text outside the spans is
    # byte-identical to source_text; the spans found are the run's (detect_spans here)
    from masked_asr_alignment.numbers import detect_spans, prenormalize

    transcripts = {c["clip_id"]: c["transcript"] for c in MAIN_CLIPS}
    for r in rows:
        assert r["source_text"] == prenormalize(transcripts[r["clip_id"]]), r["clip_id"]
        assert r["text"] == EXPECTED_CLIPS[r["clip_id"]][2], r["clip_id"]
    f09 = next(r for r in rows if r["clip_id"] == "f09")
    assert f09["source_text"] == "ราคา 120 บาท เวลา 10:30 นาฬิกา"
    for r in rows:  # the text is source_text with each span's [start, end) swapped for reading_text
        found = detect_spans(r["source_text"])
        assert [s.text for s in found] == [sp["span_text"] for sp in r["spans"]], r["clip_id"]
        pieces, pos = [], 0
        for s, sp in zip(found, r["spans"]):
            pieces += [r["source_text"][pos:s.start], sp["reading_text"]]
            pos = s.end
        pieces.append(r["source_text"][pos:])
        assert r["text"] == "".join(pieces), r["clip_id"]


# --------------------------------------------------------------------------- #
# The winner rule on the spans (0007 dec. 2, 5; 0008 dec. 2)
# --------------------------------------------------------------------------- #
def test_span_status_reading_scorer_delta_and_threshold(rows, main_run):
    # WINC-05 (0007 dec. 2; 0008 dec. 3): status, reading, scorer, signed delta and threshold per
    # scored span with the run's eps (0.25, not the code default) and eps_dec; the reading equals
    # metrics.winner on span_results_from_records; reason is null on a winner and a tie
    from masked_asr_alignment.eval import metrics
    from masked_asr_alignment.eval.run_io import read_score_records, span_results_from_records

    run, _ = main_run
    got = _spans(rows)
    for key, (status, reading, scorer, delta, threshold) in EXPECTED_SCORED.items():
        sp = got[key]
        assert (sp["status"], sp["reading"], sp["scorer"]) == (status, reading, scorer), key
        assert sp["delta"] == pytest.approx(delta, abs=1e-12), key
        assert sp["threshold"] == threshold, key
        assert sp["reason"] is None, key
    results = span_results_from_records(read_score_records(run / "scores.jsonl"))
    assert {(r.clip_id, r.span_id) for r in results} == set(EXPECTED_SCORED)
    for res in results:
        m = metrics.winner(res, EPS, EPS_DEC)
        sp = got[(res.clip_id, res.span_id)]
        assert (sp["status"], sp["reading"]) == (("tie", None) if m == "tie" else ("winner", m)), res.span_id


@pytest.mark.parametrize("key, delta", [(("f04", "s0"), 0.25), (("f04", "s1"), -0.25)], ids=["plus_eps", "minus_eps"])
def test_ctc_delta_exactly_eps_is_a_winner_and_is_replaced(rows, key, delta):
    # WINC-06 (0007 dec. 2: a tie is |Δ| < ε, strictly; metrics.span_winner): the winner's
    # reading goes into the text, and the clip stays clear
    from masked_asr_alignment.eval.metrics import span_winner

    expected = "cardinal" if delta > 0 else "digit"
    assert span_winner(delta, EPS) == expected  # the oracle itself
    sp = _spans(rows)[key]
    assert sp["delta"] == delta
    assert (sp["status"], sp["reading"]) == ("winner", expected)
    clip = next(r for r in rows if r["clip_id"] == key[0])
    assert clip["status"] == "clear" and sp["reading_text"] in clip["text"]


@pytest.mark.parametrize("key, expected, delta", [(("f07", "s0"), "cardinal", 2.0), (("f07", "s1"), "digit", -0.5)],
                         ids=["decoder_against_ctc", "minus_eps_dec"])
def test_digit_leak_spans_are_decided_by_the_decoder_with_eps_dec(rows, key, expected, delta):
    # WINC-07 (0007 dec. 2; 0002 ch. 1): a digit_leak span uses ΔDEC on the span CE and ε_dec,
    # strictly; the CTC Δ and the sentence CE point the other way; |ΔDEC| == ε_dec in the second
    sp = _spans(rows)[key]
    assert (sp["scorer"], sp["digit_leak"]) == ("decoder", True)
    assert (sp["status"], sp["reading"]) == ("winner", expected)
    assert sp["delta"] == delta and sp["threshold"] == EPS_DEC


def test_a_bpe_cross_span_is_decided_by_the_sentence_ce(rows):
    # WINC-08 (0007 dec. 2; 0002 ch. 4, cl. 16): f02/s0 is decoder-decided and only its cardinal
    # record crosses; ΔDEC is the sentence CE difference 10 - 7 = +3 (the span CE says digit);
    # the cardinal reading goes into a text with no spaces around the span
    sp = _spans(rows)[("f02", "s0")]
    assert sp["bpe_cross"] is True
    assert (sp["status"], sp["reading"], sp["scorer"], sp["delta"]) == ("winner", "cardinal", "decoder", 3.0)
    assert sp["reading_text"] == "เก้าสิบ"
    assert next(r for r in rows if r["clip_id"] == "f02")["text"] == "ได้เก้าสิบคะแนน"


def test_reading_text_is_the_winning_main_records_slice(rows, main_run):
    # WINC-09 (0008 dec. 2, 3; 0007 dec. 3 `winner_reading`): reading_text is the winning main
    # record's text[span_start:span_end] with that record's own offsets, not span_text
    run, _ = main_run
    recs = {(r["clip_id"], r["span_id"], r["reading"]): r for r in _rows(run / "scores.jsonl") if r["main"]}
    got = _spans(rows)
    for key, text in EXPECTED_READING_TEXT.items():
        sp = got[key]
        win = recs[(*key, sp["reading"])]
        assert sp["reading_text"] == win["text"][win["span_start"]:win["span_end"]] == text, key
        assert sp["reading_text"] != sp["span_text"], key


def test_flags_and_a_latin_adjacent_span_is_replaced(rows):
    # WINC-10 (0007 dec. 3, 4; 0008 dec. 3): latin_adjacent, digit_leak and bpe_cross (span level)
    # from the records on every scored span; the latin_adjacent span is scored, so its winner
    # goes into the text and the clip is clear
    got = _spans(rows)
    flags = {k: (got[k]["latin_adjacent"], got[k]["digit_leak"], got[k]["bpe_cross"]) for k in EXPECTED_SCORED}
    expected = {k: (False, False, False) for k in EXPECTED_SCORED}
    expected.update({
        ("f07", "s0"): (False, True, False), ("f07", "s1"): (False, True, False),
        ("f08", "s0"): (False, True, False), ("f02", "s0"): (False, True, True),
        ("f05", "s0"): (True, False, False),
    })
    assert flags == expected
    f05 = next(r for r in rows if r["clip_id"] == "f05")
    assert (f05["status"], f05["text"]) == ("clear", "รุ่น iPhone หนึ่งห้า ออกแล้ว")


def test_variant_best_is_noted_and_the_text_stays_the_main_winner(rows, main_run):
    # WINC-11 (0007 dec. 5, cl. 2 as refined; 0008 dec. 2): on f06/s0 both variants beat both
    # main readings by more than ε (cardinal_mong by 0.3, cardinal_jud by 0.375 over the better
    # main); the larger margin wins although it is the later record. The text keeps the main
    # cardinal. The flagged spans are variants.variant_best_spans; the others are false and null.
    from masked_asr_alignment.eval.run_io import read_score_records
    from masked_asr_alignment.eval.variants import variant_best_spans

    run, _ = main_run
    got = _spans(rows)
    sp = got[("f06", "s0")]
    assert sp["variant_best"] is True
    assert (sp["best_variant"], sp["best_variant_text"]) == ("cardinal_jud", "นัดสิบจุดศูนย์ศูนย์นาฬิกา")
    assert (sp["reading"], sp["reading_text"]) == ("cardinal", "สิบนาฬิกา")
    assert next(r for r in rows if r["clip_id"] == "f06")["text"] == "นัด สิบนาฬิกา"
    flagged = {k for k in EXPECTED_SCORED if got[k]["variant_best"]}
    assert flagged == set(variant_best_spans(read_score_records(run / "scores.jsonl"), EPS, EPS_DEC))
    for k in EXPECTED_SCORED:
        if k != ("f06", "s0"):
            assert got[k]["variant_best"] is False, k
            assert got[k]["best_variant"] is None and got[k]["best_variant_text"] is None, k


# --------------------------------------------------------------------------- #
# Ties, exclusions, single digits, no numbers (dec. 2, 3)
# --------------------------------------------------------------------------- #
def test_a_tie_is_kept_as_written_and_flagged(rows):
    # WINC-12 (dec. 2, 3, 4): a CTC tie, a decoder tie, and a tie beside an excluded span stay
    # as written (reading null, reading_text == span_text); delta, threshold and times are given
    got = _spans(rows)
    for key in (("f03", "s0"), ("f08", "s0"), ("f18", "s0")):
        sp = got[key]
        assert sp["status"] == "tie" and sp["reading"] is None, key
        assert sp["reading_text"] == sp["span_text"], key
        assert sp["delta"] is not None and sp["threshold"] is not None, key
        assert sp["span_start"] is not None and sp["span_duration"] is not None, key
        clip = next(r for r in rows if r["clip_id"] == key[0])
        assert clip["status"] == "unclear" and key[1] in clip["unclear_spans"], key
        assert clip["text"] == clip["source_text"], key


@pytest.mark.parametrize("key", list(EXPECTED_EXCLUDED), ids=[f"{c}-{s}" for c, s in EXPECTED_EXCLUDED])
def test_an_excluded_span_is_kept_as_written_and_flagged(rows, key):
    # WINC-13 (dec. 2, 3; 0007 cl. 3): vocab_skip, decoder_too_long, clip_error, candidate_error:
    # status excluded with the reason; kept as written; scores, flags, variant fields and times
    # null; the clip is unclear and lists the span
    reason, fmt, span_text = EXPECTED_EXCLUDED[key]
    sp = _spans(rows)[key]
    assert (sp["status"], sp["reason"], sp["format"], sp["span_text"]) == ("excluded", reason, fmt, span_text)
    assert sp["reading"] is None and sp["reading_text"] == span_text
    for field in ("scorer", "delta", "threshold", "latin_adjacent", "digit_leak", "bpe_cross",
                  "variant_best", "best_variant", "best_variant_text", "span_start", "span_duration"):
        assert sp[field] is None, field
    clip = next(r for r in rows if r["clip_id"] == key[0])
    assert clip["status"] == "unclear" and key[1] in clip["unclear_spans"]
    assert span_text in clip["text"]


def test_a_single_digit_becomes_its_thai_word_and_counts_as_clear(rows):
    # WINC-14 (dec. 2, 3): "5" -> ห้า and "7" -> เจ็ด in the text; status single_digit, not in
    # unclear_spans; never aligned, so the times and the score fields are null; f14 (a single
    # digit only) and f10 (with a winner) are clear
    got = _spans(rows)
    for key, (span_text, word) in EXPECTED_SINGLE_DIGIT.items():
        sp = got[key]
        assert (sp["status"], sp["span_text"], sp["reading_text"]) == ("single_digit", span_text, word), key
        for field in ("span_start", "span_duration", "scorer", "delta", "threshold",
                      "variant_best", "best_variant", "best_variant_text"):
            assert sp[field] is None, (key, field)
    by_clip = {r["clip_id"]: r for r in rows}
    assert (by_clip["f14"]["status"], by_clip["f14"]["text"], by_clip["f14"]["unclear_spans"]) == (
        "clear", "ห้อง เจ็ด", [])
    assert (by_clip["f10"]["status"], by_clip["f10"]["text"]) == ("clear", "มี ห้า คน และ ยี่สิบห้า คน")


def test_a_clip_with_no_numbers_is_written_unchanged(rows):
    # WINC-15 (dec. 2, 3; user: "Include unchanged"): status no_numbers, no spans, no unclear
    # spans, text == source_text, and a duration
    by_clip = {r["clip_id"]: r for r in rows}
    for cid in ("f11", "f15"):
        r = by_clip[cid]
        assert (r["status"], r["spans"], r["unclear_spans"]) == ("no_numbers", [], []), cid
        assert r["text"] == r["source_text"] == EXPECTED_CLIPS[cid][2], cid
        assert r["duration"] is not None, cid


# --------------------------------------------------------------------------- #
# Duration and span timing (dec. 3a, 3b)
# --------------------------------------------------------------------------- #
def test_duration_is_the_manifest_duration_rounded_to_3_decimals(rows):
    # WINC-16 (dec. 3b): every clip line, no_numbers included, has duration =
    # round(duration_s, 3), a JSON number
    durations = {c["clip_id"]: c["duration_s"] for c in MAIN_CLIPS}
    for r in rows:
        assert isinstance(r["duration"], (int, float)) and not isinstance(r["duration"], bool), r["clip_id"]
        assert r["duration"] == round(durations[r["clip_id"]], 3), r["clip_id"]
    by_clip = {r["clip_id"]: r["duration"] for r in rows}
    assert (by_clip["f09"], by_clip["f07"], by_clip["f08"], by_clip["f02"], by_clip["f15"]) == (
        4.568, 3.333, 2.0, 1.234, 0.988)


def test_span_start_and_duration_come_from_w_in_seconds(rows):
    # WINC-17 (dec. 3a): span_start = W start and span_duration = W end - W start, in seconds by
    # align.window.frames_to_seconds (20 ms frames), rounded to 3 decimals, JSON numbers; W is
    # the score records' `window`. Given for winners and ties; null for single-digit and
    # excluded spans.
    from masked_asr_alignment.align.window import frames_to_seconds

    got = _spans(rows)
    for key in EXPECTED_SCORED:
        start_s, end_s = frames_to_seconds(tuple(MAIN_PLAN[key]["window"]), frame_seconds=0.02)  # model A run
        sp = got[key]
        for field in ("span_start", "span_duration"):
            assert isinstance(sp[field], (int, float)) and not isinstance(sp[field], bool), (key, field)
        assert sp["span_start"] == round(start_s, 3), key
        assert sp["span_duration"] == round(end_s - start_s, 3), key
    assert (got[("f09", "s0")]["span_start"], got[("f09", "s0")]["span_duration"]) == (0.5, 0.72)
    assert (got[("f09", "s1")]["span_start"], got[("f09", "s1")]["span_duration"]) == (1.4, 1.26)
    assert (got[("f03", "s0")]["span_start"], got[("f03", "s0")]["span_duration"]) == (0.2, 0.6)
    for key in (*EXPECTED_SINGLE_DIGIT, *EXPECTED_EXCLUDED):
        assert got[key]["span_start"] is None and got[key]["span_duration"] is None, key


# --------------------------------------------------------------------------- #
# TVSpeech and partial runs (dec. 2, 5)
# --------------------------------------------------------------------------- #
def test_tvspeech_spans_are_found_with_recover_spoken_spans(tmp_path):
    # WINC-18 (dec. 2): on tvspeech the spans are recover_spoken_spans' (number words): t1's
    # ร้อยยี่สิบบาท and t2's ยี่สิบห้า get the digit reading; t2's single digit ห้า stays ห้า;
    # an approximation (สามสี่) is not a span, so t3 is no_numbers and unchanged
    run, manifest = _build(tmp_path, TV_CLIPS, TV_PLAN)
    rows = _rows(w().export_winners(run, manifest, tmp_path / "tv.jsonl"))
    got = {r["clip_id"]: (r["status"], r["text"], [sp["span_id"] for sp in r["spans"]]) for r in rows}
    assert got == {
        "t1": ("clear", "ราคาหนึ่งสองศูนย์บาท", ["s0"]),
        "t2": ("clear", "มีห้าคนกับสองห้าคน", ["s0", "s1"]),
        "t3": ("no_numbers", "สามสี่คน", []),
        "t4": ("no_numbers", "ไม่มีเลข", []),
    }
    sp = _spans(rows)
    assert (sp[("t2", "s0")]["status"], sp[("t2", "s0")]["reading_text"]) == ("single_digit", "ห้า")
    assert all(r["dataset"] == TV for r in rows)


def test_a_partial_run_covers_only_the_clips_in_the_run_files(tmp_path):
    # WINC-19 (dec. 5): a run that selected 4 of 17 clips (n_selected < manifest count): only the
    # clips in the run files are written, in manifest order; the selected clip without numbers
    # (f11) and the unselected no_numbers clips are not written
    run, manifest = _build(tmp_path, MAIN_CLIPS, MAIN_PLAN, selected=["f14", "f11", "f03", "f09"])
    rows = _rows(w().export_winners(run, manifest, tmp_path / "partial.jsonl"))
    assert [r["clip_id"] for r in rows] == ["f09", "f03", "f14"]
    assert not any(r["status"] == "no_numbers" for r in rows)
    assert {r["clip_id"]: r["text"] for r in rows} == {k: EXPECTED_CLIPS[k][2] for k in ("f09", "f03", "f14")}


# --------------------------------------------------------------------------- #
# The manifest (dec. 1, 2, 6)
# --------------------------------------------------------------------------- #
def test_the_manifest_is_required(main_run, tmp_path):
    # WINC-20 (dec. 1): export_winners(run_dir, manifest, out, *, overwrite=False); the CLI
    # without --manifest exits with argparse's code 2 and writes nothing
    sig = inspect.signature(w().export_winners)
    assert list(sig.parameters)[:3] == ["run_dir", "manifest", "out"]
    ov = sig.parameters["overwrite"]
    assert ov.kind is inspect.Parameter.KEYWORD_ONLY and ov.default is False
    run, _ = main_run
    before = _snapshot(tmp_path)
    with pytest.raises(SystemExit) as e:
        w().main(["--run", str(run), "--out", str(tmp_path / "x.jsonl")])
    assert e.value.code == 2
    assert _snapshot(tmp_path) == before


def _edited_transcript(tmp_path, run, manifest):
    clips = [dict(c) for c in MAIN_CLIPS]
    clips[1]["transcript"] = "อายุ 30 ปี ครับ"
    other = tmp_path / "other.jsonl"
    _jsonl(other, clips)
    return other


def _clip_appended(tmp_path, run, manifest):
    other = tmp_path / "other.jsonl"
    _jsonl(other, [*MAIN_CLIPS, _clip("f99", FLEURS, "ไม่มีเลย", 1.0)])
    return other


def _no_sha_recorded(tmp_path, run, manifest):
    doc = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    doc["data_manifests"] = {}
    _write_json(run / "run_manifest.json", doc)
    return manifest


def _other_dataset(tmp_path, run, manifest):
    # the sha256 matches (recorded under the run's dataset), but the clips are of another dataset
    other = tmp_path / "other.jsonl"
    _jsonl(other, [{**c, "dataset": TV} for c in MAIN_CLIPS])
    doc = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
    doc["data_manifests"] = {FLEURS: {"path": str(other), "sha256": _sha(other)}}
    _write_json(run / "run_manifest.json", doc)
    return other


@pytest.mark.parametrize("case", [_edited_transcript, _clip_appended, _no_sha_recorded, _other_dataset],
                         ids=["transcript_edited", "clip_appended", "no_sha_recorded", "other_dataset"])
def test_a_manifest_that_is_not_the_runs_is_refused(main_run, tmp_path, case):
    # WINC-21 (dec. 1, 6): the manifest must be the run's: same dataset and sha256 equal to
    # run_manifest.json's record (as in resummarize); otherwise ValueError, nothing written
    run, manifest = main_run
    m = case(tmp_path, run, manifest)
    before = _snapshot(tmp_path)
    with pytest.raises(ValueError):
        w().export_winners(run, m, tmp_path / "winners.jsonl")
    assert _snapshot(tmp_path) == before


def _patch_scores(run):
    recs = _rows(run / "scores.jsonl")
    for r in recs:
        if (r["clip_id"], r["span_id"]) == ("f04", "s1"):
            r["span_text"] = "55"
    _jsonl(run / "scores.jsonl", recs)


def _patch_exclusions(run):
    items = _rows(run / "exclusions.jsonl")
    for x in items:
        if (x["clip_id"], x["span_id"]) == ("f14", "s0"):
            x["span_text"] = "8"
    _jsonl(run / "exclusions.jsonl", items)


@pytest.mark.parametrize("patch", [_patch_scores, _patch_exclusions], ids=["score_record", "exclusion_item"])
def test_a_span_text_that_differs_from_the_run_is_refused(main_run, tmp_path, patch):
    # WINC-22 (dec. 2): a span found in the manifest text whose text differs from its span_text
    # in the run files (a score record, or an exclusion item) is ValueError; nothing written
    run, manifest = main_run
    patch(run)
    before = _snapshot(tmp_path)
    with pytest.raises(ValueError):
        w().export_winners(run, manifest, tmp_path / "winners.jsonl")
    assert _snapshot(tmp_path) == before


# --------------------------------------------------------------------------- #
# Guards (dec. 6 = 0007 dec. 6) and the run folder
# --------------------------------------------------------------------------- #
def _in_run_file(tmp_path, run):
    return run / "winners.jsonl", False


def _run_dir_itself(tmp_path, run):
    return run, True


def _dotdot_onto_scores(tmp_path, run):
    (tmp_path / "other").mkdir()
    return tmp_path / "other" / ".." / "runs" / "run1" / "scores.jsonl", True


@pytest.mark.parametrize("case", [_in_run_file, _run_dir_itself, _dotdot_onto_scores],
                         ids=["file_in_run", "run_dir_itself", "dotdot_onto_scores"])
def test_out_in_the_run_folder_is_refused_and_nothing_is_written(main_run, tmp_path, case):
    # WINC-23 (dec. 6): an out equal to or inside run_dir (resolved) is ValueError before
    # anything is written, with overwrite or not
    run, manifest = main_run
    out, overwrite = case(tmp_path, run)
    before = _snapshot(tmp_path)
    with pytest.raises(ValueError):
        w().export_winners(run, manifest, out, overwrite=overwrite)
    assert _snapshot(tmp_path) == before


def test_an_existing_out_needs_overwrite(main_run, tmp_path):
    # WINC-24 (dec. 6): FileExistsError without overwrite (the file unchanged); replaced with it
    run, manifest = main_run
    out = tmp_path / "winners.jsonl"
    out.write_text("old\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        w().export_winners(run, manifest, out)
    assert out.read_text(encoding="utf-8") == "old\n"
    w().export_winners(run, manifest, out, overwrite=True)
    assert len(_rows(out)) == len(MAIN_CLIPS)


def _drop(doc, key):
    del doc[key]


def _null(doc, key):
    doc[key] = None


EPS_CASES = {
    "summary_eps_absent": ("summary.json", lambda s: _drop(s, "eps")),
    "summary_eps_dec_null": ("summary.json", lambda s: _null(s, "eps_dec")),
    "manifest_eps_absent": ("run_manifest.json", lambda m: _drop(m, "eps")),
    "manifest_eps_dec_absent": ("run_manifest.json", lambda m: _drop(m, "eps_dec")),
    "eps_mismatch": ("run_manifest.json", lambda m: m.__setitem__("eps", 0.02)),
    "eps_dec_mismatch": ("summary.json", lambda s: s.__setitem__("eps_dec", 0.75)),
}


@pytest.mark.parametrize("case", list(EPS_CASES), ids=list(EPS_CASES))
def test_missing_or_mismatched_eps_is_refused(main_run, tmp_path, case):
    # WINC-25 (dec. 6; 0007 dec. 2, 6): summary.json and run_manifest.json must both record eps
    # and eps_dec, non-null and equal; otherwise ValueError and nothing is written
    run, manifest = main_run
    name, change = EPS_CASES[case]
    doc = json.loads((run / name).read_text(encoding="utf-8"))
    change(doc)
    _write_json(run / name, doc)
    before = _snapshot(tmp_path)
    with pytest.raises(ValueError):
        w().export_winners(run, manifest, tmp_path / "winners.jsonl")
    assert _snapshot(tmp_path) == before


def test_the_run_folder_and_manifest_are_unchanged_and_the_output_is_stable(main_run, tmp_path):
    # WINC-26 (0007 dec. 1; 0008 dec. 7): read-only; run_dir and the manifest are byte-identical
    # after an export and an overwriting export, and the two outputs are identical
    run, manifest = main_run
    before, man_before = _snapshot(run), _sha(manifest)
    out = tmp_path / "winners.jsonl"
    w().export_winners(run, manifest, out)
    first = out.read_bytes()
    w().export_winners(run, manifest, out, overwrite=True)
    assert out.read_bytes() == first
    assert _snapshot(run) == before and _sha(manifest) == man_before


# --------------------------------------------------------------------------- #
# CLI and the printed summary (dec. 1, 4, 5)
# --------------------------------------------------------------------------- #
def test_cli_help():
    # WINC-27 (dec. 1): `python -m masked_asr_alignment.eval.winners --help` exits 0 and names
    # --run, --manifest, --out and --overwrite
    p = subprocess.run([sys.executable, "-m", "masked_asr_alignment.eval.winners", "--help"],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    for opt in ("--run", "--manifest", "--out", "--overwrite"):
        assert opt in p.stdout, opt


def test_cli_main_writes_the_same_file(main_run, tmp_path):
    # WINC-28 (dec. 1): main(argv) returns 0 and writes what export_winners writes; --overwrite
    run, manifest = main_run
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    assert w().main(["--run", str(run), "--manifest", str(manifest), "--out", str(a)]) == 0
    w().export_winners(run, manifest, b)
    assert a.read_bytes() == b.read_bytes()
    assert w().main(["--run", str(run), "--manifest", str(manifest), "--out", str(a), "--overwrite"]) == 0


def _printed(capsys, caplog, argv) -> str:
    """What main(argv) shows, whether by print (stdout or stderr) or by logging."""
    caplog.set_level(logging.INFO)
    assert w().main(argv) == 0
    cap = capsys.readouterr()
    return "\n".join([cap.out, cap.err, caplog.text])


def _has_count(text: str, status: str, n: int) -> bool:
    return re.search(rf"(?<![\w]){status}(?![\w])\W{{0,3}}{n}(?!\d)|(?<!\d){n}\W{{0,3}}{status}(?![\w])",
                     text) is not None


def test_printed_summary_counts_and_unclear_clips(main_run, tmp_path, capsys, caplog):
    # WINC-29 (dec. 4): after writing, the command shows the clip counts by status (clear 8,
    # unclear 7, no_numbers 2), each unclear clip on a line with its span ids and reasons ("tie"
    # for a tie), and the path to the file
    run, manifest = main_run
    out = tmp_path / "winners_by_clip.jsonl"
    text = _printed(capsys, caplog, ["--run", str(run), "--manifest", str(manifest), "--out", str(out)])
    for status, n in (("clear", 8), ("unclear", 7), ("no_numbers", 2)):
        assert _has_count(text, status, n), (status, n, text)
    unclear = {"f03": {"s0": "tie"}, "f08": {"s0": "tie"}, "f12": {"s0": "vocab_skip"},
               "f13": {"s0": "decoder_too_long"}, "f16": {"s0": "clip_error"},
               "f17": {"s0": "candidate_error"}, "f18": {"s0": "tie", "s1": "clip_error"}}
    lines = text.splitlines()
    for cid, spans in unclear.items():
        mine = [ln for ln in lines if re.search(rf"(?<!\w){cid}(?!\w)", ln)]
        assert mine, (cid, text)
        assert any(all(sid in ln and reason in ln for sid, reason in spans.items()) for ln in mine), (cid, mine)
    for cid in ("f09", "f04", "f11", "f14"):  # clear and no_numbers clips are not listed
        assert not re.search(rf"(?<!\w){cid}(?!\w)", text), cid
    assert str(out) in text or str(out.resolve()) in text


def test_printed_summary_lists_at_most_20_unclear_clips(tmp_path, capsys, caplog):
    # WINC-30 (dec. 4): with 25 unclear clips, exactly 20 are named; the counts are still full
    clips = [_clip(f"clipU{i:02d}", FLEURS, "อายุ 30 ปี", 2.0) for i in range(1, 26)]
    clips.append(_clip("clipC01", FLEURS, "ราว 80 คน", 1.0))
    plan = {(c["clip_id"], "s0"): ctc(-1.0, -0.875, [10, 40]) for c in clips[:25]}
    plan[("clipC01", "s0")] = ctc(-1.0, -0.5, [5, 25])
    run, manifest = _build(tmp_path, clips, plan)
    out = tmp_path / "w.jsonl"
    text = _printed(capsys, caplog, ["--run", str(run), "--manifest", str(manifest), "--out", str(out)])
    named = {cid for cid in (c["clip_id"] for c in clips[:25]) if cid in text}
    assert len(named) == 20, sorted(named)
    assert _has_count(text, "unclear", 25) and _has_count(text, "clear", 1), text


def test_printed_summary_says_when_the_run_is_partial(tmp_path, capsys, caplog):
    # WINC-31 (dec. 5): for a partial run the printed summary says so (the word "partial")
    run, manifest = _build(tmp_path, MAIN_CLIPS, MAIN_PLAN, selected=["f09", "f03"])
    text = _printed(capsys, caplog, ["--run", str(run), "--manifest", str(manifest), "--out",
                                     str(tmp_path / "p.jsonl")])
    assert "partial" in text.lower(), text


# --------------------------------------------------------------------------- #
# Lead clarifications after qa Phase A (0008, 2026-12-04)
# --------------------------------------------------------------------------- #
def test_a_single_digit_with_a_unit_or_decimal_uses_the_candidate_reading(tmp_path):
    # WINC-33 (cl. 1): the text takes the reading make_candidates builds for the span, with its
    # unit, as a scored target is written: "5 บาท" -> ห้าบาท, "2.4" -> สองจุดสี่, "05" -> ศูนย์ห้า;
    # every clip is clear
    run, manifest = _build(tmp_path, SD_CLIPS, {})
    rows = _rows(w().export_winners(run, manifest, tmp_path / "sd.jsonl"))
    got = {r["clip_id"]: (r["status"], r["text"], [(sp["status"], sp["span_text"], sp["reading_text"])
                                                    for sp in r["spans"]]) for r in rows}
    assert got == {cid: ("clear", text, [("single_digit", span_text, reading)])
                   for cid, (_, span_text, reading, text, _) in SINGLE_DIGIT_CASES.items()}


def test_single_digit_span_fields(rows, tmp_path):
    # WINC-34 (cl. 3): status single_digit; reading and reason null; reading_text the Thai
    # reading; latin_adjacent the detected value (True next to "iPhone"); score, timing and
    # variant fields, digit_leak and bpe_cross null
    sd_run, sd_manifest = _build(tmp_path / "sd", SD_CLIPS, {})
    sd_rows = _rows(w().export_winners(sd_run, sd_manifest, tmp_path / "sd.jsonl"))
    got = {**_spans(rows), **_spans(sd_rows)}
    cases = {key: (word, False) for key, (_, word) in EXPECTED_SINGLE_DIGIT.items()}
    cases.update({(cid, "s0"): (c[2], c[4]) for cid, c in SINGLE_DIGIT_CASES.items()})
    for key, (word, latin) in cases.items():
        sp = got[key]
        assert (sp["status"], sp["reading"], sp["reason"], sp["reading_text"]) == (
            "single_digit", None, None, word), key
        assert sp["latin_adjacent"] is latin, key
        for field in ("scorer", "delta", "threshold", "span_start", "span_duration", "digit_leak",
                      "bpe_cross", "variant_best", "best_variant", "best_variant_text"):
            assert sp[field] is None, (key, field)


def test_a_partial_run_writes_an_approximation_only_clip_as_no_numbers(tmp_path):
    # WINC-35 (cl. 2; dec. 5): "in the run files" = the clip id is in scores.jsonl or
    # exclusions.jsonl. Selected t3 has only an `approximation` item, so it is written as
    # no_numbers; selected t4 has no item and is not written
    run, manifest = _build(tmp_path, TV_CLIPS, TV_PLAN, selected=["t1", "t3", "t4"])
    rows = _rows(w().export_winners(run, manifest, tmp_path / "tvp.jsonl"))
    assert [(r["clip_id"], r["status"]) for r in rows] == [("t1", "clear"), ("t3", "no_numbers")]
    t3 = rows[1]
    assert (t3["text"], t3["source_text"], t3["spans"]) == ("สามสี่คน", "สามสี่คน", [])


def _drop_score_records(run):
    _jsonl(run / "scores.jsonl", [r for r in _rows(run / "scores.jsonl")
                                  if (r["clip_id"], r["span_id"]) != ("f04", "s1")])


def _drop_exclusion_item(run):
    _jsonl(run / "exclusions.jsonl", [x for x in _rows(run / "exclusions.jsonl")
                                      if (x["clip_id"], x["span_id"]) != ("f14", "s0")])


@pytest.mark.parametrize("patch", [_drop_score_records, _drop_exclusion_item],
                         ids=["scored_span_missing", "single_digit_item_missing"])
def test_a_span_missing_from_the_run_files_is_refused(main_run, tmp_path, patch):
    # WINC-36 (cl. 2; dec. 2): a span found in the manifest text that the run files lack (f04/s1
    # with no records while f04/s0 has them; f14/s0 with no single_digit item) is ValueError;
    # nothing written
    run, manifest = main_run
    patch(run)
    before = _snapshot(tmp_path)
    with pytest.raises(ValueError):
        w().export_winners(run, manifest, tmp_path / "winners.jsonl")
    assert _snapshot(tmp_path) == before


# --------------------------------------------------------------------------- #
# The recorded TVSpeech run (data)
# --------------------------------------------------------------------------- #
RUN_ID = "20261125-tvspeech-full-b69f3be"


@pytest.mark.data
def test_the_recorded_tvspeech_run(data_path, tmp_path):
    # WINC-32 (dec. 2-5; order of work step 3): on the recorded run with its manifest, output in
    # tmp_path: one line per manifest clip (the run selected all 570), in manifest order; the main
    # spans (winner or tie, not latin_adjacent) give summary.json's n_main 463, n_ties and
    # win_rate_cardinal 0.860 with ties counting half; 316 single_digit spans; no_numbers clips =
    # n_no_spans; unclear spans are the ties; each text is source_text with the readings put in;
    # durations from the manifest; the run folder is unchanged
    from masked_asr_alignment.numbers import prenormalize, recover_spoken_spans

    run = data_path / "runs" / RUN_ID
    manifest = data_path / "interim" / "manifests" / "tvspeech.jsonl"
    if not (run / "scores.jsonl").is_file() or not manifest.is_file():
        pytest.skip(f"{run} or {manifest} not present")
    before = _snapshot(run)
    rows = _rows(w().export_winners(run, manifest, tmp_path / "winners_by_clip.jsonl"))
    clips = _rows(manifest)
    doc = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    o, sel = doc["summary"]["overall"], doc["exclusions"]["clips"]
    assert sel["n_selected"] == sel["n_manifest"] == len(clips) == 570
    assert [r["clip_id"] for r in rows] == [c["clip_id"] for c in clips]
    spans = [sp for r in rows for sp in r["spans"]]
    main = [sp for sp in spans if sp["status"] in ("winner", "tie") and not sp["latin_adjacent"]]
    assert len(main) == o["n_main"] == 463
    n_card = sum(sp["reading"] == "cardinal" for sp in main)
    n_tie = sum(sp["status"] == "tie" for sp in main)
    assert n_tie == o["n_ties"]
    rate = (n_card + 0.5 * n_tie) / len(main)
    assert rate == pytest.approx(o["win_rate_cardinal"], abs=1e-12)
    assert round(rate, 3) == 0.860
    assert sum(sp["status"] in ("winner", "tie") for sp in spans) == o["n_spans"] == 470
    assert sum(sp["status"] == "single_digit" for sp in spans) == 316
    assert sum(r["status"] == "no_numbers" for r in rows) == sel["n_no_spans"]
    by_id = {c["clip_id"]: c for c in clips}
    for r in rows:
        c = by_id[r["clip_id"]]
        assert r["duration"] == round(c["duration_s"], 3), r["clip_id"]
        assert r["source_text"] == prenormalize(c["transcript"]), r["clip_id"]
        assert r["unclear_spans"] == [sp["span_id"] for sp in r["spans"] if sp["status"] == "tie"], r["clip_id"]
        found = recover_spoken_spans(r["source_text"])
        assert [s.text for s in found] == [sp["span_text"] for sp in r["spans"]], r["clip_id"]
        pieces, pos = [], 0
        for s, sp in zip(found, r["spans"]):
            pieces += [r["source_text"][pos:s.start], sp["reading_text"]]
            pos = s.end
        pieces.append(r["source_text"][pos:])
        assert r["text"] == "".join(pieces), r["clip_id"]
    assert _snapshot(run) == before
