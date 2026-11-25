"""Win rates, loss differences, ties, cross-checks and the report table.

0001 §6 and §8 as amended by 0002 (changes 1, 2, 4-6; clarifications 2, 7-16).

One `SpanResult` per scored span holds the main pair's scores:
- CTC (0001 §6): span score (mean best-path log-prob per frame over the common
  window W), per-character score and full-sentence CTC loss;
- decoder (0002 change 2): summed span cross-entropy, mean per span token and
  full-sentence cross-entropy.

Rules:
- Δ = span score(cardinal) - span score(digit); ΔDEC = CE(digit) - CE(cardinal),
  with the sentence CEs instead when the span is `bpe_cross` (0002 change 4).
  Positive means cardinal wins in both.
- A tie is |Δ| < ε (CTC) or |ΔDEC| < ε_dec (decoder), strict. A tie counts half a
  win for each reading.
- The deciding scorer is the decoder for `digit_leak` spans and CTC otherwise
  (0002 change 1); `SpanResult.scorer` must say so.
- Left-out spans: `latin_adjacent` and `single_digit`. They are never in win
  rates, agreement, the flip shares or silver accuracy (0002 cl. 2, 4). The
  latin_adjacent win rate is reported on its own.
- A rate with nothing to count is None (never NaN, so summaries compare equal).
"""

from __future__ import annotations

import statistics as _stats
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable, Iterable, Sequence

import numpy as np

from masked_asr_alignment.constants import BOOTSTRAP_SEED, CI_LEVEL, N_BOOTSTRAP, PRIOR_GAP_POINTS
from masked_asr_alignment.eval.bootstrap import bootstrap_replicates, count_skipped, percentile_ci

__all__ = [
    "SpanResult",
    "delta",
    "decoder_delta",
    "span_winner",
    "winner",
    "sentence_winner",
    "decoder_sentence_winner",
    "win_rates",
    "mean_delta",
    "mean_decoder_delta",
    "agreement",
    "decoder_vs_ctc_sentence",
    "scorer_agreement",
    "per_char_flip_share",
    "decoder_mean_flip_share",
    "silver_accuracy",
    "prior_check",
    "summarize",
    "MIN_DECODER_SPANS_FOR_CI",
]

DIGIT = "digit"
CARDINAL = "cardinal"
TIE = "tie"
CTC = "ctc"
DECODER = "decoder"
FORMAT_ORDER = ("price", "time", "phone", "date", "plain")

# 0002 cl. 14: with fewer decoder-decided spans than this in a group, the mean
# ΔDEC CI is reported as undefined (None).
MIN_DECODER_SPANS_FOR_CI = 10


@dataclass(frozen=True)
class SpanResult:
    """The main digit/cardinal pair of one span, with both scorers' values."""

    dataset: str
    clip_id: str
    span_id: str
    format: str
    span_score_digit: float
    span_score_cardinal: float
    per_char_digit: float
    per_char_cardinal: float
    sentence_loss_digit: float
    sentence_loss_cardinal: float
    digit_leak: bool = False
    latin_adjacent: bool = False
    multi_span: bool = False
    single_digit: bool = False
    label: str | None = None
    scorer: str = CTC
    dec_ce_digit: float | None = None
    dec_ce_cardinal: float | None = None
    dec_sentence_ce_digit: float | None = None
    dec_sentence_ce_cardinal: float | None = None
    dec_mean_ce_digit: float | None = None
    dec_mean_ce_cardinal: float | None = None
    bpe_cross: bool = False

    def __post_init__(self) -> None:
        expected = DECODER if self.digit_leak else CTC
        if self.scorer != expected:
            raise ValueError(
                f"{self.clip_id}/{self.span_id}: scorer {self.scorer!r} but digit_leak={self.digit_leak} "
                f"requires {expected!r} (0002 change 1)"
            )
        if self.label not in (None, DIGIT, CARDINAL):
            raise ValueError(f"{self.clip_id}/{self.span_id}: unknown label {self.label!r}")


