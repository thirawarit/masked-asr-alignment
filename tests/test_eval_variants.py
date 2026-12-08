"""Variant comparison rule and the `variant_best` flag (0005 §3; amends 0001 §4 and §8).

0005 §3, rule 1 (the comparison rule, adopted from the FLEURS report §7):
- each variant is compared with one main reading: cardinal-family variants
  (`cardinal_mong`, `cardinal_jud`, `cardinal_nalika`, `cardinal_o`,
  `cardinal_nueng`) with the main cardinal; `digit_o` with the main digit;
- the comparison uses the span's deciding scorer (0002 change 1) with its
  measure and tie rule: CTC, the mean per frame over the main pair's W (0002
  cl. 5), ε; decoder, the summed span CE, ε_dec, or the sentence CE when a token
  crosses the span edge in either the variant or the main reading it is
  compared with;
- no CIs.
Rule 2 (the flag): a scored span is `variant_best` when at least one variant
beats the better of the two main readings by more than ε (CTC) or ε_dec
(decoder), under the measure of rule 1. The flag changes no main figure or CI.
It is reported per format and overall as a count and a share, with
`latin_adjacent` spans counted separately, and every flagged span is listed.

Lead decisions after Phase A (0005 §6, were PLAN-21 and PLAN-22), VAR-22 … 25:
- §6.1: if ANY of the three readings (the variant, the main cardinal, the main
  digit) has a token crossing the span edge, every comparison for that variant
  uses the sentence CE (0002 cl. 16). This includes the case where only the main
  reading the variant is not paired with crosses. CTC-decided spans always use
  the span score;
- §6.2: a margin exactly equal to ε or ε_dec is a tie, not a variant win; a
  variant with no decoder score on a decoder-decided span is skipped (no
  comparison, cannot flag) and counted per row as `n_variants_skipped_no_decoder`
  (qa's proposed name). On a CTC-decided span such a variant is compared by CTC
  as usual and is not counted;
- §6.3: shares over n_main and over the latin_adjacent count, as below.
A margin of exactly -ε (or -ε_dec) is a tie too: the tie band is symmetric,
|margin| <= threshold (lead decision at qa Phase B of the 0005 build,
2026-11-27, within §6.2). VAR-26 pins it.

Proposed interface (docs/quality/catalog.md, "0005 §3"; evaluation-analyst builds it):
    masked_asr_alignment.eval.variants
        paired_main(reading) -> "cardinal" | "digit"
            "cardinal" for a reading starting "cardinal_", "digit" for "digit_o";
            ValueError for a main reading ("digit", "cardinal") or any other name.
        VariantComparison: frozen dataclass
            dataset, clip_id, span_id, format, reading, main_reading, scorer,
            measure ("span_score" | "dec_span_ce" | "dec_sentence_ce"),
            margin (how much better the variant is than its paired main under
            `measure`: CTC variant - main span score; decoder main CE - variant CE),
            outcome ("variant" | "main" | "tie"; tie when |margin| < ε or ε_dec,
            and when margin == ε or ε_dec exactly, 0005 §6.2),
            latin_adjacent
        compare_variants(records, eps, eps_dec) -> list[VariantComparison]
            one per variant record (main False), from score records as written
            to scores.jsonl (`run_io.read_score_records`), except variants with
            no decoder score on decoder-decided spans (skipped, §6.2)
        variant_best_spans(records, eps, eps_dec) -> list[tuple[clip_id, span_id]]
            every flagged span, latin_adjacent ones included, each once
        summarize_variant_best(records, eps, eps_dec) -> dict[str, dict]
            the rows of `metrics.summarize` (each format present, plus
            "overall"); per row: n_main, n_variant_best, variant_best_share,
            variant_best_spans, n_latin_adjacent, n_variant_best_latin_adjacent,
            variant_best_share_latin_adjacent, variant_best_latin_adjacent_spans,
            n_variants_skipped_no_decoder (variant records skipped, §6.2).
            Shares are count / n_main (or / n_latin_adjacent); None when the
            denominator is 0. Span lists hold [clip_id, span_id]. No CI.
        compare_variants and summarize_variant_best raise ValueError for records
        that mix datasets and for a variant whose span has no main digit and
        main cardinal record.
    eval.run: summary.json adds "variant_best" (summarize_variant_best over the
    run's records; None with no scored span) and RunOutcome adds
    `variant_best` (tests/test_eval_run_variants.py).

Synthetic records only, no model; the `data` tests at the end read the recorded
FLEURS and TVSpeech gate runs (commit 10b351a) read-only.
"""

from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from _helpers import mod

DS = "fleurs_th_th"
CTC, DEC = "ctc", "decoder"


def var():
    return mod("eval.variants")


def _consts():
    return mod("constants")


# ---- synthetic score records -------------------------------------------------------------------
def V(ss=-1.0, ce=10.0, sent=30.0, cross=False, **over):
    """The values of one candidate: CTC span score, decoder span CE, sentence CE, crossing."""
    return dict(ss=ss, ce=ce, sent=sent, cross=cross, **over)


def _rec(dataset, clip, sid, fmt, reading, main, scorer, latin, v):
    v = dict(v)
    ss, ce, sent, cross = v.pop("ss"), v.pop("ce"), v.pop("sent"), v.pop("cross")
    r = {
        "dataset": dataset, "clip_id": clip, "span_id": sid, "format": fmt,
        "reading": reading, "main": main,
        # 0001 §6 raw values (span_score is the deciding CTC measure)
        "sum_logprob": ss * 10, "n_frames": 10, "n_blank": 2, "n_chars": 6,
        "span_score": ss, "per_char": ss * 10 / 6, "sentence_loss": 50.0,
        # decoder (0002 change 2)
        "scorer": scorer, "dec_span_ce": ce, "dec_n_tokens": None if ce is None else 4,
        "dec_mean_ce": None if ce is None else ce / 4, "dec_sentence_ce": sent,
        "dec_prior_subtracted": None if ce is None else 0.0,
        "bpe_cross": cross,
        # span fields the driver writes
        "digit_leak": scorer == DEC, "digit_leak_p": 0.9 if scorer == DEC else 0.1,
        "latin_adjacent": latin, "multi_span": False, "single_digit": False, "label": None,
    }
    r.update(v)  # adversarial overrides (per_char, sentence_loss, dec_mean_ce, ...)
    return r


