"""Win rate, Δ, ties, agreement, prior check, report table.

0001 §6-§8 as amended by 0002 (change 1, change 6, clarification 2).
Owner: evaluation-analyst.

Interface (docs/quality/catalog.md):
    masked_asr_alignment.eval.metrics.SpanResult  (frozen dataclass, keyword-constructible)
        dataset: str; clip_id: str; span_id: str; format: str
        span_score_digit: float; span_score_cardinal: float          # CTC main measure
        per_char_digit: float; per_char_cardinal: float
        sentence_loss_digit: float; sentence_loss_cardinal: float
        digit_leak: bool = False; latin_adjacent: bool = False
        multi_span: bool = False; single_digit: bool = False
        label: str | None = None                                     # TVSpeech silver label
        scorer: str = "ctc"                                          # "ctc" | "decoder"
        dec_ce_digit: float | None = None; dec_ce_cardinal: float | None = None
        dec_sentence_ce_digit: float | None = None; dec_sentence_ce_cardinal: float | None = None
        dec_mean_ce_digit: float | None = None; dec_mean_ce_cardinal: float | None = None
        bpe_cross: bool = False
        Raises ValueError unless scorer == ("decoder" if digit_leak else "ctc").
    delta(r) -> float                      # CTC Δ = span_score_cardinal - span_score_digit
    decoder_delta(r) -> float              # ΔDEC = dec_ce_digit - dec_ce_cardinal;
                                           # sentence CEs instead when r.bpe_cross
    span_winner(delta, eps) -> "cardinal" | "digit" | "tie"           # tie iff |delta| < eps
    winner(r, eps, eps_dec) -> ...         # by r.scorer: CTC Δ with eps, or ΔDEC with eps_dec
    sentence_winner(r) -> "cardinal" | "digit"                        # lower CTC sentence loss
    decoder_sentence_winner(r) -> "cardinal" | "digit"                # lower decoder sentence CE
    Left-out spans: latin_adjacent and single_digit (never in win rates or the checks below).
    win_rates(results, eps, eps_dec, scorer=None) -> {"cardinal", "digit"}
        ties = half; scorer=None is the combined main win rate, "ctc"/"decoder" per scorer.
    mean_delta(results) -> float           # CTC Δ over CTC-decided spans
    mean_decoder_delta(results) -> float   # ΔDEC over decoder-decided spans
    agreement(results, eps, eps_dec) -> (rate, [(clip_id, span_id)])
        Span winner vs the sentence winner *of the same scorer* (0002 cl. 7):
        CTC-decided spans vs CTC sentence loss, decoder-decided spans vs decoder sentence CE.
    decoder_vs_ctc_sentence(results, eps, eps_dec) -> (rate, [(clip_id, span_id)])
        Information only (cl. 7): decoder-decided winners vs the CTC sentence-loss winner.
    scorer_agreement(results, eps, eps_dec) -> (rate, [(clip_id, span_id)])
        CTC vs decoder on clean spans; leaves out spans where either scorer ties (cl. 10).
    per_char_flip_share(results, eps) -> float
        CTC-decided spans; per-char winner by sign only (no ε).
    decoder_mean_flip_share(results, eps_dec) -> float
        Decoder-decided spans; mean-per-token winner by sign only (no ε) (cl. 10).
    silver_accuracy(results, eps, eps_dec) -> float
        Ties and left-out spans are excluded from agreement, scorer_agreement,
        the flip shares and silver_accuracy.
    prior_check(results, eps_dec, max_gap_points=constants.PRIOR_GAP_POINTS) -> dict
        Decoder silver accuracy split by label: keys accuracy_digit_spoken,
        accuracy_cardinal_spoken, n_digit_spoken, n_cardinal_spoken, gap_points
        (cardinal minus digit, in points), flag (gap_points > max_gap_points).
        Raises ValueError if any result has no label.
    summarize(results, eps, eps_dec, n_resamples=1000, seed=<fixed>) -> dict[str, dict]
        Keys: every format present, plus "overall". Raises ValueError if the
        results mix datasets (FLEURS and TVSpeech are never pooled).
        Round 2 adds: mean_decoder_delta_ci (own CI, cl. 8), bpe_cross_share_all,
        bpe_cross_share_decoder (cl. 9), per_char_flip_share,
        decoder_mean_flip_share (cl. 10), info_decoder_vs_ctc_sentence (cl. 7).
"""

from __future__ import annotations

import pytest

