"""Variant comparison rule and the `variant_best` flag (0005 §3, §6; amends 0001 §4 and §8).

Inputs are score records as written to `scores.jsonl` (`run_io.read_score_records`),
because `metrics.SpanResult` holds only the main pair. Each record's own
`bpe_cross` says whether that candidate has a token crossing the span edge, and
`scorer` is the span's deciding scorer (0002 change 1).

Rule 1, the comparison (0005 §3.1, §6.1, §6.2):
- each variant is compared with one main reading: cardinal-family variants
  (`cardinal_*`) with the main cardinal, `digit_o` with the main digit;
- the span's deciding scorer gives the measure and the tie threshold:
  - CTC: the span score (mean per frame over the main pair's W, 0002 cl. 5), ε;
    `margin` = variant - main;
  - decoder: the summed span CE, ε_dec; the sentence CE instead when ANY of the
    three readings (the variant, the main cardinal, the main digit) has a
    crossing token (§6.1; 0002 cl. 16); `margin` = main - variant;
- |margin| <= threshold is a tie: a margin exactly at the threshold is not a
  variant win (§6.2, "by more than");
- a variant with no decoder score on a decoder-decided span is skipped (no
  comparison, cannot flag) and counted (`n_variants_skipped_no_decoder`, §6.2).
  On a CTC-decided span such a variant is compared by CTC and not counted;
- no CIs.

Rule 2, the flag (0005 §3.2): a scored span is `variant_best` when at least one
variant beats the better of the two main readings by more than the threshold,
under the rule-1 measure. The flag changes no main figure or CI; it is reported
per format and overall as a count and share (over `n_main`, and the
`latin_adjacent` share over the `latin_adjacent` count, §6.3).

Interface: docs/quality/catalog.md, "0005 §3".
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from masked_asr_alignment.eval.metrics import CARDINAL, CTC, DECODER, DIGIT, FORMAT_ORDER, TIE

__all__ = [
    "paired_main",
    "VariantComparison",
    "compare_variants",
    "variant_best_spans",
    "summarize_variant_best",
]

VARIANT = "variant"
MAIN = "main"
SPAN_SCORE = "span_score"
DEC_SPAN_CE = "dec_span_ce"
DEC_SENTENCE_CE = "dec_sentence_ce"

Record = Mapping[str, Any]
SpanKey = tuple[str, str, str]  # (dataset, clip_id, span_id)


def paired_main(reading: str) -> str:
    """The main reading a variant is compared with (0005 §3.1).

    "cardinal" for a cardinal-family variant (a name starting "cardinal_"),
    "digit" for `digit_o`. ValueError for a main reading or any other name.
    """
    if isinstance(reading, str):
        if reading.startswith(CARDINAL + "_") and len(reading) > len(CARDINAL) + 1:
            return CARDINAL
        if reading == "digit_o":
            return DIGIT
    raise ValueError(f"{reading!r} is not a variant reading with a comparison rule (0005 §3.1)")


@dataclass(frozen=True)
class VariantComparison:
    """One variant against its paired main reading, under the deciding scorer (rule 1)."""

    dataset: str
    clip_id: str
    span_id: str
    format: str
    reading: str
    main_reading: str
    scorer: str
    measure: str
    margin: float
    outcome: str
    latin_adjacent: bool


@dataclass(frozen=True)
class _Span:
    key: SpanKey
    format: str
    scorer: str
    latin_adjacent: bool
    single_digit: bool
    digit: Record
    cardinal: Record
    variants: tuple[Record, ...]


@dataclass(frozen=True)
class _Judged:
    """A compared variant: its rule-1 comparison and whether it beats both main readings."""

    comparison: VariantComparison
    beats_both: bool


# --------------------------------------------------------------------------- #
# Records -> spans
# --------------------------------------------------------------------------- #
def _spans(records: Iterable[Record]) -> list[_Span]:
    """The scored spans in first-appearance order; refuses mixed datasets and
    spans without exactly one main digit and one main cardinal record."""
    rows = list(records)
    if not rows:
        raise ValueError("no score records")
    datasets = sorted({str(r["dataset"]) for r in rows})
    if len(datasets) != 1:
        raise ValueError(f"records mix datasets {datasets}; each dataset is reported on its own (0001 §8)")
    mains: dict[SpanKey, dict[str, Record]] = {}
    variants: dict[SpanKey, list[Record]] = {}
    order: list[SpanKey] = []
    for r in rows:
        key = (str(r["dataset"]), str(r["clip_id"]), str(r["span_id"]))
        if key not in mains:
            mains[key] = {}
            variants[key] = []
            order.append(key)
        if r["main"]:
            if r["reading"] not in (DIGIT, CARDINAL):
                raise ValueError(f"{key}: unknown main reading {r['reading']!r}")
            if r["reading"] in mains[key]:
                raise ValueError(f"{key}: two main {r['reading']!r} records")
            mains[key][r["reading"]] = r
        else:
            variants[key].append(r)
    out = []
    for key in order:
        slot = mains[key]
        if set(slot) != {DIGIT, CARDINAL}:
            raise ValueError(
                f"{key}: main readings {sorted(slot)}; a span needs its main digit and main cardinal record"
            )
        d, c = slot[DIGIT], slot[CARDINAL]
        for k in ("format", "scorer", "latin_adjacent"):
            if d.get(k) != c.get(k):
                raise ValueError(f"{key}: digit and cardinal records differ on {k!r}")
        scorer = d["scorer"]
        if scorer not in (CTC, DECODER):
            raise ValueError(f"{key}: unknown scorer {scorer!r}")
        out.append(
            _Span(
                key=key,
                format=str(d["format"]),
                scorer=scorer,
                latin_adjacent=bool(d.get("latin_adjacent", False)),
                single_digit=bool(d.get("single_digit", False)),
                digit=d,
                cardinal=c,
                variants=tuple(variants[key]),
            )
        )
    return out


# --------------------------------------------------------------------------- #
# Rule 1 and rule 2 for one variant
# --------------------------------------------------------------------------- #
def _value(rec: Record, measure: str, key: SpanKey) -> float:
    v = rec.get(measure)
    if v is None:
        raise ValueError(f"{key}: main {rec['reading']!r} record has no {measure!r}")
    return float(v)


def _judge(span: _Span, var: Record, eps: float, eps_dec: float) -> _Judged | None:
    """Rule 1 and the rule-2 test for one variant; None when it is skipped (§6.2)."""
    reading = str(var["reading"])
    main_reading = paired_main(reading)
    paired = span.cardinal if main_reading == CARDINAL else span.digit
    if span.scorer == CTC:
        measure, threshold = SPAN_SCORE, eps
        if var.get(measure) is None:
            raise ValueError(f"{span.key}: variant {reading!r} has no {measure!r}")
        v = float(var[measure])
        margin = v - _value(paired, measure, span.key)
        best_main = max(_value(span.digit, measure, span.key), _value(span.cardinal, measure, span.key))
        beats_both = v - best_main > threshold
    else:
        crosses = any(bool(r.get("bpe_cross")) for r in (var, span.digit, span.cardinal))  # §6.1
        measure = DEC_SENTENCE_CE if crosses else DEC_SPAN_CE
        threshold = eps_dec
        if var.get(measure) is None:
            return None  # no decoder score on a decoder-decided span: skipped and counted (§6.2)
        v = float(var[measure])
        margin = _value(paired, measure, span.key) - v
        best_main = min(_value(span.digit, measure, span.key), _value(span.cardinal, measure, span.key))
        beats_both = best_main - v > threshold
    if abs(margin) <= threshold:  # exactly at the threshold is a tie (§6.2)
        outcome = TIE
    else:
        outcome = VARIANT if margin > 0 else MAIN
    dataset, clip_id, span_id = span.key
    comp = VariantComparison(
        dataset=dataset,
        clip_id=clip_id,
        span_id=span_id,
        format=span.format,
        reading=reading,
        main_reading=main_reading,
        scorer=span.scorer,
        measure=measure,
        margin=margin,
        outcome=outcome,
        latin_adjacent=span.latin_adjacent,
    )
    return _Judged(comp, beats_both)


def _judge_span(span: _Span, eps: float, eps_dec: float) -> tuple[list[_Judged], int]:
    judged, skipped = [], 0
    for var in span.variants:
        j = _judge(span, var, eps, eps_dec)
        if j is None:
            skipped += 1
        else:
            judged.append(j)
    return judged, skipped


# --------------------------------------------------------------------------- #
# Public functions
# --------------------------------------------------------------------------- #
def compare_variants(records: Sequence[Record], eps: float, eps_dec: float) -> list[VariantComparison]:
    """Rule 1: one comparison per variant record (main False), in record order.

    A variant with no decoder score on a decoder-decided span is skipped
    (0005 §6.2). No CI. Raises ValueError for records of more than one dataset
    and for a span without its main digit and main cardinal record.
    """
    out = []
    for span in _spans(records):
        judged, _ = _judge_span(span, eps, eps_dec)
        out.extend(j.comparison for j in judged)
    return out


def _flagged(span: _Span, eps: float, eps_dec: float) -> tuple[bool, int]:
    judged, skipped = _judge_span(span, eps, eps_dec)
    return any(j.beats_both for j in judged), skipped


def variant_best_spans(records: Sequence[Record], eps: float, eps_dec: float) -> list[tuple[str, str]]:
    """Rule 2: every flagged scored span, `latin_adjacent` ones included, each once,
    as (clip_id, span_id) in record order. A variant has to beat the better of the
    two main readings by more than ε (CTC) or ε_dec (decoder)."""
    out = []
    for span in _spans(records):
        if span.single_digit:  # never scored (0002 cl. 4)
            continue
        flag, _ = _flagged(span, eps, eps_dec)
        if flag:
            out.append((span.key[1], span.key[2]))
    return out


def _row(spans: Sequence[tuple[_Span, bool, int]]) -> dict:
    main = [(s, f) for s, f, _ in spans if not s.latin_adjacent and not s.single_digit]
    latin = [(s, f) for s, f, _ in spans if s.latin_adjacent and not s.single_digit]
    main_flag = [[s.key[1], s.key[2]] for s, f in main if f]
    latin_flag = [[s.key[1], s.key[2]] for s, f in latin if f]
    return {
        "n_main": len(main),
        "n_variant_best": len(main_flag),
        "variant_best_share": len(main_flag) / len(main) if main else None,
        "variant_best_spans": main_flag,
        "n_latin_adjacent": len(latin),
        "n_variant_best_latin_adjacent": len(latin_flag),
        "variant_best_share_latin_adjacent": len(latin_flag) / len(latin) if latin else None,
        "variant_best_latin_adjacent_spans": latin_flag,
        "n_variants_skipped_no_decoder": sum(k for _, _, k in spans),
    }


def summarize_variant_best(records: Sequence[Record], eps: float, eps_dec: float) -> dict[str, dict]:
    """The `variant_best` table: the rows of `metrics.summarize` (each format
    present, in its order, plus "overall").

    Per row: n_main, n_variant_best, variant_best_share (over n_main),
    variant_best_spans, n_latin_adjacent, n_variant_best_latin_adjacent,
    variant_best_share_latin_adjacent (over n_latin_adjacent),
    variant_best_latin_adjacent_spans, n_variants_skipped_no_decoder. Shares are
    None when the denominator is 0; span lists hold [clip_id, span_id]. No CI.
    Raises ValueError like `compare_variants`.
    """
    judged = []
    for span in _spans(records):
        flag, skipped = _flagged(span, eps, eps_dec)
        judged.append((span, flag, skipped))
    present = {s.format for s, _, _ in judged}
    formats = [f for f in FORMAT_ORDER if f in present] + sorted(present - set(FORMAT_ORDER))
    out = {f: _row([x for x in judged if x[0].format == f]) for f in formats}
    out["overall"] = _row(judged)
    return out