def span(clip, *, fmt="time", scorer=CTC, digit, cardinal, variants=None, sid="s0", latin=False,
         dataset=DS):
    """Records of one scored span: the main pair plus its variants, with `span_bpe_cross`
    set as the driver sets it (either main candidate crosses, 0002 cl. 16)."""
    recs = [
        _rec(dataset, clip, sid, fmt, "digit", True, scorer, latin, digit),
        _rec(dataset, clip, sid, fmt, "cardinal", True, scorer, latin, cardinal),
    ]
    for name, v in (variants or {}).items():
        recs.append(_rec(dataset, clip, sid, fmt, name, False, scorer, latin, v))
    sb = bool(recs[0]["bpe_cross"] or recs[1]["bpe_cross"])
    for r in recs:
        r["span_bpe_cross"] = sb
    return recs


def _by_reading(comps):
    return {(c.clip_id, c.span_id, c.reading): c for c in comps}


def _flagged(records, eps, eps_dec):
    got = var().variant_best_spans(records, eps, eps_dec)
    pairs = [tuple(x) for x in got]
    assert len(pairs) == len(set(pairs)), "each flagged span is listed once"
    return set(pairs)


def _pairs(xs):
    return {tuple(x) for x in xs}


# ---- rule 1: the pairing -----------------------------------------------------------------------
@pytest.mark.parametrize("reading", ["cardinal_mong", "cardinal_jud", "cardinal_nalika", "cardinal_o",
                                     "cardinal_nueng"])
def test_cardinal_family_variants_pair_with_the_main_cardinal(reading):
    # VAR-01 (0005 §3.1): the variant names numbers.candidates generates
    assert var().paired_main(reading) == "cardinal"


def test_digit_o_pairs_with_the_main_digit():
    # VAR-01 (0005 §3.1)
    assert var().paired_main("digit_o") == "digit"


@pytest.mark.parametrize("reading", ["digit", "cardinal", "spoken_other"])
def test_paired_main_refuses_main_readings_and_unknown_names(reading):
    # VAR-02: a main reading is not a variant; an unknown family has no rule
    with pytest.raises(ValueError):
        var().paired_main(reading)


def test_a_cardinal_family_variant_is_compared_with_the_main_cardinal_only():
    # VAR-03 (0005 §3.1). CTC-decided spans, ε = 0.02.
    # c1: digit -0.5, cardinal -1.0, cardinal_jud -0.8: +0.2 over the main cardinal
    #     -> "variant" (though the main digit is better still);
    # c2: digit -1.0, cardinal -0.5, cardinal_mong -0.7: better than the digit, but
    #     -0.2 against the main cardinal -> "main".
    c = _consts()
    recs = (span("c1", digit=V(ss=-0.5), cardinal=V(ss=-1.0), variants={"cardinal_jud": V(ss=-0.8)})
            + span("c2", digit=V(ss=-1.0), cardinal=V(ss=-0.5), variants={"cardinal_mong": V(ss=-0.7)}))
    got = _by_reading(var().compare_variants(recs, c.EPS, c.EPS_DEC))
    jud, mong = got[("c1", "s0", "cardinal_jud")], got[("c2", "s0", "cardinal_mong")]
    assert (jud.main_reading, jud.outcome) == ("cardinal", "variant")
    assert jud.margin == pytest.approx(0.2)
    assert (mong.main_reading, mong.outcome) == ("cardinal", "main")
    assert mong.margin == pytest.approx(-0.2)
    assert _flagged(recs, c.EPS, c.EPS_DEC) == set()  # neither beats both main readings


@pytest.mark.parametrize("scorer", [CTC, DEC])
def test_digit_o_is_compared_with_the_main_digit(scorer):
    # VAR-04 (0005 §3.1). Phone spans.
    # CTC: digit -1.0, cardinal -0.5, digit_o -0.75 -> +0.25 over the main digit: "variant";
    # decoder: digit 30, cardinal 20, digit_o 25 -> 30 - 25 = +5 over the main digit: "variant".
    # The main cardinal is better than digit_o in both, so the span is not flagged.
    c = _consts()
    if scorer == CTC:
        recs = span("p1", fmt="phone", digit=V(ss=-1.0), cardinal=V(ss=-0.5), variants={"digit_o": V(ss=-0.75)})
        want = 0.25
    else:
        recs = span("p1", fmt="phone", scorer=DEC, digit=V(ce=30.0), cardinal=V(ce=20.0),
                    variants={"digit_o": V(ce=25.0)})
        want = 5.0
    (comp,) = var().compare_variants(recs, c.EPS, c.EPS_DEC)
    assert (comp.reading, comp.main_reading, comp.scorer, comp.outcome) == ("digit_o", "digit", scorer, "variant")
    assert comp.margin == pytest.approx(want)
    assert comp.format == "phone" and comp.dataset == DS
    assert _flagged(recs, c.EPS, c.EPS_DEC) == set()


# ---- rule 1: the deciding scorer's measure and tie rule ----------------------------------------
def test_ctc_comparison_uses_the_span_score_and_eps():
    # VAR-05 (0005 §3.1; 0001 §6; 0002 cl. 5). A CTC-decided span: digit -1.0, cardinal -0.6.
    # cardinal_mong -0.59 (+0.01) and cardinal_jud -0.61 (-0.01): |margin| < 0.02 -> tie;
    # cardinal_nueng -0.3 (+0.3) -> "variant". The decoder values, the per-character score
    # and the CTC sentence loss all point the other way, and are not used.
    c = _consts()
    adverse_good = dict(ce=1.0, sent=5.0, per_char=0.0, sentence_loss=1.0)
    adverse_bad = dict(ce=90.0, sent=99.0, per_char=-50.0, sentence_loss=500.0)
    recs = span("c1", digit=V(ss=-1.0), cardinal=V(ss=-0.6, ce=20.0, sent=40.0), variants={
        "cardinal_mong": V(ss=-0.59, **adverse_bad),
        "cardinal_jud": V(ss=-0.61, **adverse_good),
        "cardinal_nueng": V(ss=-0.3, **adverse_bad),
    })
    got = _by_reading(var().compare_variants(recs, c.EPS, c.EPS_DEC))
    want = {"cardinal_mong": ("tie", 0.01), "cardinal_jud": ("tie", -0.01), "cardinal_nueng": ("variant", 0.3)}
    for name, (outcome, margin) in want.items():
        comp = got[("c1", "s0", name)]
        assert (comp.scorer, comp.measure, comp.outcome) == (CTC, "span_score", outcome), name
        assert comp.margin == pytest.approx(margin), name
    assert _flagged(recs, c.EPS, c.EPS_DEC) == {("c1", "s0")}  # cardinal_nueng: -0.3 > -0.6 + 0.02 and > -1.0