# --------------------------------------------------------------------------- #
# Δ, winners
# --------------------------------------------------------------------------- #
def delta(r: SpanResult) -> float:
    """CTC Δ = span score(cardinal) - span score(digit); positive means cardinal."""
    return r.span_score_cardinal - r.span_score_digit


def decoder_delta(r: SpanResult) -> float:
    """ΔDEC = CE(digit) - CE(cardinal); sentence CEs instead when `bpe_cross`."""
    if r.bpe_cross:
        d, c = r.dec_sentence_ce_digit, r.dec_sentence_ce_cardinal
    else:
        d, c = r.dec_ce_digit, r.dec_ce_cardinal
    if d is None or c is None:
        raise ValueError(f"{r.clip_id}/{r.span_id}: no decoder scores")
    return d - c


def span_winner(d: float, eps: float) -> str:
    """"tie" if |d| < eps (strict), else "cardinal" for d > 0 and "digit" for d < 0."""
    if abs(d) < eps:
        return TIE
    return CARDINAL if d > 0 else DIGIT


def winner(r: SpanResult, eps: float, eps_dec: float) -> str:
    """The winner by the span's own scorer (0002 change 1)."""
    if r.scorer == DECODER:
        return span_winner(decoder_delta(r), eps_dec)
    return span_winner(delta(r), eps)


def _lower_wins(loss_digit: float | None, loss_cardinal: float | None) -> str:
    if loss_digit is None or loss_cardinal is None:
        raise ValueError("missing sentence-level loss")
    if loss_cardinal < loss_digit:
        return CARDINAL
    if loss_digit < loss_cardinal:
        return DIGIT
    return TIE  # exactly equal; such spans are left out of the agreement checks


def sentence_winner(r: SpanResult) -> str:
    """The lower full-sentence CTC loss wins (0001 §6 cross-check)."""
    return _lower_wins(r.sentence_loss_digit, r.sentence_loss_cardinal)


def decoder_sentence_winner(r: SpanResult) -> str:
    """The lower full-sentence decoder CE wins (0002 cl. 7)."""
    return _lower_wins(r.dec_sentence_ce_digit, r.dec_sentence_ce_cardinal)


def _sign_winner(d: float) -> str:
    return CARDINAL if d > 0 else DIGIT if d < 0 else TIE


def _left_out(r: SpanResult) -> bool:
    return r.latin_adjacent or r.single_digit


def _kept(results: Iterable[SpanResult]) -> list[SpanResult]:
    return [r for r in results if not _left_out(r)]


def _has_decoder(r: SpanResult) -> bool:
    return None not in (r.dec_ce_digit, r.dec_ce_cardinal) or (
        r.bpe_cross and None not in (r.dec_sentence_ce_digit, r.dec_sentence_ce_cardinal)
    )


def _rate(hits: int, n: int) -> float | None:
    return hits / n if n else None


# --------------------------------------------------------------------------- #
# Win rates and mean differences
# --------------------------------------------------------------------------- #
def _cardinal_share(rows: Sequence[SpanResult], eps: float, eps_dec: float) -> float | None:
    if not rows:
        return None
    points = 0.0
    for r in rows:
        w = winner(r, eps, eps_dec)
        points += 1.0 if w == CARDINAL else 0.5 if w == TIE else 0.0
    return points / len(rows)


def win_rates(
    results: Sequence[SpanResult], eps: float, eps_dec: float, scorer: str | None = None
) -> dict[str, float | None]:
    """{"cardinal", "digit"} win rates; ties count half; left-out spans excluded.

    `scorer=None` is the combined main win rate (digit_leak spans included,
    decided by the decoder); "ctc" or "decoder" restricts to that scorer's spans.
    """
    if scorer not in (None, CTC, DECODER):
        raise ValueError(f"unknown scorer {scorer!r}")
    rows = [r for r in _kept(results) if scorer is None or r.scorer == scorer]
    c = _cardinal_share(rows, eps, eps_dec)
    return {CARDINAL: c, DIGIT: None if c is None else 1.0 - c}


