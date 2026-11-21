"""TVSpeech silver-label recovery, 0001 §4 (owner: thai-number-builder).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.numbers.spans.recover_spoken_spans(text: str) -> list[Span]
        `text` is a prenormalize()d transcript written as spoken (number words,
        no digits). Finds runs of Thai number words (plus unit words), parses
        them with pythainlp thaiword_to_num, and sets Span.label to the reading
        found in the transcript ("digit" or "cardinal"). Span.value holds the
        parsed number as Arabic digits.
    make_candidates(text, span) works on recovered spans too, generating the
    other reading.
"""

from __future__ import annotations

import pytest

from _helpers import mod


def recover(text: str):
    prenorm = mod("numbers.normalize").prenormalize(text)
    return prenorm, mod("numbers.spans").recover_spoken_spans(prenorm)


def only(text: str):
    prenorm, spans = recover(text)
    assert len(spans) == 1, spans
    return prenorm, spans[0]


@pytest.mark.parametrize(
    ("text", "label", "value", "fmt", "span_text"),
    [
        ("ราคายี่สิบบาท", "cardinal", "20", "price", "ยี่สิบบาท"),
        ("ราคาสองศูนย์บาท", "digit", "20", "price", "สองศูนย์บาท"),
        ("ปีสองพันห้าร้อยหกสิบเจ็ด", "cardinal", "2567", "date", "ปีสองพันห้าร้อยหกสิบเจ็ด"),
        ("ปีสองห้าหกเจ็ด", "digit", "2567", "date", "ปีสองห้าหกเจ็ด"),
        ("เวลาสิบนาฬิกา", "cardinal", "10", "time", "สิบนาฬิกา"),
    ],
)
def test_recovered_span_label_value_format(text, label, value, fmt, span_text):
    # REC-01: number words in words, label = reading found in the transcript,
    # span = number plus unit words (ปี counts as a date unit, §4).
    _, span = only(text)
    assert span.label == label
    assert span.value == value
    assert span.format == fmt
    assert span.text == span_text


@pytest.mark.parametrize(
    "text", ["ราคายี่สิบบาท", "ราคาสองศูนย์บาท", "ปีสองห้าหกเจ็ด", "เวลาสิบนาฬิกา"]
)
def test_recovered_offsets_point_at_span_text(text):
    # REC-02
    prenorm, span = only(text)
    assert prenorm[span.start : span.end] == span.text


def test_phone_read_digit_by_digit_is_labelled_digit():
    # REC-03
    _, spans = recover("เบอร์ศูนย์แปดหนึ่งสองสามสี่ห้าหกเจ็ดแปดเก้าศูนย์")
    assert len(spans) == 1
    assert spans[0].label == "digit"


def test_two_recovered_spans_keep_their_own_labels():
    # REC-06 (0002 clarification 1)
    _, spans = recover("ราคายี่สิบบาทเวลาหนึ่งศูนย์นาฬิกา")
    assert len(spans) == 2
    assert [s.label for s in spans] == ["cardinal", "digit"]
    assert [s.value for s in spans] == ["20", "10"]
    assert all(s.multi_span for s in spans)


def test_text_without_number_words_has_no_spans():
    # REC-04
    _, spans = recover("วันนี้อากาศดีมาก")
    assert spans == []


@pytest.mark.parametrize(
    ("text", "label", "other_text"),
    [
        ("ราคายี่สิบบาท", "cardinal", "ราคาสองศูนย์บาท"),
        ("ราคาสองศูนย์บาท", "digit", "ราคายี่สิบบาท"),
    ],
)
def test_label_candidate_reproduces_transcript_and_other_reading_is_generated(
    text, label, other_text
):
    # REC-05: the reading found in the transcript is the silver label (§4), so
    # the labelled candidate equals the normalized transcript; the other main
    # candidate is the generated alternative.
    norm = mod("numbers.normalize")
    prenorm, span = only(text)
    cands = mod("numbers.candidates").make_candidates(prenorm, span)
    main = {c.reading: c for c in cands if c.main}
    assert set(main) == {"digit", "cardinal"}
    other = "digit" if label == "cardinal" else "cardinal"
    assert main[label].text == norm.finalize_target(prenorm)
    assert main[other].text == other_text