def test_decoder_comparison_uses_the_summed_span_ce_and_eps_dec():
    # VAR-06 (0005 §3.1; 0002 ch. 2, 5). A decoder-decided span with no crossing token,
    # shaped like test/14078229348975221602.wav s0: digit 10.2, cardinal 10.98.
    # cardinal_mong 11.0: 10.98 - 11.0 = -0.02, |.| < 0.5 -> tie;
    # cardinal_jud 2.0: +8.98 -> "variant";
    # cardinal_nueng 12.0: -1.02 -> "main".
    # CTC, the mean per token and the sentence CE point the other way and are not used.
    c = _consts()
    recs = span("t1", scorer=DEC, digit=V(ss=-0.63, ce=10.2, sent=23.5),
                cardinal=V(ss=-0.24, ce=10.98, sent=22.9), variants={
                    "cardinal_mong": V(ss=0.0, ce=11.0, sent=1.0, dec_mean_ce=0.0),
                    "cardinal_jud": V(ss=-5.0, ce=2.0, sent=80.0, dec_mean_ce=9.0),
                    "cardinal_nueng": V(ss=0.0, ce=12.0, sent=1.0, dec_mean_ce=0.0),
                })
    got = _by_reading(var().compare_variants(recs, c.EPS, c.EPS_DEC))
    want = {"cardinal_mong": ("tie", -0.02), "cardinal_jud": ("variant", 8.98), "cardinal_nueng": ("main", -1.02)}
    for name, (outcome, margin) in want.items():
        comp = got[("t1", "s0", name)]
        assert (comp.scorer, comp.measure, comp.outcome) == (DEC, "dec_span_ce", outcome), name
        assert comp.margin == pytest.approx(margin), name
    assert _flagged(recs, c.EPS, c.EPS_DEC) == {("t1", "s0")}  # 10.2 - 2.0 = 8.2 > 0.5


@pytest.mark.parametrize(
    "variant_cross, cardinal_cross, digit_cross, measure",
    [
        (True, False, False, "dec_sentence_ce"),   # the variant crosses
        (False, True, False, "dec_sentence_ce"),   # the main reading it is compared with crosses
        (True, True, False, "dec_sentence_ce"),    # both
        (False, True, True, "dec_sentence_ce"),    # both main readings cross
        (False, False, False, "dec_span_ce"),      # control: no crossing
    ],
    ids=["variant", "paired-main", "variant-and-paired-main", "both-mains", "none"],
)
def test_decoder_comparison_moves_to_the_sentence_ce_when_either_reading_crosses(
        variant_cross, cardinal_cross, digit_cross, measure):
    # VAR-07 (0005 §3.1, extending 0002 ch. 4 / cl. 16 to variants). The span CE says the
    # variant wins (cardinal 10 - variant 2 = +8); the sentence CE says the main cardinal
    # wins (20 - 30 = -10). Any crossing in the variant or its paired main reading gives
    # the sentence CE: "main", -10. With no crossing: the span CE, "variant", +8.
    c = _consts()
    recs = span("t1", scorer=DEC, digit=V(ce=40.0, sent=60.0, cross=digit_cross),
                cardinal=V(ce=10.0, sent=20.0, cross=cardinal_cross),
                variants={"cardinal_mong": V(ce=2.0, sent=30.0, cross=variant_cross)})
    (comp,) = var().compare_variants(recs, c.EPS, c.EPS_DEC)
    assert comp.measure == measure
    if measure == "dec_sentence_ce":
        assert (comp.outcome, comp.margin) == ("main", pytest.approx(-10.0))
    else:
        assert (comp.outcome, comp.margin) == ("variant", pytest.approx(8.0))


# ---- rule 2: the flag and its threshold ----------------------------------------------------------
@pytest.mark.parametrize("better", ["digit", "cardinal"])
@pytest.mark.parametrize(
    "eps, best_main, variant, flagged",
    [
        (0.25, -1.0, -0.75, False),   # exactly ε above the better main reading (exact in binary)
        (0.02, -0.02, 0.0, False),    # exactly EPS = 0.02 above (0.0 - (-0.02) == 0.02 exactly)
        (0.25, -1.0, -0.8, False),    # below ε
        (0.25, -1.0, -0.7, True),     # more than ε
        (0.02, -0.5, -0.47, True),    # 0.03 > EPS
    ],
    ids=["exactly-eps-dyadic", "exactly-EPS", "below", "above", "above-EPS"],
)
def test_variant_best_ctc_needs_more_than_eps_over_the_better_main(eps, best_main, variant, flagged, better):
    # VAR-09 (0005 §3.2): CTC-decided; the better main reading is `better`, the other
    # main is 0.5 lower. cardinal_jud is flagged only when variant - best_main > ε,
    # strictly: exactly ε is not enough
    c = _consts()
    other = best_main - 0.5
    d, k = (best_main, other) if better == "digit" else (other, best_main)
    recs = span("c1", digit=V(ss=d), cardinal=V(ss=k), variants={"cardinal_jud": V(ss=variant)})
    assert _flagged(recs, eps, c.EPS_DEC) == ({("c1", "s0")} if flagged else set())