def _ctc_deltas(results: Iterable[SpanResult]) -> list[float]:
    return [delta(r) for r in _kept(results) if r.scorer == CTC]


def _decoder_deltas(results: Iterable[SpanResult]) -> list[float]:
    return [decoder_delta(r) for r in _kept(results) if r.scorer == DECODER]


def _mean(xs: Sequence[float]) -> float | None:
    return float(np.mean(xs)) if xs else None


def _median(xs: Sequence[float]) -> float | None:
    return float(_stats.median(xs)) if xs else None


def mean_delta(results: Sequence[SpanResult]) -> float | None:
    """Mean CTC Δ over CTC-decided spans (ties included, left-out spans excluded)."""
    return _mean(_ctc_deltas(results))


def mean_decoder_delta(results: Sequence[SpanResult]) -> float | None:
    """Mean ΔDEC over decoder-decided spans; never combined with the CTC mean (cl. 8)."""
    return _mean(_decoder_deltas(results))


# --------------------------------------------------------------------------- #
# Cross-checks
# --------------------------------------------------------------------------- #
Pairs = list[tuple[str, str]]


def _compare_n(rows: Iterable[tuple[SpanResult, str, str]]) -> tuple[float | None, Pairs, int]:
    """(agreement rate, disagreeing (clip, span) pairs, number compared); ties are skipped."""
    n = agree = 0
    dis: Pairs = []
    for r, a, b in rows:
        if TIE in (a, b):
            continue
        n += 1
        if a == b:
            agree += 1
        else:
            dis.append((r.clip_id, r.span_id))
    return _rate(agree, n), dis, n


def _compare(rows: Iterable[tuple[SpanResult, str, str]]) -> tuple[float | None, Pairs]:
    rate, dis, _ = _compare_n(rows)
    return rate, dis


def _agreement_rows(results: Iterable[SpanResult], eps: float, eps_dec: float) -> list:
    rows = []
    for r in _kept(results):
        sent = decoder_sentence_winner(r) if r.scorer == DECODER else sentence_winner(r)
        rows.append((r, winner(r, eps, eps_dec), sent))
    return rows


def _scorer_rows(results: Iterable[SpanResult], eps: float, eps_dec: float) -> list:
    return [
        (r, span_winner(delta(r), eps), span_winner(decoder_delta(r), eps_dec))
        for r in _kept(results)
        if r.scorer == CTC and _has_decoder(r)
    ]


def _info_rows(results: Iterable[SpanResult], eps: float, eps_dec: float) -> list:
    return [(r, winner(r, eps, eps_dec), sentence_winner(r)) for r in _kept(results) if r.scorer == DECODER]


def agreement(results: Sequence[SpanResult], eps: float, eps_dec: float) -> tuple[float | None, Pairs]:
    """Span winner vs the sentence winner of the same scorer (0002 cl. 7, 12).

    CTC-decided spans are checked against the CTC sentence loss, decoder-decided
    spans against the decoder sentence CE. Only the deciding scorer's tie
    excludes a span; left-out spans are excluded.
    """
    return _compare(_agreement_rows(results, eps, eps_dec))


def decoder_vs_ctc_sentence(
    results: Sequence[SpanResult], eps: float, eps_dec: float
) -> tuple[float | None, Pairs]:
    """Information only (cl. 7): decoder-decided winners vs the CTC sentence-loss winner."""
    return _compare(_info_rows(results, eps, eps_dec))


def scorer_agreement(results: Sequence[SpanResult], eps: float, eps_dec: float) -> tuple[float | None, Pairs]:
    """CTC vs decoder winner on clean (CTC-decided) spans; either scorer's tie excludes (cl. 10)."""
    return _compare(_scorer_rows(results, eps, eps_dec))


