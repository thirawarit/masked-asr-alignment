"""0007: the per-span winners file (`winners_by_span.jsonl`) from a finished run.

Spec: `docs/decisions/0007-winners-by-span-export.md` (Accepted 2026-12-03).

Public interface proposed by qa (catalog, "0007"):
- `masked_asr_alignment.eval.winners.export_winners(run_dir, out, *, overwrite=False) -> Path`
  reads `scores.jsonl`, `exclusions.jsonl`, `summary.json` and `run_manifest.json`
  from `run_dir`, writes one JSON line per span to `out` and returns the path written.
- `masked_asr_alignment.eval.winners.main(argv) -> int`, the CLI
  `python -m masked_asr_alignment.eval.winners --run R --out O [--overwrite]`.

Guards, as in `eval.resummarize`: ValueError for an `out` equal to or inside
`run_dir` (resolved) and for eps / eps_dec missing, null or different between
summary.json and run_manifest.json; FileExistsError for an existing `out`
without `overwrite`. Nothing is written when a guard refuses.

The fake runs are hand-written folders in `tmp_path`: records shaped like
`eval.run._record`, exclusion items shaped like `eval.run._Counts.add`. The run's
eps and eps_dec are 0.25 and 0.5 (exact in binary, so |Δ| == ε is exact, and
0.25 is not the code default `constants.EPS`). No model, no audio.

Reading of 0007 dec. 3 that these tests pin (open question to research-lead):
an "excluded span" is an exclusions.jsonl item with a span_id whose span has no
score record. Items that only flag a scored span (`latin_adjacent`, `bpe_cross`,
`tv_arabic_digits`, `variant_decoder_too_long`) add no row; each span is one row.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from _helpers import mod

EPS, EPS_DEC = 0.25, 0.5
DATASET = "tvspeech"

FIELDS = {
    "dataset", "clip_id", "span_id", "format", "span_text", "value",
    "status", "winner", "winner_text", "winner_reading", "digit_text", "cardinal_text",
    "scorer", "delta", "threshold",
    "latin_adjacent", "digit_leak", "bpe_cross", "multi_span",
    "variant_best", "best_variant", "best_variant_text",
    "reason",
}


def w():
    return mod("eval.winners")


# --------------------------------------------------------------------------- #
# The fake run
# --------------------------------------------------------------------------- #
def _cand(clip, sid, reading, main, *, fmt, span_text, value, prefix, form, suffix, span_score,
          dec_ce, dec_sent, bpe, scorer, latin, multi, span_bpe):
    text = prefix + form + suffix
    start = len(prefix)
    return {
        "dataset": DATASET, "clip_id": clip, "span_id": sid, "format": fmt,
        "reading": reading, "main": main, "span_text": span_text, "value": value,
        "text": text, "span_start": start, "span_end": start + len(form), "window": [3, 12],
        "sum_logprob": span_score * 9, "n_frames": 9, "n_blank": 4, "n_chars": len(form),
        "span_score": span_score, "per_char": span_score * 9 / len(form), "sentence_loss": 30.0,
        "scorer": scorer,
        "dec_span_ce": dec_ce, "dec_n_tokens": 3, "dec_mean_ce": None if dec_ce is None else dec_ce / 3,
        "dec_sentence_ce": dec_sent, "dec_prior_subtracted": 0.0,
        "bpe_cross": bpe, "span_bpe_cross": span_bpe,
        "digit_leak": scorer == "decoder", "digit_leak_p": 0.9 if scorer == "decoder" else 0.1,
        "latin_adjacent": latin, "multi_span": multi, "single_digit": False, "label": None,
        "tv_arabic_digits": False,
    }


def _span(clip, sid, *, fmt="plain", span_text, value, prefix, digit, cardinal, suffix="",
          d, c, scorer="ctc", d_ce=2.0, c_ce=2.0, d_sent=20.0, c_sent=20.0, d_bpe=False, c_bpe=False,
          latin=False, multi=False, variants=()):
    """The main digit and cardinal records of one span, then its variant records.

    `d`, `c`: CTC span scores; `variants`: (reading, form, span_score)."""
    common = dict(fmt=fmt, span_text=span_text, value=value, prefix=prefix, suffix=suffix, scorer=scorer,
                  latin=latin, multi=multi, span_bpe=d_bpe or c_bpe)
    out = [
        _cand(clip, sid, "digit", True, form=digit, span_score=d, dec_ce=d_ce, dec_sent=d_sent, bpe=d_bpe,
              **common),
        _cand(clip, sid, "cardinal", True, form=cardinal, span_score=c, dec_ce=c_ce, dec_sent=c_sent, bpe=c_bpe,
              **common),
    ]
    for reading, form, score in variants:
        out.append(_cand(clip, sid, reading, False, form=form, span_score=score, dec_ce=c_ce, dec_sent=c_sent,
                         bpe=False, **common))
    return out


# (clip, span) -> (status, winner, scorer, delta, threshold), in record order (not sorted)
EXPECTED = {
    ("c9", "s0"): ("winner", "cardinal", "ctc", 0.5, EPS),       # A: Δ = -0.5 - (-1.0)
    ("c9", "s1"): ("winner", "digit", "ctc", -0.75, EPS),        # B
    ("c3", "s0"): ("tie", None, "ctc", 0.125, EPS),              # C: |Δ| < ε
    ("c4", "s0"): ("winner", "cardinal", "ctc", 0.25, EPS),      # D: Δ == +ε, strict tie rule -> winner
    ("c4", "s1"): ("winner", "digit", "ctc", -0.25, EPS),        # E: Δ == -ε
    ("c7", "s0"): ("winner", "cardinal", "decoder", 2.0, EPS_DEC),   # F: digit_leak, CTC says digit
    ("c7", "s1"): ("winner", "digit", "decoder", -0.5, EPS_DEC),     # G: ΔDEC == -ε_dec
    ("c8", "s0"): ("tie", None, "decoder", 0.25, EPS_DEC),           # H: |ΔDEC| < ε_dec, CTC is clear
    ("c2", "s0"): ("winner", "cardinal", "decoder", 3.0, EPS_DEC),   # I: bpe_cross, sentence CE
    ("c5", "s0"): ("winner", "digit", "ctc", -0.75, EPS),        # J: latin_adjacent
    ("c6", "s0"): ("winner", "cardinal", "ctc", 0.5, EPS),       # K: variant_best
}

# (clip, span) -> reason, in exclusions.jsonl order
EXPECTED_EXCLUDED = {
    ("c12", "s0"): "vocab_skip",
    ("c10", "s1"): "single_digit",
    ("c1", "s0"): "single_digit",
}

FORMS = {  # (clip, span) -> (digit form, cardinal form), for the text checks
    ("c9", "s0"): ("120", "หนึ่งร้อยยี่สิบ"),
    ("c9", "s1"): ("10:30", "สิบนาฬิกาสามสิบนาที"),
    ("c5", "s0"): ("15", "สิบห้า"),
    ("c6", "s0"): ("10:00", "สิบโมง"),
}


def _records() -> list[dict]:
    r: list[dict] = []
    r += _span("c9", "s0", fmt="price", span_text="ร้อยยี่สิบ", value="120", prefix="ราคา ",
               digit="120", cardinal="หนึ่งร้อยยี่สิบ", suffix=" บาท", d=-1.0, c=-0.5, multi=True,
               variants=[("cardinal_nalika", "ร้อยยี่สิบ", -0.625)])  # a variant that beats nothing
    r += _span("c9", "s1", fmt="time", span_text="สิบโมงครึ่ง", value="10:30", prefix="ราคา 120 บาท เวลา ",
               digit="10:30", cardinal="สิบนาฬิกาสามสิบนาที", suffix=" น.", d=-0.25, c=-1.0, multi=True)
    r += _span("c3", "s0", span_text="สามสิบ", value="30", prefix="อายุ ", digit="30", cardinal="สามสิบ",
               suffix=" ปี", d=-1.0, c=-0.875)
    r += _span("c4", "s0", span_text="สี่สิบ", value="40", prefix="ได้ ", digit="40", cardinal="สี่สิบ",
               d=-1.0, c=-0.75, multi=True)
    r += _span("c4", "s1", span_text="ห้าสิบ", value="50", prefix="ได้ 40 และ ", digit="50", cardinal="ห้าสิบ",
               d=-0.5, c=-0.75, multi=True)
    r += _span("c7", "s0", span_text="หกสิบ", value="60", prefix="มี ", digit="60", cardinal="หกสิบ",
               d=-0.25, c=-1.0, scorer="decoder", d_ce=3.0, c_ce=1.0, d_sent=10.0, c_sent=12.0, multi=True)
    r += _span("c7", "s1", span_text="เจ็ดสิบ", value="70", prefix="มี 60 กับ ", digit="70", cardinal="เจ็ดสิบ",
               d=-1.0, c=-0.25, scorer="decoder", d_ce=1.0, c_ce=1.5, d_sent=12.0, c_sent=10.0, multi=True)
    r += _span("c8", "s0", span_text="แปดสิบ", value="80", prefix="ราว ", digit="80", cardinal="แปดสิบ",
               d=-1.0, c=-0.25, scorer="decoder", d_ce=1.25, c_ce=1.0)
    r += _span("c2", "s0", span_text="เก้าสิบ", value="90", prefix="ได้", digit="90", cardinal="เก้าสิบ",
               suffix="คะแนน", d=-0.25, c=-1.0, scorer="decoder", d_ce=1.0, c_ce=4.0, d_sent=10.0, c_sent=7.0,
               d_bpe=False, c_bpe=True)  # only the cardinal record crosses; the span is bpe_cross (0002 cl. 16)
    r += _span("c5", "s0", span_text="สิบห้า", value="15", prefix="รุ่น iPhone ", digit="15", cardinal="สิบห้า",
               d=-0.25, c=-1.0, latin=True)
    r += _span("c6", "s0", fmt="time", span_text="สิบโมงเช้า", value="10:00", prefix="นัด ", digit="10:00",
               cardinal="สิบโมง", suffix=" เช้า", d=-1.0, c=-0.5,
               variants=[("cardinal_nalika", "สิบนาฬิกา", -0.125)])  # beats the better main by 0.375 > ε
    return r


def _exclusions() -> list[dict]:
    return [
        {"reason": "approximation", "clip_id": "c9", "span_id": None, "format": "n/a", "text": "ประมาณร้อย"},
        {"reason": "vocab_skip", "clip_id": "c12", "span_id": "s0", "format": "price", "span_text": "๕๐ บาท",
         "error": "s0/digit: symbol not in vocabulary"},
        {"reason": "latin_adjacent", "clip_id": "c5", "span_id": "s0", "format": "plain", "span_text": "สิบห้า"},
        {"reason": "bpe_cross", "clip_id": "c2", "span_id": "s0", "format": "plain", "span_text": "เก้าสิบ"},
        {"reason": "single_digit", "clip_id": "c10", "span_id": "s1", "format": "plain", "span_text": "ห้า"},
        {"reason": "variant_decoder_too_long", "clip_id": "c6", "span_id": "s0", "format": "time",
         "reading": "cardinal_nalika", "error": "cardinal_nalika: 449 decoder tokens > 448"},
        {"reason": "tv_arabic_digits", "clip_id": "c3", "span_id": "s0", "format": "plain", "span_text": "สามสิบ"},
        {"reason": "single_digit", "clip_id": "c1", "span_id": "s0", "format": "plain", "span_text": "สอง"},
    ]


def _summary() -> dict:
    return {"dataset": DATASET, "n_results": len(EXPECTED), "eps": EPS, "eps_dec": EPS_DEC,
            "n_resamples": 50, "seed": 7, "leak_threshold": 0.5, "git_commit": "abc1234", "summary": {}}


def _manifest() -> dict:
    return {"git_commit": "abc1234", "model_revisions": {}, "eps": EPS, "eps_dec": EPS_DEC, "leak_threshold": 0.5,
            "dropped_clip_ids": [], "data_manifests": {}, "dataset": DATASET, "n_resamples": 50,
            "bootstrap_seed": 7}


def _write_json(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _make_run(root: Path, summary: dict | None = None, manifest: dict | None = None) -> Path:
    run = root / "runs" / "run1"
    run.mkdir(parents=True)
    (run / "scores.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in _records()), encoding="utf-8")
    (run / "exclusions.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in _exclusions()), encoding="utf-8")
    _write_json(run / "summary.json", _summary() if summary is None else summary)
    _write_json(run / "run_manifest.json", _manifest() if manifest is None else manifest)
    return run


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
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture
def run(tmp_path):
    return _make_run(tmp_path)


@pytest.fixture
def rows(run, tmp_path):
    return _rows(w().export_winners(run, tmp_path / "winners.jsonl"))


def _by_key(rows: list[dict]) -> dict[tuple[str, str], dict]:
    return {(r["clip_id"], r["span_id"]): r for r in rows}


# --------------------------------------------------------------------------- #
# Rows
# --------------------------------------------------------------------------- #
def test_one_row_per_span_with_the_0007_fields(run, tmp_path):
    # WIN-01 (dec. 1, 3, 6): the return value is the file written; one line per span, each
    # with every 0007 field; no `<out>.tmp` is left behind
    out = tmp_path / "winners.jsonl"
    ret = w().export_winners(run, out)
    assert Path(ret).resolve() == out.resolve()
    rows = _rows(out)
    for r in rows:
        assert FIELDS <= set(r), sorted(FIELDS - set(r))
    keys = [(r["clip_id"], r["span_id"]) for r in rows]
    assert len(keys) == len(set(keys)), "a span appears twice"
    assert len(rows) == len(EXPECTED) + len(EXPECTED_EXCLUDED)
    assert not out.with_name(out.name + ".tmp").exists()


def test_scored_spans_in_record_order_then_excluded_spans(rows):
    # WIN-02 (dec. 3): scored spans in record order (not sorted), then the excluded spans
    # in exclusions.jsonl order
    assert [(r["clip_id"], r["span_id"]) for r in rows] == [*EXPECTED, *EXPECTED_EXCLUDED]


def test_status_winner_scorer_delta_and_threshold(rows, run):
    # WIN-03 (dec. 2, 3): the winner is metrics.winner with the run's eps (0.25, not the code
    # default) and eps_dec; delta is Δ or ΔDEC signed as in metrics; reason is null when scored
    from masked_asr_alignment.eval import metrics
    from masked_asr_alignment.eval.run_io import read_score_records, span_results_from_records

    got = _by_key(rows)
    for key, (status, winner, scorer, delta, threshold) in EXPECTED.items():
        r = got[key]
        assert (r["status"], r["winner"], r["scorer"]) == (status, winner, scorer), key
        assert r["delta"] == pytest.approx(delta, abs=1e-12), key
        assert r["threshold"] == threshold, key
        assert r["reason"] is None, key
    for res in span_results_from_records(read_score_records(run / "scores.jsonl")):
        m = metrics.winner(res, EPS, EPS_DEC)
        r = got[(res.clip_id, res.span_id)]
        assert (r["status"], r["winner"]) == (("tie", None) if m == "tie" else ("winner", m)), res.span_id


@pytest.mark.parametrize("key, delta", [(("c4", "s0"), 0.25), (("c4", "s1"), -0.25)], ids=["plus_eps", "minus_eps"])
def test_ctc_delta_exactly_eps_is_a_winner_not_a_tie(rows, key, delta):
    # WIN-04 (dec. 2: a tie is |Δ| < ε, strictly; metrics.span_winner)
    from masked_asr_alignment.eval.metrics import span_winner

    expected = "cardinal" if delta > 0 else "digit"
    assert span_winner(delta, EPS) == expected  # the oracle itself
    r = _by_key(rows)[key]
    assert r["delta"] == delta
    assert (r["status"], r["winner"]) == ("winner", expected)


def test_a_tie_keeps_both_texts_and_has_no_winner_text(rows):
    # WIN-05 (dec. 3, 4: "Keep, and mark it"): a CTC tie and a decoder tie stay in the file
    got = _by_key(rows)
    for key in (("c3", "s0"), ("c8", "s0")):
        r = got[key]
        assert r["status"] == "tie"
        assert r["winner"] is None and r["winner_text"] is None and r["winner_reading"] is None, key
        assert r["digit_text"] and r["cardinal_text"], key
        assert r["delta"] is not None and r["threshold"] is not None, key
    # c8/s0 is clear under CTC (Δ = 0.75); only the decoder decides it
    assert got[("c8", "s0")]["scorer"] == "decoder"


@pytest.mark.parametrize(
    "key, expected, delta",
    [(("c7", "s0"), "cardinal", 2.0), (("c7", "s1"), "digit", -0.5)],
    ids=["decoder_against_ctc", "minus_eps_dec"],
)
def test_digit_leak_spans_are_decided_by_the_decoder_with_eps_dec(rows, key, expected, delta):
    # WIN-06 (dec. 2; 0002 change 1): a digit_leak span uses ΔDEC = CE(digit) - CE(cardinal)
    # on the span CE and ε_dec, strictly. In both cases the CTC Δ and the sentence CE point
    # the other way, and |ΔDEC| == ε_dec in the second.
    r = _by_key(rows)[key]
    assert (r["scorer"], r["digit_leak"]) == ("decoder", True)
    assert (r["status"], r["winner"]) == ("winner", expected)
    assert r["delta"] == delta
    assert r["threshold"] == EPS_DEC


def test_a_bpe_cross_span_is_decided_by_the_sentence_ce(rows):
    # WIN-07 (dec. 2, 3; 0002 change 4, cl. 16): c2/s0 is decoder-decided and only its cardinal
    # record crosses; ΔDEC is the sentence CE difference 10 - 7 = +3 (the span CE says digit)
    r = _by_key(rows)[("c2", "s0")]
    assert r["bpe_cross"] is True
    assert (r["status"], r["winner"], r["scorer"]) == ("winner", "cardinal", "decoder")
    assert r["delta"] == 3.0
    assert r["winner_reading"] == "เก้าสิบ"


def test_winner_text_and_reading_come_from_the_winning_record(rows):
    # WIN-08 (dec. 3): winner_text is the winning main record's `text`; winner_reading is
    # winner_text[span_start:span_end] with that record's own offsets; digit_text and
    # cardinal_text are both main transcripts; the identity fields are the records'
    recs = {(r["clip_id"], r["span_id"], r["reading"]): r for r in _records() if r["main"]}
    got = _by_key(rows)
    for key, (status, winner, *_rest) in EXPECTED.items():
        r = got[key]
        d, c = recs[(*key, "digit")], recs[(*key, "cardinal")]
        assert (r["digit_text"], r["cardinal_text"]) == (d["text"], c["text"]), key
        assert (r["dataset"], r["format"], r["span_text"], r["value"]) == (
            DATASET, d["format"], d["span_text"], d["value"]), key
        if status == "winner":
            win = d if winner == "digit" else c
            assert r["winner_text"] == win["text"], key
            assert r["winner_reading"] == win["text"][win["span_start"]:win["span_end"]], key
    for key, (digit_form, cardinal_form) in FORMS.items():
        r = got[key]
        assert r["winner_reading"] == (digit_form if r["winner"] == "digit" else cardinal_form), key
        assert r["winner_reading"] != r["span_text"], key  # not the transcript's own span text


def test_flags_and_latin_adjacent_spans_are_kept_and_flagged(rows):
    # WIN-09 (dec. 3, 4): latin_adjacent spans are scored, so they are rows with a winner
    # and the flag; digit_leak, bpe_cross (span level) and multi_span come from the records
    got = _by_key(rows)
    latin = got[("c5", "s0")]
    assert latin["latin_adjacent"] is True
    assert (latin["status"], latin["winner"], latin["winner_reading"]) == ("winner", "digit", "15")
    flags = {k: (r["latin_adjacent"], r["digit_leak"], r["bpe_cross"], r["multi_span"])
             for k, r in got.items() if k in EXPECTED}
    assert flags == {
        ("c9", "s0"): (False, False, False, True),
        ("c9", "s1"): (False, False, False, True),
        ("c3", "s0"): (False, False, False, False),
        ("c4", "s0"): (False, False, False, True),
        ("c4", "s1"): (False, False, False, True),
        ("c7", "s0"): (False, True, False, True),
        ("c7", "s1"): (False, True, False, True),
        ("c8", "s0"): (False, True, False, False),
        ("c2", "s0"): (False, True, True, False),
        ("c5", "s0"): (True, False, False, False),
        ("c6", "s0"): (False, False, False, False),
    }


def test_variant_best_is_noted_and_the_text_stays_the_main_winner(rows, run):
    # WIN-10 (dec. 3, 5: "Main winner"): c6/s0's variant beats both main readings by more than
    # ε, so the row notes it, but the winner and its text are the main cardinal's. c9/s0's
    # variant beats nothing. The flagged spans are those of variants.variant_best_spans.
    from masked_asr_alignment.eval.run_io import read_score_records
    from masked_asr_alignment.eval.variants import variant_best_spans

    got = _by_key(rows)
    r = got[("c6", "s0")]
    assert r["variant_best"] is True
    assert r["best_variant"] == "cardinal_nalika"
    assert r["best_variant_text"] == "นัด สิบนาฬิกา เช้า"
    assert (r["winner"], r["winner_text"], r["winner_reading"]) == ("cardinal", "นัด สิบโมง เช้า", "สิบโมง")
    flagged = {k for k in EXPECTED if got[k]["variant_best"]}
    assert flagged == set(variant_best_spans(read_score_records(run / "scores.jsonl"), EPS, EPS_DEC))
    for k in EXPECTED:
        if k != ("c6", "s0"):
            assert got[k]["variant_best"] is False, k
            assert got[k]["best_variant"] is None and got[k]["best_variant_text"] is None, k


def test_excluded_spans_carry_the_reason_and_no_texts(rows):
    # WIN-11 (dec. 3, 4): excluded spans are rows with status "excluded" and the reason; the
    # texts and the winner are null. An item without a span_id (approximation) is no row,
    # and items that only flag a scored span add no row (see the module docstring).
    excl = {x["clip_id"] + "/" + x["span_id"]: x for x in _exclusions() if x["span_id"]}
    got = [r for r in rows if r["status"] == "excluded"]
    assert [(r["clip_id"], r["span_id"], r["reason"]) for r in got] == [
        (*k, reason) for k, reason in EXPECTED_EXCLUDED.items()]
    for r in got:
        x = excl[r["clip_id"] + "/" + r["span_id"]]
        assert (r["dataset"], r["format"], r["span_text"]) == (DATASET, x["format"], x["span_text"])
        for field in ("winner", "winner_text", "winner_reading", "digit_text", "cardinal_text", "delta"):
            assert r[field] is None, (r["clip_id"], field)
    assert all(r["reason"] is None for r in rows if r["status"] != "excluded")
    assert not any(r["span_id"] is None for r in rows)


# --------------------------------------------------------------------------- #
# Guards (dec. 6) and the run folder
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
def test_out_in_the_run_folder_is_refused_and_nothing_is_written(tmp_path, run, case):
    # WIN-12 (dec. 6): an --out equal to or inside run_dir (resolved) is ValueError, before
    # anything is written, with overwrite or not
    out, overwrite = case(tmp_path, run)
    before = _snapshot(tmp_path)
    with pytest.raises(ValueError):
        w().export_winners(run, out, overwrite=overwrite)
    assert _snapshot(tmp_path) == before


def test_an_existing_out_needs_overwrite(tmp_path, run):
    # WIN-13 (dec. 6): FileExistsError without overwrite (the file is unchanged), as in
    # resummarize; with overwrite the file is replaced
    out = tmp_path / "winners.jsonl"
    out.write_text("old\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        w().export_winners(run, out)
    assert out.read_text(encoding="utf-8") == "old\n"
    w().export_winners(run, out, overwrite=True)
    assert len(_rows(out)) == len(EXPECTED) + len(EXPECTED_EXCLUDED)


def _drop(doc, key):
    del doc[key]


def _null(doc, key):
    doc[key] = None


EPS_CASES = {
    "summary_eps_absent": ("summary", lambda s: _drop(s, "eps")),
    "summary_eps_dec_null": ("summary", lambda s: _null(s, "eps_dec")),
    "manifest_eps_absent": ("manifest", lambda m: _drop(m, "eps")),
    "manifest_eps_dec_absent": ("manifest", lambda m: _drop(m, "eps_dec")),
    "eps_mismatch": ("manifest", lambda m: m.__setitem__("eps", 0.02)),
    "eps_dec_mismatch": ("summary", lambda s: s.__setitem__("eps_dec", 0.75)),
}


@pytest.mark.parametrize("case", list(EPS_CASES), ids=list(EPS_CASES))
def test_missing_or_mismatched_eps_is_refused(tmp_path, case):
    # WIN-14 (dec. 2, 6): summary.json and run_manifest.json must both record eps and eps_dec,
    # non-null and equal; otherwise ValueError and nothing is written
    which, change = EPS_CASES[case]
    summary, manifest = _summary(), _manifest()
    change(summary if which == "summary" else manifest)
    run = _make_run(tmp_path, summary, manifest)
    out = tmp_path / "winners.jsonl"
    before = _snapshot(tmp_path)
    with pytest.raises(ValueError):
        w().export_winners(run, out)
    assert _snapshot(tmp_path) == before


def test_the_run_folder_is_byte_identical_after_an_export(tmp_path, run):
    # WIN-15 (dec. 1): read-only; the run folder is unchanged after an export and an
    # overwriting export, and the two outputs are identical
    before = _snapshot(run)
    out = tmp_path / "winners.jsonl"
    w().export_winners(run, out)
    first = out.read_bytes()
    w().export_winners(run, out, overwrite=True)
    assert out.read_bytes() == first
    assert _snapshot(run) == before


# --------------------------------------------------------------------------- #
# CLI (dec. 1)
# --------------------------------------------------------------------------- #
def test_cli_help():
    # WIN-16: `python -m masked_asr_alignment.eval.winners --help` exits 0 and names the options
    p = subprocess.run([sys.executable, "-m", "masked_asr_alignment.eval.winners", "--help"],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    for opt in ("--run", "--out", "--overwrite"):
        assert opt in p.stdout, opt


def test_cli_main_writes_the_same_file(tmp_path, run):
    # WIN-17: main(argv) returns 0 and writes what export_winners writes; --overwrite is passed on
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    assert w().main(["--run", str(run), "--out", str(a)]) == 0
    w().export_winners(run, b)
    assert a.read_bytes() == b.read_bytes()
    assert w().main(["--run", str(run), "--out", str(a), "--overwrite"]) == 0


# --------------------------------------------------------------------------- #
# The recorded TVSpeech run (data)
# --------------------------------------------------------------------------- #
RUN_ID = "20261125-tvspeech-full-b69f3be"


@pytest.mark.data
def test_the_recorded_tvspeech_run(data_path, tmp_path):
    # WIN-18 (dec. 2, 4; 0007 order of work step 3): on the recorded run, the main spans
    # (scored, not latin_adjacent) give summary.json's overall n_main 463, n_ties and
    # win_rate_cardinal 0.860 with ties counting half; the latin_adjacent rows are its
    # n_latin_adjacent; the excluded rows are the 316 single_digit spans; the folder is unchanged
    run = data_path / "runs" / RUN_ID
    if not (run / "scores.jsonl").is_file():
        pytest.skip(f"{run} not present")
    before = _snapshot(run)
    rows = _rows(w().export_winners(run, tmp_path / "winners_by_span.jsonl"))
    o = json.loads((run / "summary.json").read_text(encoding="utf-8"))["summary"]["overall"]
    scored = [r for r in rows if r["status"] != "excluded"]
    main = [r for r in scored if not r["latin_adjacent"]]
    assert len(scored) == o["n_spans"] == 470
    assert len(main) == o["n_main"] == 463
    assert sum(r["latin_adjacent"] for r in scored) == o["n_latin_adjacent"] == 7
    n_card = sum(r["winner"] == "cardinal" for r in main)
    n_tie = sum(r["status"] == "tie" for r in main)
    assert n_tie == o["n_ties"]
    rate = (n_card + 0.5 * n_tie) / len(main)
    assert rate == pytest.approx(o["win_rate_cardinal"], abs=1e-12)
    assert round(rate, 3) == 0.860
    assert sum(r["scorer"] == "decoder" for r in main) == o["n_decoder_decided"]
    excluded = [r for r in rows if r["status"] == "excluded"]
    assert len(excluded) == 316 and {r["reason"] for r in excluded} == {"single_digit"}
    for r in scored:
        if r["status"] == "winner":
            assert r["winner_text"] == r[f"{r['winner']}_text"], (r["clip_id"], r["span_id"])
            assert r["winner_reading"] and r["winner_reading"] in r["winner_text"], (r["clip_id"], r["span_id"])
    assert _snapshot(run) == before