@pytest.mark.parametrize("better", ["digit", "cardinal"])
@pytest.mark.parametrize(
    "variant_ce, flagged",
    [(9.5, False), (9.6, False), (9.49, True)],
    ids=["exactly-eps_dec", "below", "above"],
)
def test_variant_best_decoder_needs_more_than_eps_dec_over_the_better_main(variant_ce, flagged, better):
    # VAR-10 (0005 §3.2): decoder-decided, no crossing; the better main reading has span
    # CE 10.0 and the other 14.0. Flagged only when 10.0 - variant CE > ε_dec = 0.5
    # (10.0 - 9.5 == 0.5 exactly: not flagged)
    c = _consts()
    assert c.EPS_DEC == 0.5
    d, k = (10.0, 14.0) if better == "digit" else (14.0, 10.0)
    recs = span("t1", scorer=DEC, digit=V(ce=d), cardinal=V(ce=k), variants={"cardinal_mong": V(ce=variant_ce)})
    assert _flagged(recs, c.EPS, c.EPS_DEC) == ({("t1", "s0")} if flagged else set())


@pytest.mark.parametrize("scorer", [CTC, DEC])
@pytest.mark.parametrize("beats", ["paired-main-only", "other-main-only"])
def test_beating_one_main_reading_is_not_enough(scorer, beats):
    # VAR-11 (0005 §3.2: "better than both main readings"). cardinal_jud beats one main
    # reading by far more than the threshold and loses to the other.
    # CTC: paired-main-only: digit -0.1, cardinal -2.0, jud -1.0; other-main-only: swapped.
    # Decoder: paired-main-only: digit 5, cardinal 40, jud 20; other-main-only: swapped.
    c = _consts()
    if scorer == CTC:
        d, k = (-0.1, -2.0) if beats == "paired-main-only" else (-2.0, -0.1)
        recs = span("c1", digit=V(ss=d), cardinal=V(ss=k), variants={"cardinal_jud": V(ss=-1.0)})
    else:
        d, k = (5.0, 40.0) if beats == "paired-main-only" else (40.0, 5.0)
        recs = span("c1", scorer=DEC, digit=V(ce=d), cardinal=V(ce=k), variants={"cardinal_jud": V(ce=20.0)})
    assert _flagged(recs, c.EPS, c.EPS_DEC) == set()
    (comp,) = var().compare_variants(recs, c.EPS, c.EPS_DEC)
    assert comp.outcome == ("variant" if beats == "paired-main-only" else "main")


def test_one_variant_that_beats_both_is_enough_and_the_span_is_listed_once():
    # VAR-12 (0005 §3.2: "at least one variant"). s0: cardinal_mong beats both (decoder
    # 4 < 10, 12), cardinal_jud does not (30). s1: two variants, neither beats both.
    # s2: no variants. Only (c1, s0) is flagged, once.
    c = _consts()
    recs = (span("c1", scorer=DEC, digit=V(ce=12.0), cardinal=V(ce=10.0),
                 variants={"cardinal_mong": V(ce=4.0), "cardinal_jud": V(ce=30.0)})
            + span("c1", sid="s1", scorer=DEC, digit=V(ce=12.0), cardinal=V(ce=10.0),
                   variants={"cardinal_mong": V(ce=11.0), "cardinal_jud": V(ce=30.0)})
            + span("c1", sid="s2", fmt="plain", digit=V(ss=-1.0), cardinal=V(ss=-0.5)))
    assert _flagged(recs, c.EPS, c.EPS_DEC) == {("c1", "s0")}
    rows = var().summarize_variant_best(recs, c.EPS, c.EPS_DEC)
    assert rows["overall"]["n_variant_best"] == 1
    assert _pairs(rows["overall"]["variant_best_spans"]) == {("c1", "s0")}


@pytest.mark.parametrize("where", ["variant-crosses", "both-mains-cross"])
@pytest.mark.parametrize("which", ["span-ce-would-flag", "sentence-ce-flags"])
def test_variant_best_uses_the_sentence_ce_when_a_token_crosses(where, which):
    # VAR-13 (0005 §3.1-3.2). Decoder-decided. Span CE: digit 20, cardinal 10; sentence CE:
    # digit 40, cardinal 30.
    # span-ce-would-flag: variant span CE 2 (10 - 2 = 8 > 0.5), sentence CE 35 (worse than
    #   the cardinal's 30) -> not flagged under the sentence CE;
    # sentence-ce-flags: variant span CE 15 (worse than 10), sentence CE 20 (30 - 20 = 10
    #   and 40 - 20 = 20, both > 0.5) -> flagged.
    # Crossing: the variant alone, or both main readings (every reading of rule 1 then
    # gives the sentence CE for both comparisons).
    c = _consts()
    v_cross = where == "variant-crosses"
    m_cross = where == "both-mains-cross"
    v = V(ce=2.0, sent=35.0, cross=v_cross) if which == "span-ce-would-flag" else V(ce=15.0, sent=20.0, cross=v_cross)
    recs = span("t1", scorer=DEC, digit=V(ce=20.0, sent=40.0, cross=m_cross),
                cardinal=V(ce=10.0, sent=30.0, cross=m_cross), variants={"cardinal_jud": v})
    want = set() if which == "span-ce-would-flag" else {("t1", "s0")}
    assert _flagged(recs, c.EPS, c.EPS_DEC) == want


# ---- the flag changes no main figure ------------------------------------------------------------
def _toy_for_main_figures():
    """12 clips with one span each: CTC- and decoder-decided, flagged and not."""
    recs = []
    for i in range(6):
        recs += span(f"k{i}", fmt="plain", digit=V(ss=-1.0 - 0.1 * i, ce=20.0), cardinal=V(ss=-0.5, ce=15.0),
                     variants={"cardinal_nueng": V(ss=-0.1 if i % 2 else -2.0, ce=30.0)})
    for i in range(6):
        recs += span(f"d{i}", fmt="time", scorer=DEC, digit=V(ss=-1.0, ce=20.0 + i), cardinal=V(ss=-0.4, ce=12.0),
                     variants={"cardinal_mong": V(ss=-3.0, ce=3.0 if i % 2 else 40.0)})
    return recs