from _helpers import mod

EPS = 0.02
EPS_DEC = 0.5


def m():
    return mod("eval.metrics")


def R(clip, span, d, c, *, fmt="price", dataset="fleurs", sl_d=10.0, sl_c=10.0,
      pc_d=None, pc_c=None, leak=False, latin=False, single=False, multi=False, label=None,
      dec_d=10.0, dec_c=10.0, dsent_d=50.0, dsent_c=50.0, bpe=False, scorer=None,
      dmean_d=None, dmean_c=None):
    # By default the decoder's mean per token agrees with its span CE (2 tokens).
    return m().SpanResult(
        dataset=dataset, clip_id=clip, span_id=span, format=fmt,
        span_score_digit=d, span_score_cardinal=c,
        per_char_digit=d if pc_d is None else pc_d,
        per_char_cardinal=c if pc_c is None else pc_c,
        sentence_loss_digit=sl_d, sentence_loss_cardinal=sl_c,
        digit_leak=leak, latin_adjacent=latin, multi_span=multi, single_digit=single, label=label,
        scorer=scorer if scorer is not None else ("decoder" if leak else "ctc"),
        dec_ce_digit=dec_d, dec_ce_cardinal=dec_c,
        dec_sentence_ce_digit=dsent_d, dec_sentence_ce_cardinal=dsent_c,
        dec_mean_ce_digit=dec_d / 2 if dmean_d is None else dmean_d,
        dec_mean_ce_cardinal=dec_c / 2 if dmean_c is None else dmean_c,
        bpe_cross=bpe,
    )


def toy_table():
    """Hand-computed toy table (ε = 0.02, ε_dec = 0.5).

    span clip scorer   CTC Δ   ΔDEC  decides    sentence  note
    s1   c1   ctc      +0.10   +2    cardinal   cardinal
    s2   c1   ctc      -0.05   +2    digit      digit     CTC and decoder disagree
    s3   c2   ctc      +0.01    0    tie
    s4   c3   ctc      +0.30   +3    cardinal   digit     span/sentence disagree
    s5   c3   decoder  -0.50   +4    cardinal   cardinal  digit_leak -> decoder decides;
                                                (decoder  CTC sentence loss says digit
                                                 sent. CE) (information only, cl. 7)
    s6   c4   ctc      -0.20   +5    (left out)           latin_adjacent
    s7   c5   ctc      +0.30   -5    (left out)           single_digit
    Main win rate over s1-s5: cardinal (1 + 0 + 0.5 + 1 + 1) / 5 = 0.7.
    Per scorer: ctc (s1-s4) 2.5 / 4 = 0.625; decoder (s5) 1.0.
    Mean CTC Δ over s1-s4 = 0.09; mean ΔDEC over s5 = 4.0.
    """
    return [
        R("c1", "s1", -1.0, -0.9, sl_d=12.0, sl_c=10.0, dec_d=10.0, dec_c=8.0, multi=True),
        R("c1", "s2", -0.95, -1.0, sl_d=9.0, sl_c=11.0, dec_d=9.0, dec_c=7.0, multi=True),
        R("c2", "s3", -1.0, -0.99),
        R("c3", "s4", -1.0, -0.7, sl_d=8.0, sl_c=9.0, dec_d=12.0, dec_c=9.0, multi=True),
        R("c3", "s5", -0.5, -1.0, leak=True, dec_d=12.0, dec_c=8.0, multi=True,
          sl_d=8.0, sl_c=12.0, dsent_d=60.0, dsent_c=50.0),
        R("c4", "s6", -0.8, -1.0, sl_d=10.0, sl_c=5.0, dec_d=10.0, dec_c=5.0, latin=True),
        R("c5", "s7", -1.0, -0.7, sl_d=5.0, sl_c=10.0, dec_d=5.0, dec_c=10.0, single=True),
    ]


def rows(*ids, table=None):
    return [r for r in (table or toy_table()) if r.span_id in ids]


# ---- Δ, ΔDEC and the tie rules ---------------------------------------------------------
def test_delta_sign_positive_means_cardinal():
    # EVM-01 (§6)
    r = R("c", "s", -1.0, -0.9)
    assert m().delta(r) == pytest.approx(0.1)
    assert m().span_winner(m().delta(r), EPS) == "cardinal"


