"""Win rate, Δ, ties, agreement, report table, 0001 §6-§8 (owner: evaluation-analyst).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.eval.metrics.SpanResult  (frozen dataclass, keyword-constructible)
        dataset: str; clip_id: str; span_id: str; format: str
        span_score_digit: float; span_score_cardinal: float
        per_char_digit: float; per_char_cardinal: float
        sentence_loss_digit: float; sentence_loss_cardinal: float
        digit_leak: bool = False; latin_adjacent: bool = False
        label: str | None = None          # TVSpeech silver label
    delta(r) -> float                     # span_score_cardinal - span_score_digit
    span_winner(delta: float, eps: float) -> "cardinal" | "digit" | "tie"   # tie iff |delta| < eps
    sentence_winner(r) -> "cardinal" | "digit"                              # lower sentence loss wins
    win_rates(results, eps) -> {"cardinal": float, "digit": float}          # ties = half; digit_leak excluded
    mean_delta(results) -> float                                            # digit_leak excluded
    agreement(results, eps) -> tuple[float, list[tuple[str, str]]]          # rate, [(clip_id, span_id)] disagreeing
    per_char_flip_share(results, eps) -> float
    silver_accuracy(results, eps) -> float
    summarize(results, eps, n_resamples=1000, seed=<fixed>) -> dict[str, dict]
        Keys: every format present, plus "overall". Raises ValueError if the
        results mix datasets (FLEURS and TVSpeech are never pooled).
"""

from __future__ import annotations

import pytest

from _helpers import mod

EPS = 0.02


def m():
    return mod("eval.metrics")


def R(clip, span, d, c, *, fmt="price", dataset="fleurs", sl_d=10.0, sl_c=10.0,
      pc_d=None, pc_c=None, leak=False, latin=False, label=None):
    return m().SpanResult(
        dataset=dataset, clip_id=clip, span_id=span, format=fmt,
        span_score_digit=d, span_score_cardinal=c,
        per_char_digit=d if pc_d is None else pc_d,
        per_char_cardinal=c if pc_c is None else pc_c,
        sentence_loss_digit=sl_d, sentence_loss_cardinal=sl_c,
        digit_leak=leak, latin_adjacent=latin, label=label,
    )


def toy_table():
    """Hand-computed toy table (ε = 0.02).

    span  clip  Δ       winner     note
    s1    c1    +0.10   cardinal
    s2    c1    -0.05   digit
    s3    c2    +0.01   tie        |Δ| < ε
    s4    c3    +0.30   cardinal
    s5    c3    -0.50   digit      digit_leak -> excluded
    Main win rate: cardinal (2 + 0.5) / 4 = 0.625, digit 0.375.
    Mean Δ over s1-s4: 0.36 / 4 = 0.09.
    """
    return [
        R("c1", "s1", -1.0, -0.9, sl_d=12.0, sl_c=10.0),
        R("c1", "s2", -0.95, -1.0, sl_d=9.0, sl_c=11.0),
        R("c2", "s3", -1.0, -0.99),
        R("c3", "s4", -1.0, -0.7, sl_d=8.0, sl_c=9.0),
        R("c3", "s5", -0.5, -1.0, leak=True),
    ]


# ---- Δ and the tie rule (§6) ----------------------------------------------------------
def test_delta_sign_positive_means_cardinal():
    # EVM-01
    r = R("c", "s", -1.0, -0.9)
    assert m().delta(r) == pytest.approx(0.1)
    assert m().span_winner(m().delta(r), EPS) == "cardinal"


@pytest.mark.parametrize(
    ("d", "winner"),
    [
        (0.0, "tie"),
        (0.0199, "tie"),
        (-0.0199, "tie"),
        (0.02, "cardinal"),  # |Δ| == ε is not < ε
        (-0.02, "digit"),
        (0.5, "cardinal"),
        (-0.5, "digit"),
    ],
)
def test_tie_rule_strict_less_than_eps(d, winner):
    # EVM-02
    assert m().span_winner(d, EPS) == winner


def test_sentence_winner_lower_loss_wins():
    # EVM-03
    assert m().sentence_winner(R("c", "s", -1, -1, sl_d=12.0, sl_c=10.0)) == "cardinal"
    assert m().sentence_winner(R("c", "s", -1, -1, sl_d=9.0, sl_c=11.0)) == "digit"


# ---- win rate and mean Δ on the toy table (§6, §7 decision 1a) ---------------------------
def test_win_rates_toy_table():
    # EVM-04
    w = m().win_rates(toy_table(), EPS)
    assert w["cardinal"] == pytest.approx(0.625)
    assert w["digit"] == pytest.approx(0.375)


def test_win_rates_sum_to_one():
    # EVM-05
    w = m().win_rates(toy_table(), EPS)
    assert w["cardinal"] + w["digit"] == pytest.approx(1.0)


def test_all_ties_split_half_half():
    # EVM-06: a tie counts as half a win for each reading
    rows = [R("c1", "s1", -1.0, -1.0), R("c2", "s2", -1.0, -0.99)]
    w = m().win_rates(rows, EPS)
    assert w == pytest.approx({"cardinal": 0.5, "digit": 0.5})


def test_digit_leak_spans_leave_the_main_win_rate():
    # EVM-07: decision 1(a), flag and exclude
    with_leak = toy_table()
    without = [r for r in with_leak if not r.digit_leak]
    assert m().win_rates(with_leak, EPS) == pytest.approx(m().win_rates(without, EPS))


def test_mean_delta_toy_table():
    # EVM-08
    assert m().mean_delta(toy_table()) == pytest.approx(0.09)


