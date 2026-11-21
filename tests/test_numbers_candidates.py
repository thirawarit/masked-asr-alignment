"""Candidate generation, 0001 §3.4-3.6 and §4 (owner: thai-number-builder).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.numbers.candidates.digit_reading(digits: str) -> str
        "20" -> "สองศูนย์" (0 is ศูนย์; โอ is only a variant).
    @dataclass(frozen=True) class Candidate:
        reading: str      # "digit" / "cardinal" for the main pair; any other name for a variant
        main: bool        # True only for the main digit and cardinal candidates
        text: str         # the finished alignment target for the whole transcript
        span_start: int   # text[span_start:span_end] is the span reading, units included
        span_end: int
    make_candidates(text: str, span: Span, other_spans: Sequence[Span] = ()) -> list[Candidate]
        `text` is the prenormalize() output that `span` was detected in;
        `other_spans` are the transcript's other spans. In every candidate each
        other span is written in its cardinal reading, or kept as transcribed
        when it carries a silver label (TVSpeech) (0002 clarification 1).
        Phone cardinal: each dash/space group read as a cardinal, each leading 0
        as ศูนย์ (0002 clarification 4). Latin words are removed (clarification 3).
"""

from __future__ import annotations

import pytest
from pythainlp.util import num_to_thaiword

from _helpers import ARABIC_DIGITS, TARGET_CHARS, THAI_DIGITS, mod

SENTENCES = [
    "ราคา 20 บาท ครับ",
    "เวลา 10 นาฬิกา",
    "โทร 081-234-5678 นะ",
    "ปี 2567 นี้",
    "มีนักเรียน 25 คน",
    "ราคา ๒๐ บาท",
]


def build(text: str):
    prenorm = mod("numbers.normalize").prenormalize(text)
    spans = mod("numbers.spans").detect_spans(prenorm)
    assert len(spans) == 1, spans
    cands = mod("numbers.candidates").make_candidates(prenorm, spans[0])
    return prenorm, spans[0], cands


def main_pair(cands):
    main = [c for c in cands if c.main]
    by = {c.reading: c for c in main}
    return by["digit"], by["cardinal"]


def span_text(c) -> str:
    return c.text[c.span_start : c.span_end]


def left(c) -> str:
    return c.text[: c.span_start]


def right(c) -> str:
    return c.text[c.span_end :]


def test_digit_reading_table():
    # CAND-01
    dr = mod("numbers.candidates").digit_reading
    assert dr("0123456789") == "ศูนย์หนึ่งสองสามสี่ห้าหกเจ็ดแปดเก้า"
    assert dr("20") == "สองศูนย์"


@pytest.mark.parametrize("text", SENTENCES)
def test_exactly_one_main_digit_and_one_main_cardinal(text):
    # CAND-02 (§4 main comparison)
    _, _, cands = build(text)
    main = [c for c in cands if c.main]
    assert sorted(c.reading for c in main) == ["cardinal", "digit"]


@pytest.mark.parametrize(
    ("text", "digit_text", "cardinal_text"),
    [
        ("ราคา 20 บาท ครับ", "ราคาสองศูนย์บาทครับ", "ราคายี่สิบบาทครับ"),
        ("ราคา ๒๐ บาท", "ราคาสองศูนย์บาท", "ราคายี่สิบบาท"),
        ("เวลา 10 นาฬิกา", "เวลาหนึ่งศูนย์นาฬิกา", "เวลาสิบนาฬิกา"),
        ("ปี 2567 นี้", "ปีสองห้าหกเจ็ดนี้", "ปีสองพันห้าร้อยหกสิบเจ็ดนี้"),
        ("มีนักเรียน 25 คน", "มีนักเรียนสองห้าคน", "มีนักเรียนยี่สิบห้าคน"),
    ],
)
def test_main_candidate_texts(text, digit_text, cardinal_text):
    # CAND-03: hand-written expected targets (num_to_thaiword + digit table, §4;
    # spaces and punctuation removed, §3.4-3.5).
    _, _, cands = build(text)
    d, c = main_pair(cands)
    assert d.text == digit_text
    assert c.text == cardinal_text


