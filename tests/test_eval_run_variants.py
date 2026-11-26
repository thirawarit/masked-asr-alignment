"""The `variant_best` flag in the run files (0005 §3.2), with the fake model of test_eval_run.py.

Proposed interface (docs/quality/catalog.md, "0005 §3"):
- summary.json adds a top-level "variant_best": `eval.variants.summarize_variant_best`
  over the run's own score records with the run's eps and eps_dec; None when the
  run scored no span. `summary` (the main table) and `group_ci` are unchanged.
- RunOutcome adds `variant_best: dict | None = None`, equal to summary.json's.

How the fake decides here (see test_eval_run.py): CTC emissions are uniform, so
every candidate has the same span score and no variant beats a main reading on a
CTC-decided span. On a "leak" clip the decoder decides, and its span CE is the
number of characters of the span reading, so the shortest reading wins.
Readings (real `numbers.candidates`, characters in the span):
- "08:30 น.": digit ศูนย์แปดจุดสามศูนย์นาฬิกา 25, cardinal แปดนาฬิกาสามสิบนาที 19,
  cardinal_mong แปดโมงสามสิบนาที 16 (19 - 16 = 3 > 0.5: flagged), cardinal_jud 20;
- "06.30 น." after a Latin word: digit 24, cardinal 18, cardinal_mong 15 (flagged,
  latin_adjacent), cardinal_jud 19;
- "02-123-4567": digit 31, cardinal 48, digit_o 28 (31 - 28 = 3: flagged), cardinal_o 45.
No token crosses a span edge in the fake (one token per character).
"""

from __future__ import annotations

import json

import pytest

from _helpers import mod
from test_eval_run import Fake

TEXTS = {
    "f_leak_time": "รถออกเวลา 08:30 น. ทุกวัน",       # time, decoder: cardinal_mong best -> flagged
    "f_time": "รถออกเวลา 08:30 น. ทุกวัน",            # time, CTC (uniform): nothing beats anything
    "f_leak_phone": "โทร 02-123-4567 ด่วน",           # phone, decoder: digit_o best -> flagged
    "f_leak_latin": "แข่ง GP 06.30 น. ทุกวัน",          # time, latin_adjacent, decoder: flagged (separate)
    "f_room": "ห้องหมายเลข 20 อยู่ที่ชั้นสาม",            # plain, CTC, no variants
    "f_leak_year": "ในปี 2567 มีการเลือกตั้งทั่วประเทศ",   # date, decoder, no variants
}

EXPECTED = {
    # row: (n_main, n_variant_best, share, spans, n_latin, n_vb_latin, latin share, latin spans)
    "time": (2, 1, 0.5, {("f_leak_time", "s0")}, 1, 1, 1.0, {("f_leak_latin", "s0")}),
    "phone": (1, 1, 1.0, {("f_leak_phone", "s0")}, 0, 0, None, set()),
    "date": (1, 0, 0.0, set(), 0, 0, None, set()),
    "plain": (1, 0, 0.0, set(), 0, 0, None, set()),
    "overall": (5, 2, 0.4, {("f_leak_time", "s0"), ("f_leak_phone", "s0")}, 1, 1, 1.0, {("f_leak_latin", "s0")}),
}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return Fake(tmp_path, monkeypatch)


def _json(x):
    return json.loads(json.dumps(x))


def _doc(out):
    return json.loads(out.files["summary"].read_text(encoding="utf-8"))


def _run(fake):
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", TEXTS)
    return man, fake.run(man, "out_var")


def test_fixture_spans_are_what_the_test_assumes(fake):
    # RVAR-00 (guard; passes now): the spans and scorers the expected table is built on
    _, out = _run(fake)
    got = {(r.clip_id, r.span_id): (r.format, r.scorer, r.latin_adjacent) for r in out.results}
    assert got == {
        ("f_leak_time", "s0"): ("time", "decoder", False),
        ("f_time", "s0"): ("time", "ctc", False),
        ("f_leak_phone", "s0"): ("phone", "decoder", False),
        ("f_leak_latin", "s0"): ("time", "decoder", True),
        ("f_room", "s0"): ("plain", "ctc", False),
        ("f_leak_year", "s0"): ("date", "decoder", False),
    }
    recs = mod("eval.run_io").read_score_records(out.files["scores"])
    variants = {(r["clip_id"], r["reading"]) for r in recs if not r["main"]}
    assert ("f_leak_time", "cardinal_mong") in variants and ("f_leak_phone", "digit_o") in variants
    assert not any(r["bpe_cross"] for r in recs)