def _ctc_flip_rows(results: Iterable[SpanResult], eps: float) -> list[tuple[str, str]]:
    out = []
    for r in _kept(results):
        if r.scorer != CTC:
            continue
        main = span_winner(delta(r), eps)
        if main == TIE:
            continue
        out.append((main, _sign_winner(r.per_char_cardinal - r.per_char_digit)))
    return out


def per_char_flip_share(results: Sequence[SpanResult], eps: float) -> float | None:
    """Share of CTC-decided, non-tied spans whose per-character winner (sign only) differs (cl. 2)."""
    rows = _ctc_flip_rows(results, eps)
    return _rate(sum(a != b for a, b in rows), len(rows))


def _decoder_flip_rows(results: Iterable[SpanResult], eps_dec: float) -> tuple[list[tuple[str, str]], int]:
    out = []
    n_bpe = 0
    for r in _kept(results):
        if r.scorer != DECODER:
            continue
        if r.bpe_cross:  # cl. 15: decided by the sentence CE, nothing span-based to flip against
            n_bpe += 1
            continue
        main = span_winner(decoder_delta(r), eps_dec)
        if main == TIE:
            continue
        if r.dec_mean_ce_digit is None or r.dec_mean_ce_cardinal is None:
            raise ValueError(f"{r.clip_id}/{r.span_id}: no decoder mean-per-token scores")
        out.append((main, _sign_winner(r.dec_mean_ce_digit - r.dec_mean_ce_cardinal)))
    return out, n_bpe


def decoder_mean_flip_share(results: Sequence[SpanResult], eps_dec: float) -> float | None:
    """Share of decoder-decided spans whose mean-per-token winner (sign only) differs (cl. 10, 15).

    Decoder ties, left-out spans and `bpe_cross` spans are excluded.
    """
    rows, _ = _decoder_flip_rows(results, eps_dec)
    return _rate(sum(a != b for a, b in rows), len(rows))


def silver_accuracy(results: Sequence[SpanResult], eps: float, eps_dec: float) -> float | None:
    """Share of labelled spans whose winner (own scorer) equals the silver label.

    Ties, left-out spans and unlabelled spans are excluded.
    """
    n = right = 0
    for r in _kept(results):
        if r.label is None:
            continue
        w = winner(r, eps, eps_dec)
        if w == TIE:
            continue
        n += 1
        right += w == r.label
    return _rate(right, n)


def prior_check(
    results: Sequence[SpanResult], eps_dec: float, max_gap_points: float = PRIOR_GAP_POINTS
) -> dict:
    """0002 change 6: the decoder's silver accuracy on digit- vs cardinal-spoken spans.

    Uses the decoder's decision for every kept span (whichever scorer decides
    the main win rate); decoder ties and left-out spans are excluded.
    `gap_points` = (cardinal-spoken minus digit-spoken accuracy) x 100, and
    `flag` is `gap_points > max_gap_points`, compared exactly. If either group
    is empty the check is undefined: the gap and `flag` are None.
    Raises ValueError if any result has no label.
    """
    unlabelled = [(r.clip_id, r.span_id) for r in results if r.label is None]
    if unlabelled:
        raise ValueError(f"prior check needs silver labels; {len(unlabelled)} spans have none, e.g. {unlabelled[0]}")
    n = {DIGIT: 0, CARDINAL: 0}
    right = {DIGIT: 0, CARDINAL: 0}
    for r in _kept(results):
        w = span_winner(decoder_delta(r), eps_dec)
        if w == TIE:
            continue
        n[r.label] += 1
        right[r.label] += w == r.label
    acc = {k: (Fraction(right[k], n[k]) if n[k] else None) for k in n}
    if acc[DIGIT] is None or acc[CARDINAL] is None:
        gap = None
    else:
        gap = (acc[CARDINAL] - acc[DIGIT]) * 100
    return {
        "accuracy_digit_spoken": None if acc[DIGIT] is None else float(acc[DIGIT]),
        "accuracy_cardinal_spoken": None if acc[CARDINAL] is None else float(acc[CARDINAL]),
        "n_digit_spoken": n[DIGIT],
        "n_cardinal_spoken": n[CARDINAL],
        "gap_points": None if gap is None else float(gap),
        "max_gap_points": float(max_gap_points),
        "flag": None if gap is None else bool(gap > Fraction(max_gap_points)),
    }


