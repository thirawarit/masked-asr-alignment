"""0010: edge results in eval.metrics (decisions 1, 9, 10, 12).

Owner: evaluation-analyst. Interface proposed by qa (docs/quality/catalog.md, "0010"):

    masked_asr_alignment.eval.metrics
        MODEL_A = "model_a", EDGE = "edge"
        SpanResult gains: model: str = MODEL_A, per_piece_digit: float | None = None,
            per_piece_cardinal: float | None = None, piece_cross: bool = False
            # model "edge": scorer is always "ctc" (no decoder, decision 5), digit_leak may
            # be True; model A keeps the 0002 rule (scorer "decoder" iff digit_leak)
        left-out spans: for edge also `digit_leak` spans (decision 10, 0001 §7 (a)): never in
            win rates, mean Δ, agreement, flip shares, silver accuracy, or their CIs
        per_piece_flip_share(results, eps) -> float | None   # as per_char_flip_share, on per_piece
        summarize(results, eps, eps_dec=None, ...)            # eps_dec None for edge rows
            # ValueError for results that mix models (never pooled, decision 12) or datasets.
            # Extra keys per row for edge: n_piece_cross, piece_cross_share, digit_leak_share
            # (both over n_spans), per_piece_flip_share, n_per_piece_flip.
    masked_asr_alignment.eval.run_io
        span_results_from_records: `model` from the records ("model_a" when absent: old runs
            stay readable); per_piece_* from the main pair's `per_piece`, piece_cross from
            `span_piece_cross`

Toy table (edge, one dataset, eps = 0.05; Δ = span score(cardinal) - span score(digit)):

    id  format  Δ      flags            winner    per-piece Δ (sign)
    r1  plain   +0.10                   cardinal  -0.02 (digit: flips)
    r2  plain   -0.10                   digit     -0.30 (digit)
    r3  date    +0.10  digit_leak       (left out)
    r4  price   +0.10  piece_cross      cardinal  +0.40 (cardinal)
    r5  price   +0.01                   tie       +0.50
    r6  time    -0.20  latin_adjacent   (left out)

Overall: kept r1, r2, r4, r5: cardinal 1 + 0 + 1 + 0.5 = 2.5 / 4 = 0.625 (0.7 if r3 were
kept); mean Δ (0.10 - 0.10 + 0.10 + 0.01) / 4 = 0.0275; n_spans 6, n_main 4,
n_digit_leak 1 (share 1/6), n_piece_cross 1 (share 1/6); per-piece flip share over the
kept, non-tied r1, r2, r4: 1/3. date: n_spans 1, n_digit_leak 1, share 1.0, no win rate.
"""

from __future__ import annotations

import pytest

from _helpers import mod

EPS = 0.05


def m():
    return mod("eval.metrics")


def _r(cid, fmt, d, *, pp=None, leak=False, cross=False, latin=False, label=None, dataset="fleurs_th_th",
       sent=(10.0, 9.0), model="edge"):
    base = -1.0
    kw = dict(
        dataset=dataset, clip_id=cid, span_id="s0", format=fmt,
        span_score_digit=base, span_score_cardinal=base + d,
        per_char_digit=base, per_char_cardinal=base + d,
        sentence_loss_digit=sent[0], sentence_loss_cardinal=sent[1],
        digit_leak=leak, latin_adjacent=latin, label=label, scorer="ctc", model=model,
    )
    if model == "edge":
        kw.update(per_piece_digit=base, per_piece_cardinal=base + (d if pp is None else pp), piece_cross=cross)
    return m().SpanResult(**kw)


def toy():
    return [
        _r("c1", "plain", 0.10, pp=-0.02),
        _r("c2", "plain", -0.10, pp=-0.30),
        _r("c3", "date", 0.10, pp=-0.50, leak=True),
        _r("c4", "price", 0.10, pp=0.40, cross=True),
        _r("c5", "price", 0.01, pp=0.50),
        _r("c6", "time", -0.20, pp=0.30, latin=True),
    ]


def test_edge_span_result_rule():
    # EM-E01 (decision 5: edge's CTC head only): an edge span is always CTC-decided, also when
    # digit_leak; the decoder scorer is refused for edge; model A keeps the 0002 rule
    M = m()
    assert (M.MODEL_A, M.EDGE) == ("model_a", "edge")
    r = _r("c", "date", 0.1, leak=True)
    assert r.model == "edge" and r.scorer == "ctc" and r.digit_leak
    with pytest.raises(ValueError):
        M.SpanResult(dataset="d", clip_id="c", span_id="s0", format="plain", span_score_digit=-1.0,
                     span_score_cardinal=-1.0, per_char_digit=-1.0, per_char_cardinal=-1.0,
                     sentence_loss_digit=1.0, sentence_loss_cardinal=1.0, digit_leak=True, scorer="decoder",
                     model="edge")
    with pytest.raises(ValueError):
        _r("c", "date", 0.1, leak=True, model="model_a")
    assert _r("c", "date", 0.1, model="model_a").model == "model_a"