@pytest.mark.parametrize(
    ("text", "digit_span", "cardinal_span"),
    [
        ("ราคา 20 บาท ครับ", "สองศูนย์บาท", "ยี่สิบบาท"),
        ("เวลา 10 นาฬิกา", "หนึ่งศูนย์นาฬิกา", "สิบนาฬิกา"),
        ("ปี 2567 นี้", "ปีสองห้าหกเจ็ด", "ปีสองพันห้าร้อยหกสิบเจ็ด"),
        ("มีนักเรียน 25 คน", "สองห้า", "ยี่สิบห้า"),
    ],
)
def test_span_offsets_cover_reading_and_units(text, digit_span, cardinal_span):
    # CAND-04: candidate offsets point at the span, unit words included (§4)
    _, _, cands = build(text)
    d, c = main_pair(cands)
    assert span_text(d) == digit_span
    assert span_text(c) == cardinal_span


@pytest.mark.parametrize("text", SENTENCES)
def test_candidates_differ_only_inside_the_span(text):
    # CAND-05: same left and right context for every candidate, variants included
    _, _, cands = build(text)
    assert len({left(c) for c in cands}) == 1
    assert len({right(c) for c in cands}) == 1


@pytest.mark.parametrize("text", SENTENCES)
def test_context_is_the_normalized_original(text):
    # CAND-06: outside the span the target is the finalized original transcript
    norm = mod("numbers.normalize")
    prenorm, span, cands = build(text)
    for c in cands:
        assert left(c) == norm.finalize_target(prenorm[: span.start])
        assert right(c) == norm.finalize_target(prenorm[span.end :])


@pytest.mark.parametrize("text", SENTENCES)
def test_candidate_offsets_are_valid(text):
    # CAND-07
    _, _, cands = build(text)
    for c in cands:
        assert 0 <= c.span_start < c.span_end <= len(c.text)


@pytest.mark.parametrize("text", SENTENCES)
def test_candidate_targets_are_fully_verbalized_and_in_vocab(text):
    # CAND-08: no digits, no space, no punctuation left; every character is a
    # model A symbol (§3.4-3.6, 0000 consequences). The phone dashes inside the
    # span are replaced by the reading (§3.4).
    _, _, cands = build(text)
    for c in cands:
        assert not any(ch in ARABIC_DIGITS or ch in THAI_DIGITS for ch in c.text)
        assert set(c.text) <= TARGET_CHARS, sorted(set(c.text) - TARGET_CHARS)


def test_phone_main_digit_reading_uses_suun():
    # CAND-09
    _, _, cands = build("โทร 081-234-5678 นะ")
    d, _ = main_pair(cands)
    assert span_text(d) == "ศูนย์แปดหนึ่งสองสามสี่ห้าหกเจ็ดแปด"


def test_zero_as_o_is_a_variant_not_main():
    # CAND-10: 0 read as โอ is generated but kept out of the main pair (§4)
    _, _, cands = build("โทร 081-234-5678 นะ")
    o_variants = [c for c in cands if "โอ" in span_text(c)]
    assert o_variants
    assert all(not c.main for c in o_variants)


def test_time_mong_variant_is_generated_but_not_main():
    # CAND-11: สิบโมง vs สิบนาฬิกา is the spec's own example (§4)
    _, _, cands = build("เวลา 10 นาฬิกา")
    mong = [c for c in cands if span_text(c) == "สิบโมง"]
    assert len(mong) == 1
    assert mong[0].main is False


def test_cardinal_reading_matches_pythainlp():
    # CAND-12: the cardinal number part is pythainlp num_to_thaiword (§4)
    _, _, cands = build("มีนักเรียน 25 คน")
    _, c = main_pair(cands)
    assert span_text(c) == num_to_thaiword(25)


# ---- 0002 clarifications -----------------------------------------------------------
def build_all(text: str, recovered: bool = False):
    """Candidates for every span of a transcript, passing the other spans."""
    prenorm = mod("numbers.normalize").prenormalize(text)
    sp = mod("numbers.spans")
    spans = sp.recover_spoken_spans(prenorm) if recovered else sp.detect_spans(prenorm)
    make = mod("numbers.candidates").make_candidates
    return spans, [make(prenorm, s, [o for o in spans if o is not s]) for s in spans]