@pytest.mark.parametrize(
    ("d", "winner"),
    [(0.0, "tie"), (0.0199, "tie"), (-0.0199, "tie"), (0.02, "cardinal"), (-0.02, "digit"),
     (0.5, "cardinal"), (-0.5, "digit")],
)
def test_tie_rule_strict_less_than_eps(d, winner):
    # EVM-02 (§6)
    assert m().span_winner(d, EPS) == winner


def test_sentence_winner_lower_loss_wins():
    # EVM-03 (§6)
    assert m().sentence_winner(R("c", "s", -1, -1, sl_d=12.0, sl_c=10.0)) == "cardinal"
    assert m().sentence_winner(R("c", "s", -1, -1, sl_d=9.0, sl_c=11.0)) == "digit"


def test_decoder_delta_sign():
    # EVM-20 (0002 change 2): ΔDEC = CE(digit) - CE(cardinal), positive = cardinal
    assert m().decoder_delta(R("c", "s", -1, -1, dec_d=12.0, dec_c=8.0)) == pytest.approx(4.0)


def test_decoder_delta_bpe_cross_uses_sentence_ce():
    # EVM-21 (0002 change 4): span CE says digit (-4), sentence CE says cardinal (+5)
    r = R("c", "s", -1, -1, leak=True, dec_d=5.0, dec_c=9.0, dsent_d=40.0, dsent_c=35.0, bpe=True)
    assert m().decoder_delta(r) == pytest.approx(5.0)
    assert m().winner(r, EPS, EPS_DEC) == "cardinal"


@pytest.mark.parametrize(("dec_c", "expected"), [(9.7, "tie"), (9.5, "cardinal"), (10.5, "digit")])
def test_decoder_tie_rule_uses_eps_dec(dec_c, expected):
    # EVM-22 (0002 change 5): |ΔDEC| < ε_dec is a tie, strict
    r = R("c", "s", -1.0, -1.0, leak=True, dec_d=10.0, dec_c=dec_c)
    assert m().winner(r, EPS, EPS_DEC) == expected


def test_winner_follows_the_scorer():
    # EVM-23 (0002 change 1): same numbers, the scorer decides who decides.
    # CTC says digit (Δ -0.5), the decoder says cardinal (ΔDEC +4).
    leak = R("c", "s", -0.5, -1.0, leak=True, dec_d=12.0, dec_c=8.0)
    clean = R("c", "s", -0.5, -1.0, dec_d=12.0, dec_c=8.0)
    assert m().winner(leak, EPS, EPS_DEC) == "cardinal"
    assert m().winner(clean, EPS, EPS_DEC) == "digit"


@pytest.mark.parametrize(("leak", "scorer"), [(True, "ctc"), (False, "decoder")])
def test_scorer_must_match_the_leak_flag(leak, scorer):
    # EVM-24 (0002 change 1): decoder for digit_leak spans, CTC for clean spans
    with pytest.raises(ValueError):
        R("c", "s", -1.0, -0.9, leak=leak, scorer=scorer)


# ---- win rates (0002 change 1, clarification 2) -----------------------------------------
def test_win_rates_toy_table_combined():
    # EVM-04
    w = m().win_rates(toy_table(), EPS, EPS_DEC)
    assert w["cardinal"] == pytest.approx(0.7)
    assert w["digit"] == pytest.approx(0.3)


def test_win_rates_sum_to_one():
    # EVM-05
    w = m().win_rates(toy_table(), EPS, EPS_DEC)
    assert w["cardinal"] + w["digit"] == pytest.approx(1.0)


def test_all_ties_split_half_half():
    # EVM-06: a tie counts as half a win for each reading
    t = [R("c1", "s1", -1.0, -1.0), R("c2", "s2", -1.0, -0.99),
         R("c3", "s3", -1.0, -1.0, leak=True, dec_d=10.0, dec_c=9.8)]
    assert m().win_rates(t, EPS, EPS_DEC) == pytest.approx({"cardinal": 0.5, "digit": 0.5})


def test_digit_leak_spans_are_scored_not_dropped():
    # EVM-07 (0002 change 1 replaces 0001 decision 1(a))
    with_leak = m().win_rates(toy_table(), EPS, EPS_DEC)["cardinal"]
    without = m().win_rates([r for r in toy_table() if not r.digit_leak], EPS, EPS_DEC)["cardinal"]
    assert with_leak == pytest.approx(0.7)
    assert without == pytest.approx(0.625)