def test_the_flag_changes_no_main_figure_or_ci():
    # VAR-14 (0005 §3.2: "does not change the main win rate, mean Δ or any CI"). Computing
    # the flag leaves the records unchanged; the main summary and the group CIs are the
    # same with and without the variant records, before and after the flag is computed;
    # no main-summary key mentions variants.
    c = _consts()
    io, metrics = mod("eval.run_io"), mod("eval.metrics")
    recs = _toy_for_main_figures()
    mains_only = [r for r in recs if r["main"]]
    groups = {r["clip_id"]: f"g-{r['clip_id']}" for r in recs}

    def figures(rs):
        res = io.span_results_from_records(rs)
        return (metrics.summarize(res, c.EPS, c.EPS_DEC, n_resamples=50, seed=c.BOOTSTRAP_SEED),
                metrics.group_cis(res, groups, c.EPS, c.EPS_DEC, n_resamples=50, seed=c.BOOTSTRAP_SEED))

    before = figures(recs)
    frozen = copy.deepcopy(recs)
    flagged = _flagged(recs, c.EPS, c.EPS_DEC)
    rows = var().summarize_variant_best(recs, c.EPS, c.EPS_DEC)
    assert recs == frozen
    assert flagged == {("k1", "s0"), ("k3", "s0"), ("k5", "s0"), ("d1", "s0"), ("d3", "s0"), ("d5", "s0")}
    assert rows["overall"]["n_variant_best"] == 6
    assert figures(recs) == before == figures(mains_only)
    for row in before[0].values():
        assert not any("variant" in k for k in row)


# ---- counts and shares per format and overall --------------------------------------------------
def _toy_counts():
    """Hand-computed (VAR-15). Spans (clip / format / scorer / latin / flagged):
    A time decoder main flagged   (cardinal_mong 3 < digit 25, cardinal 19)
    B time CTC     main no        (cardinal_jud -2.0 < cardinal -0.5)
    C time decoder latin flagged  (cardinal_jud 1 < 9, 12)
    D time CTC     latin no       (cardinal_mong -0.49 vs cardinal -0.5: +0.01, tie)
    E phone decoder main flagged  (digit_o 28 < digit 31, cardinal 48)
    F plain CTC    main no variants
    G plain CTC    main no variants
    H date decoder latin no variants
    """
    return (
        span("A", scorer=DEC, digit=V(ce=25.0), cardinal=V(ce=19.0),
             variants={"cardinal_mong": V(ce=3.0), "cardinal_jud": V(ce=26.0)})
        + span("B", digit=V(ss=-1.0), cardinal=V(ss=-0.5), variants={"cardinal_jud": V(ss=-2.0)})
        + span("C", scorer=DEC, latin=True, digit=V(ce=9.0), cardinal=V(ce=12.0),
               variants={"cardinal_jud": V(ce=1.0)})
        + span("D", latin=True, digit=V(ss=-1.0), cardinal=V(ss=-0.5), variants={"cardinal_mong": V(ss=-0.49)})
        + span("E", fmt="phone", scorer=DEC, digit=V(ce=31.0), cardinal=V(ce=48.0),
               variants={"digit_o": V(ce=28.0), "cardinal_o": V(ce=45.0)})
        + span("F", fmt="plain", digit=V(ss=-1.0), cardinal=V(ss=-0.5))
        + span("G", fmt="plain", digit=V(ss=-0.4), cardinal=V(ss=-0.9))
        + span("H", fmt="date", scorer=DEC, latin=True, digit=V(ce=9.0), cardinal=V(ce=12.0))
    )


TOY_COUNTS = {
    # row: (n_main, n_variant_best, share, spans, n_latin, n_vb_latin, latin share, latin spans)
    "time": (2, 1, 0.5, {("A", "s0")}, 2, 1, 0.5, {("C", "s0")}),
    "phone": (1, 1, 1.0, {("E", "s0")}, 0, 0, None, set()),
    "plain": (2, 0, 0.0, set(), 0, 0, None, set()),
    "date": (0, 0, None, set(), 1, 0, 0.0, set()),
    "overall": (5, 2, 0.4, {("A", "s0"), ("E", "s0")}, 3, 1, 1 / 3, {("C", "s0")}),
}


@pytest.mark.parametrize("row", list(TOY_COUNTS))
def test_counts_and_shares_per_format_and_overall_with_latin_adjacent_separate(row):
    # VAR-15 (0005 §3.2): count and share per format and overall; latin_adjacent spans are
    # counted separately; every flagged span is listed. Shares are over the main spans
    # (n_main) and over the latin_adjacent spans; None when there are none.
    c = _consts()
    rows = var().summarize_variant_best(_toy_counts(), c.EPS, c.EPS_DEC)
    assert set(rows) == set(TOY_COUNTS)
    n, k, share, spans, nl, kl, share_l, spans_l = TOY_COUNTS[row]
    r = rows[row]
    assert (r["n_main"], r["n_variant_best"]) == (n, k)
    assert (r["n_latin_adjacent"], r["n_variant_best_latin_adjacent"]) == (nl, kl)
    assert r["variant_best_share"] == (None if share is None else pytest.approx(share))
    assert r["variant_best_share_latin_adjacent"] == (None if share_l is None else pytest.approx(share_l))
    assert _pairs(r["variant_best_spans"]) == spans
    assert _pairs(r["variant_best_latin_adjacent_spans"]) == spans_l


def test_flagged_spans_include_latin_adjacent_ones():
    # VAR-15 (0005 §3.2: "The report lists every flagged span")
    c = _consts()
    assert _flagged(_toy_counts(), c.EPS, c.EPS_DEC) == {("A", "s0"), ("C", "s0"), ("E", "s0")}


def test_rows_and_denominators_match_the_main_summary():
    # VAR-16 (0001 §8, 0005 §3.2): the same rows as `metrics.summarize`; n_main and
    # n_latin_adjacent equal its n_main and n_latin_adjacent_scored
    c = _consts()
    recs = _toy_counts()
    res = mod("eval.run_io").span_results_from_records(recs)
    main = mod("eval.metrics").summarize(res, c.EPS, c.EPS_DEC, n_resamples=20, seed=c.BOOTSTRAP_SEED)
    rows = var().summarize_variant_best(recs, c.EPS, c.EPS_DEC)
    assert list(rows) == list(main)
    for name, r in rows.items():
        assert r["n_main"] == main[name]["n_main"], name
        assert r["n_latin_adjacent"] == main[name]["n_latin_adjacent_scored"], name