# --------------------------------------------------------------------------- #
# Report table
# --------------------------------------------------------------------------- #
def _boot(
    rows: Sequence[SpanResult],
    stat: Callable[[Sequence[SpanResult]], float | None],
    n_resamples: int,
    seed: int,
) -> tuple[tuple[float, float] | None, int]:
    if not rows or stat(rows) is None:
        return None, 0
    reps = bootstrap_replicates(rows, stat, n_resamples=n_resamples, seed=seed)
    return percentile_ci(reps, CI_LEVEL), count_skipped(reps)


def _group_summary(
    rows: Sequence[SpanResult], eps: float, eps_dec: float, n_resamples: int, seed: int
) -> dict:
    kept = _kept(rows)
    ctc_rows = [r for r in kept if r.scorer == CTC]
    dec_rows = [r for r in kept if r.scorer == DECODER]
    scored = [r for r in rows if not r.single_digit]  # every span the decoder scores (cl. 13)
    scored_dec = [r for r in scored if r.scorer == DECODER]
    latin = [r for r in rows if r.latin_adjacent and not r.single_digit]
    winners = [winner(r, eps, eps_dec) for r in kept]

    w_all = win_rates(rows, eps, eps_dec)
    agr, dis, n_agr = _compare_n(_agreement_rows(rows, eps, eps_dec))
    info, info_dis, n_info = _compare_n(_info_rows(rows, eps, eps_dec))
    sagr, sdis, n_sagr = _compare_n(_scorer_rows(rows, eps, eps_dec))
    ctc_d, dec_d = _ctc_deltas(rows), _decoder_deltas(rows)
    flip_rows = _ctc_flip_rows(rows, eps)
    dflip_rows, n_dflip_bpe = _decoder_flip_rows(rows, eps_dec)

    win_ci, win_skip = _boot(kept, lambda t: _cardinal_share(_kept(t), eps, eps_dec), n_resamples, seed)
    md_ci, md_skip = _boot(kept, mean_delta, n_resamples, seed)
    if len(dec_rows) >= MIN_DECODER_SPANS_FOR_CI:
        mdd_ci, mdd_skip = _boot(kept, mean_decoder_delta, n_resamples, seed)
        mdd_defined = mdd_ci is not None
    else:  # 0002 cl. 14
        mdd_ci, mdd_skip, mdd_defined = None, 0, False

    labelled = [r for r in kept if r.label is not None]
    silver_n = sum(1 for r in labelled if winner(r, eps, eps_dec) != TIE)

    return {
        # counts
        "n_clips": len({r.clip_id for r in rows}),
        "n_spans": len(rows),
        "n_digit_leak": sum(r.digit_leak for r in rows),
        "n_latin_adjacent": sum(r.latin_adjacent for r in rows),
        "n_single_digit": sum(r.single_digit for r in rows),
        "n_multi_span": sum(r.multi_span for r in rows),
        "n_ties": sum(w == TIE for w in winners),
        "n_ties_ctc": sum(w == TIE for r, w in zip(kept, winners) if r.scorer == CTC),
        "n_ties_decoder": sum(w == TIE for r, w in zip(kept, winners) if r.scorer == DECODER),
        "n_bpe_cross": sum(r.bpe_cross for r in rows),
        "n_main": len(kept),
        "n_main_clips": len({r.clip_id for r in kept}),
        "n_ctc_decided": len(ctc_rows),
        "n_decoder_decided": len(dec_rows),
        # win rates (0002 change 1)
        "win_rate_cardinal": w_all[CARDINAL],
        "win_rate_digit": w_all[DIGIT],
        "win_rate_cardinal_ci": win_ci,
        "win_rate_cardinal_ci_skipped": win_skip,
        "win_rate_cardinal_ctc": win_rates(rows, eps, eps_dec, scorer=CTC)[CARDINAL],
        "win_rate_cardinal_decoder": win_rates(rows, eps, eps_dec, scorer=DECODER)[CARDINAL],
        # mean differences, each with its own CI (cl. 8, 14)
        "mean_delta": _mean(ctc_d),
        "median_delta": _median(ctc_d),
        "mean_delta_ci": md_ci,
        "mean_delta_ci_skipped": md_skip,
        "mean_decoder_delta": _mean(dec_d),
        "median_decoder_delta": _median(dec_d),
        "mean_decoder_delta_ci": mdd_ci,
        "mean_decoder_delta_ci_defined": mdd_defined,
        "mean_decoder_delta_ci_skipped": mdd_skip,
        # cross-checks (cl. 7, 10, 12)
        "agreement": agr,
        "n_agreement": n_agr,
        "disagreements": dis,
        "info_decoder_vs_ctc_sentence": info,
        "info_decoder_vs_ctc_sentence_disagreements": info_dis,
        "n_info_decoder_vs_ctc_sentence": n_info,
        "scorer_agreement": sagr,
        "n_scorer_agreement": n_sagr,
        "scorer_disagreements": sdis,
        # bpe_cross share two ways (cl. 9, 13)
        "bpe_cross_share_all": _rate(sum(r.bpe_cross for r in scored), len(scored)),
        "n_scored_by_decoder": len(scored),
        "bpe_cross_share_decoder": _rate(sum(r.bpe_cross for r in scored_dec), len(scored_dec)),
        # sensitivity (cl. 2, 10, 15)
        "per_char_flip_share": _rate(sum(a != b for a, b in flip_rows), len(flip_rows)),
        "n_per_char_flip": len(flip_rows),
        "decoder_mean_flip_share": _rate(sum(a != b for a, b in dflip_rows), len(dflip_rows)),
        "n_decoder_mean_flip": len(dflip_rows),
        "n_decoder_mean_flip_bpe_cross_excluded": n_dflip_bpe,
        # left-out spans reported on their own (cl. 2)
        "latin_adjacent_win_rate_cardinal": _cardinal_share(latin, eps, eps_dec),
        "n_latin_adjacent_scored": len(latin),
        # TVSpeech silver labels (§8)
        "silver_accuracy": silver_accuracy(rows, eps, eps_dec),
        "n_silver": silver_n,
    }


