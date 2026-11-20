"""Span detection, 0001 §3.7 and §4 (owner: thai-number-builder).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.numbers.spans.FORMATS == ("price", "time", "phone", "date", "plain")
    @dataclass(frozen=True) class Span:
        start: int; end: int    # offsets into the text passed in; text[start:end] == span.text
        text: str               # the number plus its unit words (§4)
        format: str             # one of FORMATS
        value: str              # the number as Arabic digits, e.g. "20", "2567"
        latin_adjacent: bool    # §3.7
        label: str | None       # None for detect_spans; "digit"/"cardinal" for recover_spoken_spans
    detect_spans(text: str) -> list[Span]
        `text` is prenormalize() output (Arabic digits). Spans sorted by start, non-overlapping.
"""

from __future__ import annotations

import pytest

from _helpers import mod


def spans_mod():
    return mod("numbers.spans")


def detect(text: str):
    """Run the documented pipeline: prenormalize, then detect spans."""
    prenorm = mod("numbers.normalize").prenormalize(text)
    return prenorm, spans_mod().detect_spans(prenorm)


def squash(s: str) -> str:
    return s.replace(" ", "")


def only_span(text: str):
    prenorm, spans = detect(text)
    assert len(spans) == 1, spans
    return prenorm, spans[0]


def test_formats_constant():
    # SPAN-01
    assert tuple(spans_mod().FORMATS) == ("price", "time", "phone", "date", "plain")


# ---- one test per format, Arabic digits -------------------------------------
@pytest.mark.parametrize(
    ("text", "fmt", "value", "unit"),
    [
        ("ราคา 20 บาท", "price", "20", "บาท"),
        ("เหลือ 50 สตางค์", "price", "50", "สตางค์"),
        ("เวลา 10 นาฬิกา", "time", "10", "นาฬิกา"),
        ("ตอน 10 โมง", "time", "10", "โมง"),
        ("ปี 2567", "date", "2567", "ปี"),
    ],
)
def test_span_with_unit_word(text, fmt, value, unit):
    # SPAN-02: format, value, and the span includes its unit word (§4)
    _, span = only_span(text)
    assert span.format == fmt
    assert span.value == value
    assert unit in span.text
    assert value in span.text


def test_price_span_is_number_plus_unit_exactly():
    # SPAN-03: the span is the number plus its unit, and nothing of the left context.
    _, span = only_span("ราคา 20 บาท")
    assert squash(span.text) == "20บาท"


def test_phone_span():
    # SPAN-04
    _, span = only_span("โทร 081-234-5678")
    assert span.format == "phone"
    assert squash(span.text).startswith("081")
    assert squash(span.text).endswith("5678")


def test_date_with_month_name():
    # SPAN-05: how a full date splits into spans is not fixed by the spec, so
    # only require: every span is a date, the month name is inside a span, and
    # both numbers are covered.
    prenorm, spans = detect("วันที่ 15 มกราคม 2567")
    assert spans
    assert all(s.format == "date" for s in spans)
    joined = " ".join(s.text for s in spans)
    assert "มกราคม" in joined
    assert "15" in joined and "2567" in joined


def test_buddhist_era_year_is_a_date_span():
    # SPAN-06: พ.ศ. is verbalized first (§3.3), the year is still detected.
    _, spans = detect("พ.ศ. 2567")
    years = [s for s in spans if "2567" in s.text]
    assert len(years) == 1
    assert years[0].format == "date"


def test_plain_number():
    # SPAN-07: plain numbers have no unit word from the §4 list.
    _, span = only_span("มีนักเรียน 25 คน")
    assert span.format == "plain"
    assert span.value == "25"
    assert span.text.strip() == "25"


# ---- Thai digits --------------------------------------------------------------
@pytest.mark.parametrize(
    ("text", "fmt", "value"),
    [
        ("ราคา ๒๐ บาท", "price", "20"),
        ("ปี ๒๕๖๗", "date", "2567"),
        ("มีนักเรียน ๒๕ คน", "plain", "25"),
    ],
)
def test_thai_digit_spans(text, fmt, value):
    # SPAN-08: Thai digits are converted before detection (§3.1)
    _, span = only_span(text)
    assert span.format == fmt
    assert span.value == value


def test_thai_digit_phone():
    # SPAN-09
    _, span = only_span("โทร ๐๘๑-๒๓๔-๕๖๗๘")
    assert span.format == "phone"


# ---- offsets -------------------------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "ราคา 20 บาท ครับ",
        "เวลา 10 นาฬิกา",
        "โทร 081-234-5678 นะ",
        "วันที่ 15 มกราคม 2567",
        "มีนักเรียน 25 คน",
        "ราคา ๒๐ บาท",
    ],
)
def test_span_offsets_point_at_span_text(text):
    # SPAN-10
    prenorm, spans = detect(text)
    assert spans
    for s in spans:
        assert 0 <= s.start < s.end <= len(prenorm)
        assert prenorm[s.start : s.end] == s.text


def test_spans_are_sorted_and_disjoint():
    # SPAN-11
    prenorm, spans = detect("ราคา 20 บาท เวลา 10 นาฬิกา มีนักเรียน 25 คน")
    assert len(spans) == 3
    for a, b in zip(spans, spans[1:]):
        assert a.end <= b.start


def test_detected_spans_have_no_label():
    # SPAN-12: FLEURS spans carry no reading label (§2)
    _, span = only_span("ราคา 20 บาท")
    assert span.label is None


def test_text_without_numbers_has_no_spans():
    # SPAN-13
    _, spans = detect("วันนี้อากาศดีมาก")
    assert spans == []


# ---- latin_adjacent (§3.7) ----------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "ผมซื้อ iPhone 15 วันนี้",  # Latin word directly before
        "ความจุ 64 GB",  # Latin word directly after
    ],
)
def test_latin_adjacent_flag_set_next_to_latin_word(text):
    # SPAN-14
    _, span = only_span(text)
    assert span.latin_adjacent is True


def test_latin_adjacent_flag_clear_without_latin():
    # SPAN-15
    _, span = only_span("ราคา 20 บาท")
    assert span.latin_adjacent is False


def test_latin_adjacent_flag_clear_when_latin_word_is_far():
    # SPAN-16: many words between the Latin word and the span. ("within 1 word"
    # at distance exactly 2 is an open question and is not tested.)
    _, spans = detect("ผมซื้อ iPhone เมื่อวานนี้ที่ร้านค้าใหญ่ในเมือง ราคา 30000 บาท")
    price = [s for s in spans if s.value == "30000"]
    assert len(price) == 1
    assert price[0].latin_adjacent is False