def test_latin_adjacent_and_single_digit_spans_are_left_out():
    # EVM-25 (clarifications 2 and 4)
    kept = [r for r in toy_table() if not (r.latin_adjacent or r.single_digit)]
    assert m().win_rates(toy_table(), EPS, EPS_DEC) == pytest.approx(m().win_rates(kept, EPS, EPS_DEC))


def test_win_rates_per_scorer():
    # EVM-26 (0002 change 1)
    assert m().win_rates(toy_table(), EPS, EPS_DEC, scorer="ctc")["cardinal"] == pytest.approx(0.625)
    assert m().win_rates(toy_table(), EPS, EPS_DEC, scorer="decoder")["cardinal"] == pytest.approx(1.0)


def test_mean_delta_per_scorer():
    # EVM-08: CTC Δ over CTC-decided spans; ΔDEC over decoder-decided spans
    # (different units, never averaged together)
    assert m().mean_delta(toy_table()) == pytest.approx(0.09)
    assert m().mean_decoder_delta(toy_table()) == pytest.approx(4.0)


# ---- span-vs-sentence agreement (§6, clarification 2) ----------------------------------
def test_agreement_rate_and_disagreement_list():
    # EVM-09: s1, s2 agree; s4 disagrees
    rate, dis = m().agreement(rows("s1", "s2", "s4"), EPS, EPS_DEC)
    assert rate == pytest.approx(2 / 3)
    assert dis == [("c3", "s4")]


def test_agreement_excludes_ties_and_left_out_spans():
    # EVM-27: adding the tie s3, the latin_adjacent s6 and the single-digit s7
    # (both of which would disagree) changes nothing
    rate, dis = m().agreement(rows("s1", "s2", "s3", "s4", "s6", "s7"), EPS, EPS_DEC)
    assert rate == pytest.approx(2 / 3)
    assert dis == [("c3", "s4")]


def test_agreement_all_agree():
    # EVM-10
    rate, dis = m().agreement(rows("s1", "s2"), EPS, EPS_DEC)
    assert rate == pytest.approx(1.0)
    assert dis == []


def test_ctc_decoder_agreement_on_clean_spans():
    # EVM-28 (0002 change 1): clean spans only; s1, s4 agree, s2 disagrees;
    # s3 (tie), s5 (digit_leak), s6, s7 (left out) are excluded
    rate, dis = m().scorer_agreement(toy_table(), EPS, EPS_DEC)
    assert rate == pytest.approx(2 / 3)
    assert dis == [("c1", "s2")]


# ---- round-2 clarifications 7 and 10 ------------------------------------------------------
def test_decoder_sentence_winner_lower_ce_wins():
    # EVM-35 (cl. 7)
    assert m().decoder_sentence_winner(R("c", "s", -1, -1, dsent_d=60.0, dsent_c=50.0)) == "cardinal"
    assert m().decoder_sentence_winner(R("c", "s", -1, -1, dsent_d=40.0, dsent_c=50.0)) == "digit"


def test_agreement_checks_decoder_spans_against_decoder_sentence_ce():
    # EVM-36 (cl. 7): s5 is decided by the decoder (cardinal) and its decoder
    # sentence CE also says cardinal -> agrees. Against the CTC sentence loss
    # (digit) it would disagree and the rate would be 2/4.
    rate, dis = m().agreement(rows("s1", "s2", "s4", "s5"), EPS, EPS_DEC)
    assert rate == pytest.approx(3 / 4)
    assert dis == [("c3", "s4")]


def test_decoder_spans_vs_ctc_sentence_is_information_only():
    # EVM-37 (cl. 7): reported separately; s5 disagrees with the CTC sentence loss
    rate, dis = m().decoder_vs_ctc_sentence(toy_table(), EPS, EPS_DEC)
    assert rate == pytest.approx(0.0)
    assert dis == [("c3", "s5")]


def test_scorer_agreement_leaves_out_a_decoder_tie():
    # EVM-38 (cl. 10): z1 is clean, CTC says cardinal, ΔDEC = 0.2 is a decoder
    # tie -> left out (counting it as a disagreement would give 2/3)
    z1 = R("z9", "z1", -1.0, -0.7, dec_d=10.0, dec_c=9.8)
    rate, dis = m().scorer_agreement(rows("s1", "s4") + [z1], EPS, EPS_DEC)
    assert rate == pytest.approx(1.0)
    assert dis == []