def summarize(
    results: Sequence[SpanResult],
    eps: float,
    eps_dec: float,
    n_resamples: int = N_BOOTSTRAP,
    seed: int = BOOTSTRAP_SEED,
) -> dict[str, dict]:
    """The §8 report table: one entry per format present, plus "overall".

    Every CI is a percentile bootstrap over clips with `n_resamples` and `seed`.
    Resamples where a statistic has no value are skipped and counted
    (`*_ci_skipped`). The mean ΔDEC CI is None with fewer than
    MIN_DECODER_SPANS_FOR_CI decoder-decided spans (cl. 14). Raises ValueError
    if the results mix datasets (FLEURS and TVSpeech are never pooled) or are empty.
    """
    rows = list(results)
    if not rows:
        raise ValueError("no results to summarize")
    datasets = sorted({r.dataset for r in rows})
    if len(datasets) != 1:
        raise ValueError(f"results mix datasets {datasets}; each dataset is summarized on its own (0001 §8)")
    present = {r.format for r in rows}
    formats = [f for f in FORMAT_ORDER if f in present] + sorted(present - set(FORMAT_ORDER))
    out = {
        f: _group_summary([r for r in rows if r.format == f], eps, eps_dec, n_resamples, seed) for f in formats
    }
    out["overall"] = _group_summary(rows, eps, eps_dec, n_resamples, seed)
    return out