def test_no_ci_for_variant_comparisons():
    # VAR-19 (0005 §3.1: "No CIs for variant comparisons")
    c = _consts()
    rows = var().summarize_variant_best(_toy_counts(), c.EPS, c.EPS_DEC)
    for name, r in rows.items():
        assert not [k for k in r if "ci" in k.split("_")], name
    comps = var().compare_variants(_toy_counts(), c.EPS, c.EPS_DEC)
    assert comps
    assert not [f.name for f in dataclasses.fields(comps[0]) if "ci" in f.name.split("_")]


def test_refuses_mixed_datasets_and_a_variant_without_its_main_pair():
    # VAR-17 (0001 §8: never pooled; a variant needs its main pair)
    c = _consts()
    mixed = span("a", digit=V(), cardinal=V(), variants={"cardinal_jud": V()}) + span(
        "b", digit=V(), cardinal=V(), variants={"cardinal_jud": V()}, dataset="tvspeech")
    orphan = [r for r in span("a", digit=V(), cardinal=V(), variants={"cardinal_jud": V()})
              if r["reading"] != "cardinal"]
    for recs in (mixed, orphan):
        with pytest.raises(ValueError):
            var().compare_variants(recs, c.EPS, c.EPS_DEC)
        with pytest.raises(ValueError):
            var().summarize_variant_best(recs, c.EPS, c.EPS_DEC)


def test_public_names():
    # VAR-18: the proposed interface is public
    v = var()
    for name in ("paired_main", "VariantComparison", "compare_variants", "variant_best_spans",
                 "summarize_variant_best"):
        assert name in v.__all__, name
        assert hasattr(v, name), name
    assert dataclasses.is_dataclass(v.VariantComparison)
    assert v.VariantComparison.__dataclass_params__.frozen
    want = {"dataset", "clip_id", "span_id", "format", "reading", "main_reading", "scorer", "measure", "margin",
            "outcome", "latin_adjacent"}
    assert want <= {f.name for f in dataclasses.fields(v.VariantComparison)}


# ---- lead decisions after Phase A (0005 §6) ------------------------------------------------------
@pytest.mark.parametrize("family", ["cardinal_jud", "digit_o"])
@pytest.mark.parametrize("which", ["span-ce-would-win", "sentence-ce-wins"])
def test_only_the_other_main_crossing_moves_every_comparison_to_the_sentence_ce(family, which):
    # VAR-22 (0005 §6.1, was PLAN-21). Decoder-decided. Only the main reading the variant
    # is NOT paired with crosses (the main digit for cardinal_jud, the main cardinal for
    # digit_o); the variant and its paired main do not. Every comparison for the variant
    # then uses the sentence CE.
    # Paired main: span CE 10, sentence CE 30. Other main: span CE 20, sentence CE 40.
    # span-ce-would-win: variant span CE 2, sentence CE 35 -> rule 1: "main", 30 - 35 = -5;
    #   not flagged (the span CE would have given +8 and a flag).
    # sentence-ce-wins: variant span CE 15, sentence CE 20 -> rule 1: "variant", +10;
    #   flagged (30 - 20 = 10 and 40 - 20 = 20 > 0.5; the span CE would have given -5).
    c = _consts()
    paired = V(ce=10.0, sent=30.0)
    other = V(ce=20.0, sent=40.0, cross=True)
    v = V(ce=2.0, sent=35.0) if which == "span-ce-would-win" else V(ce=15.0, sent=20.0)
    if family == "cardinal_jud":
        recs = span("t1", scorer=DEC, digit=other, cardinal=paired, variants={family: v})
    else:
        recs = span("t1", fmt="phone", scorer=DEC, digit=paired, cardinal=other, variants={family: v})
    (comp,) = var().compare_variants(recs, c.EPS, c.EPS_DEC)
    assert comp.measure == "dec_sentence_ce"
    if which == "span-ce-would-win":
        assert (comp.outcome, comp.margin) == ("main", pytest.approx(-5.0))
        assert _flagged(recs, c.EPS, c.EPS_DEC) == set()
    else:
        assert (comp.outcome, comp.margin) == ("variant", pytest.approx(10.0))
        assert _flagged(recs, c.EPS, c.EPS_DEC) == {("t1", "s0")}


def test_a_ctc_decided_span_uses_the_span_score_whatever_crosses():
    # VAR-23 (0005 §3.1: CTC uses the mean per frame over W; §6.1 concerns the decoder).
    # CTC-decided; the main digit and the variant both have crossing tokens. CTC: digit
    # -1.0, cardinal -0.6, cardinal_mong -0.3 -> "variant" +0.3 and flagged. The sentence
    # CE (variant 90 against 20 and 30) would say otherwise and is not used.
    c = _consts()
    recs = span("c1", digit=V(ss=-1.0, sent=30.0, cross=True), cardinal=V(ss=-0.6, sent=20.0),
                variants={"cardinal_mong": V(ss=-0.3, ce=80.0, sent=90.0, cross=True)})
    (comp,) = var().compare_variants(recs, c.EPS, c.EPS_DEC)
    assert (comp.scorer, comp.measure, comp.outcome) == (CTC, "span_score", "variant")
    assert comp.margin == pytest.approx(0.3)
    assert _flagged(recs, c.EPS, c.EPS_DEC) == {("c1", "s0")}