def test_decoder_mean_per_token_flip_share():
    # EVM-39 (cl. 10): computed like the CTC per-character share, on
    # decoder-decided spans. q2 and q5 flip (q5 by only 0.001: no ε).
    # q4 (decoder tie), q6 (latin_adjacent) and q7 (CTC-decided) are left out.
    t = [
        R("k1", "q1", -1, -1, leak=True, dec_d=12.0, dec_c=8.0, dmean_d=4.0, dmean_c=2.0),
        R("k2", "q2", -1, -1, leak=True, dec_d=12.0, dec_c=8.0, dmean_d=2.0, dmean_c=4.0),  # flip
        R("k3", "q3", -1, -1, leak=True, dec_d=8.0, dec_c=12.0, dmean_d=2.0, dmean_c=3.0),
        R("k4", "q4", -1, -1, leak=True, dec_d=10.0, dec_c=10.2, dmean_d=2.0, dmean_c=4.0),
        R("k5", "q5", -1, -1, leak=True, dec_d=8.0, dec_c=12.0, dmean_d=3.001, dmean_c=3.000),  # flip
        R("k6", "q6", -1, -1, leak=True, latin=True, dec_d=12.0, dec_c=8.0, dmean_d=2.0, dmean_c=4.0),
        R("k7", "q7", -1.0, -0.8, dec_d=12.0, dec_c=8.0, dmean_d=2.0, dmean_c=4.0),
    ]
    assert m().decoder_mean_flip_share(t, EPS_DEC) == pytest.approx(2 / 4)


def test_ctc_per_char_flip_share_ignores_decoder_spans():
    # EVM-40 (cl. 10): each scorer has its own flip share; a decoder-decided
    # span whose CTC per-char winner would flip is not in the CTC share
    t = [
        R("c1", "p1", -1.0, -0.8, pc_d=-3.0, pc_c=-2.0),
        R("c2", "p2", -1.0, -0.8, pc_d=-2.0, pc_c=-3.0),  # flip
        R("c3", "p3", -1.0, -0.8, pc_d=-2.0, pc_c=-3.0, leak=True, dec_d=12.0, dec_c=8.0),
    ]
    assert m().per_char_flip_share(t, EPS) == pytest.approx(1 / 2)


# ---- per-character sensitivity (§8, clarification 2) ----------------------------------
def test_per_char_flip_share_no_eps_and_exclusions():
    # EVM-11: p2, p4, p6 flip; p5 (main tie) and p7 (latin_adjacent) are excluded.
    # p6's per-char difference is only 0.001: with no ε it still counts as a flip.
    t = [
        R("c1", "p1", -1.0, -0.8, pc_d=-3.0, pc_c=-2.0),
        R("c2", "p2", -1.0, -0.8, pc_d=-2.0, pc_c=-3.0),  # flip
        R("c3", "p3", -0.7, -1.0, pc_d=-2.0, pc_c=-2.8),
        R("c4", "p4", -0.7, -1.0, pc_d=-3.0, pc_c=-2.1),  # flip
        R("c5", "p5", -1.0, -0.99, pc_d=-3.0, pc_c=-2.0),  # main tie -> excluded
        R("c6", "p6", -1.0, -0.8, pc_d=-2.000, pc_c=-2.001),  # flip (no ε)
        R("c7", "p7", -1.0, -0.8, pc_d=-2.0, pc_c=-3.0, latin=True),  # excluded
    ]
    assert m().per_char_flip_share(t, EPS) == pytest.approx(3 / 5)


# ---- TVSpeech silver accuracy (§8, clarification 2) -----------------------------------
def test_silver_accuracy_follows_scorer_and_exclusions():
    # EVM-12: t4 is right only through the decoder; t5 (tie), t6 (latin), t7
    # (single digit) are excluded. 3 of 4.
    tv = dict(dataset="tvspeech")
    t = [
        R("t1", "s1", -1.0, -0.8, label="cardinal", **tv),
        R("t2", "s2", -0.8, -1.0, label="digit", **tv),
        R("t3", "s3", -0.8, -1.0, label="cardinal", **tv),  # wrong
        R("t4", "s4", -0.8, -1.0, leak=True, dec_d=12.0, dec_c=8.0, label="cardinal", **tv),
        R("t5", "s5", -1.0, -0.99, label="digit", **tv),
        R("t6", "s6", -1.0, -0.8, latin=True, label="digit", **tv),
        R("t7", "s7", -1.0, -0.8, single=True, label="digit", **tv),
    ]
    assert m().silver_accuracy(t, EPS, EPS_DEC) == pytest.approx(0.75)