def test_multi_span_other_spans_written_as_cardinal():
    # CAND-13 (clarification 1): FLEURS, other span in its cardinal reading in both candidates
    spans, per_span = build_all("ราคา 20 บาท เวลา 10 นาฬิกา")
    assert len(spans) == 2
    d1, c1 = main_pair(per_span[0])
    d2, c2 = main_pair(per_span[1])
    assert d1.text == "ราคาสองศูนย์บาทเวลาสิบนาฬิกา"
    assert c1.text == "ราคายี่สิบบาทเวลาสิบนาฬิกา"
    assert d2.text == "ราคายี่สิบบาทเวลาหนึ่งศูนย์นาฬิกา"
    assert c2.text == "ราคายี่สิบบาทเวลาสิบนาฬิกา"
    for cands in per_span:
        assert len({left(c) for c in cands}) == 1
        assert len({right(c) for c in cands}) == 1


def test_multi_span_tvspeech_other_spans_kept_as_transcribed():
    # CAND-14 (clarification 1): on TVSpeech the other span stays exactly as spoken
    spans, per_span = build_all("ราคายี่สิบบาทเวลาหนึ่งศูนย์นาฬิกา", recovered=True)
    assert len(spans) == 2
    d1, c1 = main_pair(per_span[0])
    assert d1.text == "ราคาสองศูนย์บาทเวลาหนึ่งศูนย์นาฬิกา"
    assert c1.text == "ราคายี่สิบบาทเวลาหนึ่งศูนย์นาฬิกา"
    d2, c2 = main_pair(per_span[1])
    assert d2.text == "ราคายี่สิบบาทเวลาหนึ่งศูนย์นาฬิกา"
    assert c2.text == "ราคายี่สิบบาทเวลาสิบนาฬิกา"


def test_two_date_spans_are_scored_separately():
    # CAND-15 (clarification 1): day and year are separate spans; the other one
    # is cardinal in the context
    spans, per_span = build_all("วันที่ 15 มกราคม 2567")
    assert len(spans) == 2
    d_day, c_day = main_pair(per_span[0])
    assert "สองพันห้าร้อยหกสิบเจ็ด" in right(d_day)
    assert right(d_day) == right(c_day)
    d_year, c_year = main_pair(per_span[1])
    assert "สิบห้า" in left(d_year)
    assert "สองห้าหกเจ็ด" in span_text(d_year)
    assert "สองพันห้าร้อยหกสิบเจ็ด" in span_text(c_year)


@pytest.mark.parametrize(
    ("text", "cardinal_span"),
    [
        ("โทร 081-234-5678 นะ", "ศูนย์แปดสิบเอ็ดสองร้อยสามสิบสี่ห้าพันหกร้อยเจ็ดสิบแปด"),
        ("โทร 02 123 4567 นะ", "ศูนย์สองหนึ่งร้อยยี่สิบสามสี่พันห้าร้อยหกสิบเจ็ด"),
    ],
)
def test_phone_cardinal_reads_each_group(text, cardinal_span):
    # CAND-16 (clarification 4): each dash or space group as a cardinal, each
    # leading 0 as ศูนย์ (081 -> ศูนย์แปดสิบเอ็ด)
    _, _, cands = build(text)
    _, c = main_pair(cands)
    assert span_text(c) == cardinal_span


def test_latin_words_removed_from_candidates():
    # CAND-17 (clarification 3): Latin removed, clip kept, targets in vocab
    _, span, cands = build("ผมซื้อ iPhone 15 วันนี้")
    assert span.latin_adjacent is True
    d, c = main_pair(cands)
    assert d.text == "ผมซื้อหนึ่งห้าวันนี้"
    assert c.text == "ผมซื้อสิบห้าวันนี้"
    for cand in cands:
        assert set(cand.text) <= TARGET_CHARS


def test_single_digit_main_readings_are_identical():
    # CAND-18 (clarification 4): why single-digit spans are left out
    _, span, cands = build("ราคา 5 บาท")
    assert span.single_digit is True
    d, c = main_pair(cands)
    assert d.text == c.text == "ราคาห้าบาท"