@pytest.mark.parametrize(
    "scorer, eps, main, variant, outcome",
    [
        (CTC, 0.25, -1.0, -0.75, "tie"),       # margin == ε exactly (binary-exact)
        (CTC, 0.02, -0.02, 0.0, "tie"),        # margin == EPS exactly
        (DEC, None, 10.0, 9.5, "tie"),         # margin == ε_dec = 0.5 exactly
        (CTC, 0.25, -1.0, -0.7, "variant"),    # controls: more than the threshold
        (CTC, 0.02, -0.5, -0.47, "variant"),
        (DEC, None, 10.0, 9.49, "variant"),
    ],
    ids=["ctc-exactly-eps-dyadic", "ctc-exactly-EPS", "dec-exactly-eps_dec", "ctc-above", "ctc-above-EPS",
         "dec-above"],
)
def test_a_margin_exactly_at_the_threshold_is_a_tie(scorer, eps, main, variant, outcome):
    # VAR-24 (0005 §6.2, was PLAN-22): in the rule-1 comparison a margin equal to ε or
    # ε_dec is a tie, not a variant win ("by more than"); more than it is a variant win.
    # The variant (cardinal_jud) is compared with the main cardinal `main`; the main
    # digit is far worse, so only the paired comparison matters.
    c = _consts()
    if scorer == CTC:
        recs = span("c1", digit=V(ss=main - 5.0), cardinal=V(ss=main), variants={"cardinal_jud": V(ss=variant)})
        e, e_dec = eps, c.EPS_DEC
    else:
        recs = span("c1", scorer=DEC, digit=V(ce=main + 20.0), cardinal=V(ce=main),
                    variants={"cardinal_jud": V(ce=variant)})
        e, e_dec = c.EPS, c.EPS_DEC
    (comp,) = var().compare_variants(recs, e, e_dec)
    assert comp.outcome == outcome
    assert _flagged(recs, e, e_dec) == (set() if outcome == "tie" else {("c1", "s0")})


@pytest.mark.parametrize(
    "scorer, eps, main, variant, outcome, margin",
    [
        (CTC, 0.25, -0.75, -1.0, "tie", -0.25),     # margin == -ε exactly (binary-exact)
        (CTC, 0.02, 0.0, -0.02, "tie", -0.02),      # margin == -EPS exactly: -0.02 - 0.0
        (DEC, None, 9.5, 10.0, "tie", -0.5),        # margin == -ε_dec exactly: 9.5 - 10.0
        (CTC, 0.25, -0.7, -1.0, "main", -0.3),      # controls: more than the threshold below
        (CTC, 0.02, -0.47, -0.5, "main", -0.03),
        (DEC, None, 9.49, 10.0, "main", -0.51),
    ],
    ids=["ctc-exactly-minus-eps-dyadic", "ctc-exactly-minus-EPS", "dec-exactly-minus-eps_dec", "ctc-below",
         "ctc-below-EPS", "dec-below"],
)
def test_a_margin_exactly_at_minus_the_threshold_is_a_tie(scorer, eps, main, variant, outcome, margin):
    # VAR-26 (0005 §6.2; lead decision at qa Phase B of the 0005 build, 2026-11-27): the tie
    # band is symmetric, |margin| <= ε (or ε_dec). A margin of exactly -ε is a tie, not a
    # main win; beyond it is "main". Never flagged: the variant is worse than its paired
    # main reading, and the other main reading is far worse.
    c = _consts()
    if scorer == CTC:
        recs = span("c1", digit=V(ss=main - 5.0), cardinal=V(ss=main), variants={"cardinal_jud": V(ss=variant)})
        e, e_dec = eps, c.EPS_DEC
    else:
        recs = span("c1", scorer=DEC, digit=V(ce=main + 20.0), cardinal=V(ce=main),
                    variants={"cardinal_jud": V(ce=variant)})
        e, e_dec = c.EPS, c.EPS_DEC
    (comp,) = var().compare_variants(recs, e, e_dec)
    assert comp.margin == pytest.approx(margin)
    assert comp.outcome == outcome
    assert _flagged(recs, e, e_dec) == set()


def test_a_variant_without_a_decoder_score_is_skipped_and_counted_on_decoder_spans():
    # VAR-25 (0005 §6.2, was PLAN-22). A variant over the decoder limit keeps its CTC
    # values and has no decoder score (RUND-10).
    # s0 time, decoder: cardinal_mong has no decoder score (and the best CTC score, which
    #    is not used); cardinal_jud has span CE 2 < 10, 12 -> flagged by cardinal_jud.
    # s2 time, decoder: only a cardinal_mong without a decoder score -> nothing compared,
    #    not flagged.
    # s1 plain, CTC: cardinal_nueng has no decoder score but is compared by CTC (-0.2 >
    #    -0.5 and -1.0 by more than 0.02) -> flagged; not counted as skipped.
    # Skipped: time 2, plain 0, overall 2.
    c = _consts()
    nodec = dict(ce=None, sent=None)
    recs = (span("c1", scorer=DEC, digit=V(ce=12.0), cardinal=V(ce=10.0),
                 variants={"cardinal_mong": V(ss=0.0, **nodec), "cardinal_jud": V(ss=-9.0, ce=2.0)})
            + span("c1", sid="s2", scorer=DEC, digit=V(ce=12.0), cardinal=V(ce=10.0),
                   variants={"cardinal_mong": V(ss=0.0, **nodec)})
            + span("c1", sid="s1", fmt="plain", digit=V(ss=-1.0), cardinal=V(ss=-0.5),
                   variants={"cardinal_nueng": V(ss=-0.2, **nodec)}))
    comps = var().compare_variants(recs, c.EPS, c.EPS_DEC)
    assert {(x.span_id, x.reading) for x in comps} == {("s0", "cardinal_jud"), ("s1", "cardinal_nueng")}
    s1 = next(x for x in comps if x.span_id == "s1")
    assert (s1.scorer, s1.measure, s1.outcome) == (CTC, "span_score", "variant")
    assert _flagged(recs, c.EPS, c.EPS_DEC) == {("c1", "s0"), ("c1", "s1")}
    rows = var().summarize_variant_best(recs, c.EPS, c.EPS_DEC)
    assert {k: r["n_variants_skipped_no_decoder"] for k, r in rows.items()} == {"time": 2, "plain": 0, "overall": 2}
    assert rows["overall"]["n_variant_best"] == 2
    # and a table with no such variant counts 0 in every row
    toy = var().summarize_variant_best(_toy_counts(), c.EPS, c.EPS_DEC)
    assert all(r["n_variants_skipped_no_decoder"] == 0 for r in toy.values())