# ---- prior check (0002 change 6) -------------------------------------------------------
def prior_table(n_digit_wrong: int):
    """10 cardinal-spoken spans, all right; 10 digit-spoken spans, n_digit_wrong
    wrong, by the decoder. CTC always says the opposite of the decoder, so a check
    that used CTC would score 0. Two extra digit-spoken spans are excluded: one
    latin_adjacent (wrong), one decoder tie."""
    tv = dict(dataset="tvspeech")
    t = []
    for i in range(10):
        t.append(R(f"k{i}", "a", -0.5, -1.0, dec_d=12.0, dec_c=8.0, label="cardinal", **tv))
    for i in range(10):
        right = i >= n_digit_wrong
        dd, dc = (8.0, 12.0) if right else (12.0, 8.0)
        t.append(R(f"d{i}", "a", -1.0 if right else -0.5, -0.5 if right else -1.0,
                   dec_d=dd, dec_c=dc, label="digit", **tv))
    t.append(R("x1", "a", -1.0, -0.5, dec_d=12.0, dec_c=8.0, latin=True, label="digit", **tv))
    t.append(R("x2", "a", -1.0, -0.5, dec_d=10.0, dec_c=10.2, label="digit", **tv))
    return t


def test_prior_check_gap_of_exactly_10_points_is_not_flagged():
    # EVM-29: "more than 10 points below" -> 100 % vs 90 % is not flagged
    out = m().prior_check(prior_table(1), EPS_DEC)
    assert out["accuracy_cardinal_spoken"] == pytest.approx(1.0)
    assert out["accuracy_digit_spoken"] == pytest.approx(0.9)
    assert out["n_cardinal_spoken"] == 10 and out["n_digit_spoken"] == 10
    assert out["gap_points"] == pytest.approx(10.0)
    assert out["flag"] is False


def test_prior_check_flags_a_gap_over_10_points():
    # EVM-30: 100 % vs 80 % -> 20 points -> flagged
    out = m().prior_check(prior_table(2), EPS_DEC)
    assert out["accuracy_digit_spoken"] == pytest.approx(0.8)
    assert out["gap_points"] == pytest.approx(20.0)
    assert out["flag"] is True


def test_prior_check_needs_labels():
    # EVM-31: only the silver-labelled set can be checked
    with pytest.raises(ValueError):
        m().prior_check(toy_table(), EPS_DEC)


# ---- report table (§8, 0002 changes 1 and 4) ----------------------------------------------
def report_table():
    """toy_table plus two time spans:
    s8 c6 ctc     Δ -0.2  -> digit;    ΔDEC -4 (agrees with CTC); CTC sentence digit
    s9 c7 decoder bpe_cross: span CE says digit, sentence CE says cardinal (+5) -> cardinal;
          CTC sentence loss says cardinal (information)
    """
    return toy_table() + [
        R("c6", "s8", -0.8, -1.0, fmt="time", dec_d=8.0, dec_c=12.0, sl_d=9.0, sl_c=11.0),
        R("c7", "s9", -0.5, -1.0, fmt="time", leak=True, bpe=True,
          dec_d=5.0, dec_c=9.0, dsent_d=40.0, dsent_c=35.0, sl_d=12.0, sl_c=10.0),
    ]


def summary(table=None, seed=0):
    return m().summarize(table or report_table(), EPS, EPS_DEC, n_resamples=200, seed=seed)


def test_summarize_has_every_format_and_overall():
    # EVM-13
    assert set(summary()) == {"price", "time", "overall"}


@pytest.mark.parametrize(
    ("group", "expected"),
    [
        ("price", (7, 1, 1, 1, 4, 1, 0)),
        ("time", (2, 1, 0, 0, 0, 0, 1)),
        ("overall", (9, 2, 1, 1, 4, 1, 1)),
    ],
)
def test_summarize_counts(group, expected):
    # EVM-14: n_spans counts all spans; flags, left-out spans and ties are counted
    s = summary()[group]
    keys = ("n_spans", "n_digit_leak", "n_latin_adjacent", "n_single_digit", "n_multi_span", "n_ties", "n_bpe_cross")
    assert tuple(s[k] for k in keys) == expected