def test_model_a_is_the_default_model():
    # EM-E02 (decision 1: old runs stay readable): a SpanResult built without `model` is model A
    r = m().SpanResult(dataset="d", clip_id="c", span_id="s0", format="plain", span_score_digit=-1.0,
                       span_score_cardinal=-0.9, per_char_digit=-1.0, per_char_cardinal=-0.9,
                       sentence_loss_digit=1.0, sentence_loss_cardinal=1.0)
    assert r.model == "model_a"


def test_model_a_and_edge_are_never_pooled():
    # EM-E03 (decision 12: "model A and edge results are never pooled"): one summary per model
    rows = toy() + [_r("a1", "plain", 0.1, model="model_a")]
    with pytest.raises(ValueError):
        m().summarize(rows, EPS, None, n_resamples=20, seed=1)


def test_leak_spans_are_left_out_of_the_win_rate():
    # EM-E04 (decision 10: "flagged spans are excluded from the main win rate"): 0.625, not 0.7
    w = m().win_rates(toy(), EPS, None)
    assert w["cardinal"] == pytest.approx(0.625)
    assert w["digit"] == pytest.approx(0.375)
    assert m().mean_delta(toy()) == pytest.approx(0.0275)


def test_summary_counts_and_shares_for_edge():
    # EM-E05 (decision 10: "reported as a count and share per format"; decision 9 (a): piece_cross
    # "counted per format"; decision 12: the per-piece check)
    s = m().summarize(toy(), EPS, None, n_resamples=50, seed=7)
    o = s["overall"]
    assert (o["n_spans"], o["n_main"], o["n_digit_leak"], o["n_piece_cross"]) == (6, 4, 1, 1)
    assert o["digit_leak_share"] == pytest.approx(1 / 6)
    assert o["piece_cross_share"] == pytest.approx(1 / 6)
    assert o["win_rate_cardinal"] == pytest.approx(0.625)
    assert o["mean_delta"] == pytest.approx(0.0275)
    assert o["per_piece_flip_share"] == pytest.approx(1 / 3)
    assert o["n_per_piece_flip"] == 3
    assert o["n_decoder_decided"] == 0 and o["win_rate_cardinal_decoder"] is None
    d = s["date"]
    assert (d["n_spans"], d["n_digit_leak"], d["n_main"]) == (1, 1, 0)
    assert d["digit_leak_share"] == pytest.approx(1.0)
    assert d["win_rate_cardinal"] is None
    p = s["price"]
    assert (p["n_piece_cross"], p["piece_cross_share"]) == (1, pytest.approx(0.5))
    assert p["win_rate_cardinal"] == pytest.approx(0.75)


def test_per_piece_flip_share():
    # EM-E06 (decision 12: "a per-piece one is added"): kept, non-tied spans (r1, r2, r4); the
    # per-piece winner by sign only; r1 flips -> 1/3; leak, latin and tied spans excluded
    assert m().per_piece_flip_share(toy(), EPS) == pytest.approx(1 / 3)


def test_leak_spans_are_left_out_of_agreement_and_silver_accuracy():
    # EM-E07 (decision 10): a leak span is in no cross-check. Here the leak span's span winner
    # (cardinal) disagrees with its sentence winner (digit) and with its silver label
    rows = [
        _r("t1", "plain", 0.1, label="cardinal", dataset="tvspeech"),
        _r("t2", "date", 0.1, leak=True, label="digit", sent=(9.0, 10.0), dataset="tvspeech"),
    ]
    rate, dis = m().agreement(rows, EPS, None)
    assert rate == pytest.approx(1.0) and dis == []
    assert m().silver_accuracy(rows, EPS, None) == pytest.approx(1.0)


def test_summary_is_reproducible_for_edge():
    # EM-E08 (0001 §8-§9, unchanged): fixed seed, same CIs
    a = m().summarize(toy(), EPS, None, n_resamples=50, seed=3)
    b = m().summarize(toy(), EPS, None, n_resamples=50, seed=3)
    assert a == b
    lo, hi = a["overall"]["win_rate_cardinal_ci"]
    assert 0.0 <= lo <= 0.625 <= hi <= 1.0