# ---- the recorded runs (data) ----------------------------------------------------------------------
FLEURS_RUN = "20261126-fleurs-full-10b351a"
TV_GATE_RUN = "20261126-tvspeech-full-10b351a"


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def _recorded(data_path, run_id):
    run = data_path / "runs" / run_id
    if not (run / "scores.jsonl").is_file() or not (run / "summary.json").is_file():
        pytest.skip(f"{run} not present")
    doc = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    recs = mod("eval.run_io").read_score_records(run / "scores.jsonl")
    return run, doc, recs


@pytest.mark.data
def test_recorded_fleurs_run_has_one_main_and_two_latin_adjacent_variant_best_spans(data_path):
    # VAR-20 (0005 §3; FLEURS report §7, run 20261126-fleurs-full-10b351a, read-only).
    # Expected counts, derived from the §7 tables:
    # - "Best of three": cardinal_jud 1 on the 12 main time spans, cardinal_mong 1 and
    #   cardinal_jud 1 on the 6 latin_adjacent time spans; 0 elsewhere (TVSpeech 0).
    # - The rows "with a variant win or tie" name the spans: main
    #   test/14078229348975221602.wav s0 (cardinal_jud: span CE 2.00 against cardinal
    #   10.98 and digit 10.22, so 10.22 - 2.00 = 8.22 > 0.5); latin_adjacent
    #   test/12537282641170654080.wav s0 (cardinal_jud 0.55 against 12.16 and 9.57:
    #   9.02 > 0.5) and test/2139244420629869820.wav s0 (cardinal_mong 1.09 against 6.64
    #   and 26.73: 5.55 > 0.5). None of the three is bpe_cross, so the span CE decides.
    # So the rule of 0005 §3.2 flags exactly 1 main span and 2 latin_adjacent spans, all
    # time. The denominators are the report §2 table: main 6 / 15 / 104 / 227 (352),
    # latin_adjacent 0 / 6 / 5 / 12 (23) for price / time / date / plain (overall).
    # The §7 "beats the main cardinal (ties)" column also holds under rule 1: main
    # cardinal_mong 0 (1 tie), cardinal_jud 1 (0); latin_adjacent 1 (0) and 1 (0).
    # On the 9 bpe_cross time spans only the main cardinal crosses, so rule 1 gives the
    # sentence CE there, as the §7 table used; the disputed case (only the other main
    # crosses) does not occur.
    run, doc, recs = _recorded(data_path, FLEURS_RUN)
    before = _tree(run)
    eps, eps_dec = doc["eps"], doc["eps_dec"]
    assert (eps, eps_dec) == (0.02, 0.5)
    rows = var().summarize_variant_best(recs, eps, eps_dec)
    main_flag = {("test/14078229348975221602.wav", "s0")}
    latin_flag = {("test/12537282641170654080.wav", "s0"), ("test/2139244420629869820.wav", "s0")}
    want = {
        "price": (6, 0, 0, 0), "time": (15, 1, 6, 2), "date": (104, 0, 5, 0), "plain": (227, 0, 12, 0),
        "overall": (352, 1, 23, 2),
    }
    assert set(rows) == set(want)
    for name, (n, k, nl, kl) in want.items():
        r = rows[name]
        assert (r["n_main"], r["n_variant_best"], r["n_latin_adjacent"], r["n_variant_best_latin_adjacent"]) == (
            n, k, nl, kl), name
        assert r["variant_best_share"] == pytest.approx(k / n), name
        assert r["variant_best_share_latin_adjacent"] == (None if nl == 0 else pytest.approx(kl / nl)), name
    assert _pairs(rows["overall"]["variant_best_spans"]) == main_flag
    assert _pairs(rows["time"]["variant_best_spans"]) == main_flag
    assert _pairs(rows["overall"]["variant_best_latin_adjacent_spans"]) == latin_flag
    assert _flagged(recs, eps, eps_dec) == main_flag | latin_flag
    # 0 variants over the decoder limit in this run (report §2), so none is skipped (§6.2)
    assert all(r["n_variants_skipped_no_decoder"] == 0 for r in rows.values())

    comps = var().compare_variants(recs, eps, eps_dec)
    assert len(comps) == 36 and {c.scorer for c in comps} == {DEC}
    assert {c.main_reading for c in comps} == {"cardinal"}
    tally = {}
    for comp in comps:
        key = (comp.reading, comp.latin_adjacent)
        n, wins, ties = tally.get(key, (0, 0, 0))
        tally[key] = (n + 1, wins + (comp.outcome == "variant"), ties + (comp.outcome == "tie"))
    assert tally == {
        ("cardinal_mong", False): (12, 0, 1), ("cardinal_jud", False): (12, 1, 0),
        ("cardinal_mong", True): (6, 1, 0), ("cardinal_jud", True): (6, 1, 0),
    }
    jud = _by_reading(comps)[("test/14078229348975221602.wav", "s0", "cardinal_jud")]
    assert (jud.measure, jud.outcome, round(jud.margin, 2)) == ("dec_span_ce", "variant", 8.98)
    assert _tree(run) == before


@pytest.mark.data
def test_recorded_tvspeech_gate_run_has_no_variant_best_span(data_path):
    # VAR-21 (0005 §3; FLEURS report §7, TVSpeech row): 2 cardinal_nalika spans, decided by
    # the decoder (1) and CTC (1); the variant beats neither main cardinal: 0 wins, 0 ties,
    # 0 best of three. Main 463, latin_adjacent 7 (TVSpeech report §2).
    run, doc, recs = _recorded(data_path, TV_GATE_RUN)
    before = _tree(run)
    rows = var().summarize_variant_best(recs, doc["eps"], doc["eps_dec"])
    o = rows["overall"]
    assert (o["n_main"], o["n_variant_best"], o["n_latin_adjacent"], o["n_variant_best_latin_adjacent"]) == (
        463, 0, 7, 0)
    assert o["variant_best_share"] == 0.0
    assert o["n_variants_skipped_no_decoder"] == 0
    comps = var().compare_variants(recs, doc["eps"], doc["eps_dec"])
    assert sorted(c.scorer for c in comps) == [CTC, DEC]
    assert {(c.reading, c.main_reading, c.outcome) for c in comps} == {("cardinal_nalika", "cardinal", "main")}
    assert _tree(run) == before