@pytest.mark.parametrize(
    ("group", "combined", "ctc", "decoder"),
    [("price", 0.7, 0.625, 1.0), ("time", 0.5, 0.0, 1.0), ("overall", 4.5 / 7, 0.5, 1.0)],
)
def test_summarize_win_rates_combined_and_per_scorer(group, combined, ctc, decoder):
    # EVM-15 (0002 change 1)
    s = summary()[group]
    assert s["win_rate_cardinal"] == pytest.approx(combined)
    assert s["win_rate_digit"] == pytest.approx(1 - combined)
    assert s["win_rate_cardinal_ctc"] == pytest.approx(ctc)
    assert s["win_rate_cardinal_decoder"] == pytest.approx(decoder)


@pytest.mark.parametrize(
    ("group", "mean_ctc", "mean_dec"), [("price", 0.09, 4.0), ("time", -0.2, 5.0), ("overall", 0.032, 4.5)]
)
def test_summarize_mean_deltas(group, mean_ctc, mean_dec):
    # EVM-32
    s = summary()[group]
    assert s["mean_delta"] == pytest.approx(mean_ctc)
    assert s["mean_decoder_delta"] == pytest.approx(mean_dec)


def test_summarize_ctc_decoder_agreement():
    # EVM-33: price s1 s4 agree, s2 not -> 2/3; time s8 agrees -> 1; overall 3/4
    s = summary()
    assert s["price"]["scorer_agreement"] == pytest.approx(2 / 3)
    assert s["time"]["scorer_agreement"] == pytest.approx(1.0)
    assert s["overall"]["scorer_agreement"] == pytest.approx(3 / 4)
    assert ("c1", "s2") in s["price"]["scorer_disagreements"]


def test_summarize_agreement_per_scorer_and_ctc_sentence_info():
    # EVM-41 (cl. 7): price s1 s2 s5 agree, s4 not -> 3/4; time s8 s9 agree -> 1;
    # overall 5/6. The CTC-sentence info line: price s5 disagrees (0.0), time s9
    # agrees (1.0), overall 1/2.
    s = summary()
    assert s["price"]["agreement"] == pytest.approx(3 / 4)
    assert s["time"]["agreement"] == pytest.approx(1.0)
    assert s["overall"]["agreement"] == pytest.approx(5 / 6)
    assert s["price"]["info_decoder_vs_ctc_sentence"] == pytest.approx(0.0)
    assert s["time"]["info_decoder_vs_ctc_sentence"] == pytest.approx(1.0)
    assert s["overall"]["info_decoder_vs_ctc_sentence"] == pytest.approx(0.5)


def test_summarize_bpe_cross_share_two_ways():
    # EVM-42 (cl. 9): over all scored spans and over decoder-decided spans.
    # time: 1 of 2 spans, 1 of 1 decoder-decided; overall decoder-decided: s5, s9 -> 1/2.
    s = summary()
    assert s["time"]["bpe_cross_share_all"] == pytest.approx(0.5)
    assert s["time"]["bpe_cross_share_decoder"] == pytest.approx(1.0)
    assert s["price"]["bpe_cross_share_all"] == pytest.approx(0.0)
    assert s["price"]["bpe_cross_share_decoder"] == pytest.approx(0.0)
    assert s["overall"]["bpe_cross_share_decoder"] == pytest.approx(0.5)


def test_summarize_reports_both_flip_shares():
    # EVM-43 (cl. 10): price has no flips under either measure
    s = summary()["price"]
    assert s["per_char_flip_share"] == pytest.approx(0.0)
    assert s["decoder_mean_flip_share"] == pytest.approx(0.0)


CI_PAIRS = [(0.05, 1.0), (0.10, 2.0), (0.15, 3.0), (0.08, 1.5), (0.12, 2.5)]


def ci_table(n_clips: int = 10):
    """Every clip has one CTC-decided span (Δ 0.05-0.15) and one decoder-decided
    span (ΔDEC 1-3), so both means are defined in every bootstrap resample.

    The 5 (Δ, ΔDEC) pairs repeat, so with 10 clips the means stay 0.10 and 2.0.
    10 decoder-decided spans is the 0002 cl. 14 minimum for a defined mean ΔDEC CI
    (lead decision 1, Phase B of the eval build: the table had 5 and conflicted
    with cl. 14; the data changed, the assertions did not)."""
    t = []
    for i in range(n_clips):
        dlt, ddec = CI_PAIRS[i % len(CI_PAIRS)]
        t.append(R(f"k{i}", "a", -1.0, -1.0 + dlt))
        t.append(R(f"k{i}", "b", -1.0, -1.0, leak=True, dec_d=10.0 + ddec, dec_c=10.0))
    return t