# ---- span-vs-sentence agreement (§6 cross-check) ---------------------------------------
def test_agreement_rate_and_disagreement_list():
    # EVM-09: s1 and s2 agree, s4 disagrees (span cardinal, sentence digit).
    # Ties and flagged spans are left out of this table on purpose (open question).
    rows = [r for r in toy_table() if r.span_id in {"s1", "s2", "s4"}]
    rate, disagreements = m().agreement(rows, EPS)
    assert rate == pytest.approx(2 / 3)
    assert disagreements == [("c3", "s4")]


def test_agreement_all_agree():
    # EVM-10
    rows = [r for r in toy_table() if r.span_id in {"s1", "s2"}]
    rate, disagreements = m().agreement(rows, EPS)
    assert rate == pytest.approx(1.0)
    assert disagreements == []


# ---- per-character sensitivity (§8) ------------------------------------------------------
def test_per_char_flip_share():
    # EVM-11: share of spans whose winner changes under the per-character measure.
    # Differences are far from any tie threshold so the tie rule does not matter.
    rows = [
        R("c1", "p1", -1.0, -0.8, pc_d=-3.0, pc_c=-2.0),  # cardinal / cardinal
        R("c2", "p2", -1.0, -0.8, pc_d=-2.0, pc_c=-3.0),  # cardinal / digit  -> flip
        R("c3", "p3", -0.7, -1.0, pc_d=-2.0, pc_c=-2.8),  # digit / digit
        R("c4", "p4", -0.7, -1.0, pc_d=-3.0, pc_c=-2.1),  # digit / cardinal  -> flip
    ]
    assert m().per_char_flip_share(rows, EPS) == pytest.approx(0.5)


# ---- TVSpeech silver accuracy (§8) -------------------------------------------------------
def test_silver_accuracy():
    # EVM-12: no ties in this table
    rows = [
        R("t1", "s1", -1.0, -0.8, dataset="tvspeech", label="cardinal"),  # correct
        R("t2", "s2", -0.8, -1.0, dataset="tvspeech", label="digit"),  # correct
        R("t3", "s3", -0.8, -1.0, dataset="tvspeech", label="cardinal"),  # wrong
        R("t4", "s4", -0.6, -1.0, dataset="tvspeech", label="digit"),  # correct
    ]
    assert m().silver_accuracy(rows, EPS) == pytest.approx(0.75)


# ---- report table (§8) -----------------------------------------------------------------
def report_table():
    # The latin_adjacent span is also digit_leak, so it is excluded from the win
    # rate whatever the (open) rule for latin_adjacent spans turns out to be.
    return toy_table() + [
        R("c4", "s6", -0.8, -1.0, fmt="time"),  # Δ -0.2, digit
        R("c5", "s7", -1.0, -0.6, fmt="time", latin=True, leak=True),
    ]


def test_summarize_has_every_format_and_overall():
    # EVM-13
    s = m().summarize(report_table(), EPS, n_resamples=200, seed=0)
    assert set(s) == {"price", "time", "overall"}


def test_summarize_counts():
    # EVM-14: n_spans counts all spans; flagged counts and ties per format
    s = m().summarize(report_table(), EPS, n_resamples=200, seed=0)
    p, t, o = s["price"], s["time"], s["overall"]
    assert (p["n_spans"], p["n_digit_leak"], p["n_latin_adjacent"], p["n_ties"]) == (5, 1, 0, 1)
    assert (t["n_spans"], t["n_digit_leak"], t["n_latin_adjacent"], t["n_ties"]) == (2, 1, 1, 0)
    assert (o["n_spans"], o["n_digit_leak"], o["n_latin_adjacent"], o["n_ties"]) == (7, 2, 1, 1)


def test_summarize_win_rate_and_mean_delta_per_format():
    # EVM-15: overall = (2.5 + 0) / 5 = 0.5 ; mean Δ = (0.36 - 0.2) / 5 = 0.032
    s = m().summarize(report_table(), EPS, n_resamples=200, seed=0)
    assert s["price"]["win_rate_cardinal"] == pytest.approx(0.625)
    assert s["price"]["win_rate_digit"] == pytest.approx(0.375)
    assert s["price"]["mean_delta"] == pytest.approx(0.09)
    assert s["time"]["win_rate_cardinal"] == pytest.approx(0.0)
    assert s["time"]["mean_delta"] == pytest.approx(-0.2)
    assert s["overall"]["win_rate_cardinal"] == pytest.approx(0.5)
    assert s["overall"]["mean_delta"] == pytest.approx(0.032)


def test_summarize_reports_confidence_intervals():
    # EVM-16: 95 % CIs for the win rate and the mean Δ
    s = m().summarize(report_table(), EPS, n_resamples=200, seed=0)["price"]
    lo, hi = s["win_rate_cardinal_ci"]
    assert 0.0 <= lo <= hi <= 1.0
    lo, hi = s["mean_delta_ci"]
    assert lo <= hi


def test_summarize_lists_disagreements_with_clip_ids():
    # EVM-17: every disagreement is listed with its clip id (§6)
    s = m().summarize(report_table(), EPS, n_resamples=200, seed=0)
    assert ("c3", "s4") in s["price"]["disagreements"]


def test_summarize_is_reproducible():
    # EVM-18
    a = m().summarize(report_table(), EPS, n_resamples=200, seed=7)
    b = m().summarize(report_table(), EPS, n_resamples=200, seed=7)
    assert a == b


def test_fleurs_and_tvspeech_are_never_pooled():
    # EVM-19 (§8)
    mixed = toy_table() + [R("t1", "s1", -1.0, -0.8, dataset="tvspeech", label="cardinal")]
    with pytest.raises(ValueError):
        m().summarize(mixed, EPS, n_resamples=50, seed=0)