def test_summary_json_records_the_variant_best_counts(fake):
    # RVAR-01 (0005 §3.2): summary.json "variant_best" is summarize_variant_best over the
    # run's scores.jsonl with the run's eps and eps_dec; RunOutcome.variant_best is the same
    _, out = _run(fake)
    doc = _doc(out)
    recs = mod("eval.run_io").read_score_records(out.files["scores"])
    want = _json(mod("eval.variants").summarize_variant_best(recs, doc["eps"], doc["eps_dec"]))
    assert doc["variant_best"] == want
    assert _json(out.variant_best) == want


@pytest.mark.parametrize("row", list(EXPECTED))
def test_summary_json_variant_best_counts_per_format(fake, row):
    # RVAR-02 (0005 §3.2): hand-computed from the fake's readings (module docstring);
    # latin_adjacent counted separately
    _, out = _run(fake)
    vb = _doc(out)["variant_best"]
    assert set(vb) == set(EXPECTED)
    n, k, share, spans, nl, kl, share_l, spans_l = EXPECTED[row]
    r = vb[row]
    assert (r["n_main"], r["n_variant_best"], r["n_latin_adjacent"], r["n_variant_best_latin_adjacent"]) == (
        n, k, nl, kl)
    assert r["variant_best_share"] == (None if share is None else pytest.approx(share))
    assert r["variant_best_share_latin_adjacent"] == (None if share_l is None else pytest.approx(share_l))
    assert {tuple(x) for x in r["variant_best_spans"]} == spans
    assert {tuple(x) for x in r["variant_best_latin_adjacent_spans"]} == spans_l


def test_the_flag_leaves_the_main_table_and_the_group_cis_as_they_were(fake):
    # RVAR-03 (0005 §3.2: the flag changes no main figure or CI): on a run with flagged
    # spans, summary.json "summary" is still the reported summarize output and "group_ci"
    # still group_cis over the results; neither has a variant key; the flag is its own
    # section
    man, out = _run(fake)
    doc = _doc(out)
    c, metrics = mod("constants"), mod("eval.metrics")
    assert doc["variant_best"]["overall"]["n_variant_best"] == 2
    assert out.summary == metrics.summarize(out.results, c.EPS, c.EPS_DEC, n_resamples=50, seed=c.BOOTSTRAP_SEED)
    assert doc["summary"] == _json(out.reported_summary)
    groups = mod("eval.groups").group_keys(mod("data.manifest").read_manifest(man))
    want_g = metrics.group_cis(out.results, groups, c.EPS, c.EPS_DEC, n_resamples=50, seed=c.BOOTSTRAP_SEED)
    assert doc["group_ci"] == _json(want_g)
    for section in ("summary", "group_ci"):
        for row in doc[section].values():
            assert not [k for k in row if "variant" in k], section


def test_variants_over_the_decoder_limit_are_skipped_and_counted_on_decoder_spans(fake):
    # RVAR-05 (0005 §6.2; RUND-10 setup): with "โ" = 40 tokens and a 44-token limit, only
    # the โมง variant of "10:00 น." is over the limit and has no decoder score. On the
    # leak clip (decoder-decided) it is skipped and counted; on the clean clip
    # (CTC-decided) it is compared by CTC and not counted. The driver's
    # n_variant_decoder_too_long is 2, variant_best's skip count 1 (time and overall)
    fake.heavy = {"โ": 40}
    fake.max_tokens = 4 + 40
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", {
        "p_leak_t10": "เวลา 10:00 น.", "p_t10": "เวลา 10:00 น.", "p_room": TEXTS["f_room"]})
    out = fake.run(man, "out_long")
    assert out.exclusions["n_variant_decoder_too_long"] == 2
    scorers = {r.clip_id: r.scorer for r in out.results}
    assert scorers == {"p_leak_t10": "decoder", "p_t10": "ctc", "p_room": "ctc"}
    vb = _doc(out)["variant_best"]
    assert vb["time"]["n_variants_skipped_no_decoder"] == 1
    assert vb["overall"]["n_variants_skipped_no_decoder"] == 1
    assert vb["plain"]["n_variants_skipped_no_decoder"] == 0
    recs = mod("eval.run_io").read_score_records(out.files["scores"])
    comps = mod("eval.variants").compare_variants(recs, _doc(out)["eps"], _doc(out)["eps_dec"])
    mong = [(x.clip_id, x.scorer) for x in comps if x.reading == "cardinal_mong"]
    assert mong == [("p_t10", "ctc")]


def test_a_run_with_no_scored_span_records_no_variant_best(fake):
    # RVAR-04 (0005 §3.2; as group_ci): no scored span -> "variant_best" is None
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", {"f_none": "ไม่มีตัวเลข"})
    out = fake.run(man, "out_none")
    doc = _doc(out)
    assert "variant_best" in doc and doc["variant_best"] is None
    assert out.variant_best is None