def test_mean_deltas_have_separate_cis_and_are_never_combined():
    # EVM-44 (cl. 8): mean CTC Δ over CTC-decided spans and mean ΔDEC over
    # decoder-decided spans, each with its own bootstrap CI inside its own range
    s = summary(ci_table())["price"]
    assert s["mean_delta"] == pytest.approx(0.10)
    assert s["mean_decoder_delta"] == pytest.approx(2.0)
    lo, hi = s["mean_delta_ci"]
    assert 0.05 - 1e-9 <= lo <= hi <= 0.15 + 1e-9
    lo, hi = s["mean_decoder_delta_ci"]
    assert 1.0 - 1e-9 <= lo <= hi <= 3.0 + 1e-9


@pytest.mark.parametrize("n_decoder", [1, 5, 9])
def test_mean_decoder_delta_ci_is_undefined_below_10_decoder_spans(n_decoder):
    # EVM-45 (cl. 14): with fewer than 10 decoder-decided spans in a format the
    # mean ΔDEC CI is undefined; the mean itself and the CTC CI are still reported
    s = summary(ci_table(n_decoder))["price"]
    assert s["mean_decoder_delta_ci"] is None
    assert s["mean_decoder_delta_ci_defined"] is False
    assert s["mean_decoder_delta"] is not None
    assert s["mean_delta_ci"] is not None


def test_mean_decoder_delta_ci_is_defined_at_10_decoder_spans():
    # EVM-45b (cl. 14): exactly 10 decoder-decided spans is enough
    s = summary(ci_table(10))["price"]
    assert s["mean_decoder_delta_ci_defined"] is True
    assert s["mean_decoder_delta_ci"] is not None


def test_mean_decoder_delta_ci_counts_only_kept_decoder_spans():
    # EVM-45c (cl. 2, 14): 9 kept decoder-decided spans plus a latin_adjacent one
    # is still below 10, so the CI stays undefined
    t = ci_table(9) + [R("kx", "b", -1.0, -1.0, leak=True, latin=True, dec_d=12.0, dec_c=10.0)]
    s = summary(t)["price"]
    assert s["mean_decoder_delta_ci"] is None
    assert s["mean_decoder_delta_ci_defined"] is False


def test_bootstrap_skips_resamples_without_decoder_spans_and_reports_the_count():
    # EVM-46 (cl. 14): 10 decoder-decided spans in one clip among 20 clips. A
    # resample that misses that clip has no ΔDEC; it is skipped and counted, and
    # the CI comes from the rest. With a decoder span in every clip none is skipped.
    t = [R(f"k{i}", "a", -1.0, -0.9) for i in range(20)]
    t += [R("k0", f"b{j}", -1.0, -1.0, leak=True, dec_d=12.0, dec_c=10.0) for j in range(10)]
    s = m().summarize(t, EPS, EPS_DEC, n_resamples=200, seed=3)["price"]
    assert s["mean_decoder_delta_ci_defined"] is True
    assert 0 < s["mean_decoder_delta_ci_skipped"] < 200
    assert s["mean_decoder_delta_ci"] == pytest.approx((2.0, 2.0))
    full = summary(ci_table(10))["price"]
    assert full["mean_decoder_delta_ci_skipped"] == 0


def test_summarize_reports_latin_adjacent_separately():
    # EVM-34 (clarification 2): s6 is reported on its own (CTC says digit)
    assert summary()["price"]["latin_adjacent_win_rate_cardinal"] == pytest.approx(0.0)


def test_summarize_reports_confidence_intervals():
    # EVM-16: 95 % CIs for the win rate and the mean Δ
    s = summary()["price"]
    lo, hi = s["win_rate_cardinal_ci"]
    assert 0.0 <= lo <= hi <= 1.0
    lo, hi = s["mean_delta_ci"]
    assert lo <= hi


def test_summarize_lists_disagreements_with_clip_ids():
    # EVM-17: every span/sentence disagreement is listed with its clip id (§6)
    assert ("c3", "s4") in summary()["price"]["disagreements"]


def test_summarize_is_reproducible():
    # EVM-18
    assert summary(seed=7) == summary(seed=7)


def test_fleurs_and_tvspeech_are_never_pooled():
    # EVM-19 (§8)
    mixed = toy_table() + [R("t1", "s1", -1.0, -0.8, dataset="tvspeech", label="cardinal")]
    with pytest.raises(ValueError):
        m().summarize(mixed, EPS, EPS_DEC, n_resamples=50, seed=0)
