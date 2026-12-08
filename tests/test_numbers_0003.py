"""Span rules of 0003 (decisions 1-6 and the lead clarifications) (owner: thai-number-builder).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.numbers.spans.spoken_approximations(text: str) -> list[tuple[int, int]]
        TVSpeech: offsets of excluded approximations such as สามสี่ ("three or four").
    masked_asr_alignment.numbers.spans.tv_arabic_digits(text: str) -> bool
        TVSpeech: the prenormalized transcript still has Arabic digits (พระราม 9).
Both are also exported from `masked_asr_alignment.numbers`.
"""

from __future__ import annotations

import pytest

from _helpers import mod


def pre(text: str) -> str:
    return mod("numbers.normalize").prenormalize(text)


def detect(text: str):
    p = pre(text)
    return p, mod("numbers.spans").detect_spans(p)


def recover(text: str):
    p = pre(text)
    return p, mod("numbers.spans").recover_spoken_spans(p)


def only(spans):
    assert len(spans) == 1, [(s.text, s.format, s.value) for s in spans]
    return spans[0]


def main_spans(text: str, recovered: bool = False):
    p = pre(text)
    sp = mod("numbers.spans")
    spans = sp.recover_spoken_spans(p) if recovered else sp.detect_spans(p)
    s = only(spans)
    cands = mod("numbers.candidates").make_candidates(p, s, [])
    by = {c.reading: c for c in cands if c.main}
    variants = [c.text[c.span_start : c.span_end] for c in cands if not c.main]
    return s, by["digit"], by["cardinal"], variants


def span_text(c) -> str:
    return c.text[c.span_start : c.span_end]


def test_new_names_are_exported():
    # F3-00: the two 0003 helpers are part of the public interface
    numbers = mod("numbers")
    assert callable(numbers.spoken_approximations)
    assert callable(numbers.tv_arabic_digits)


# ---- decision 1: "N ปี" ages and durations; date = calendar only -------------------------
@pytest.mark.parametrize("text", ["อายุ 29 ปี", "ทำงานมา 12 ปี"])
def test_n_pi_after_the_number_is_plain_with_pi_in_the_span(text):
    # F3-01
    _, spans = detect(text)
    s = only(spans)
    assert s.format == "plain"
    assert s.text.replace(" ", "").endswith("ปี")


@pytest.mark.parametrize(
    ("text", "value"),
    [("ปี 2567", "2567"), ("พ.ศ. 2567", "2567"), ("15 มีนาคม", "15"), ("วันที่ 15", "15")],
)
def test_calendar_cues_make_a_date(text, value):
    # F3-02: ปี before the number, an era word, a month name, and วันที่ N
    # (lead clarification) stay `date`
    _, spans = detect(text)
    s = only(spans)
    assert s.format == "date"
    assert s.value == value


def test_recovered_age_is_plain():
    # F3-03
    _, spans = recover("อายุยี่สิบเก้าปี")
    s = only(spans)
    assert (s.format, s.value, s.label) == ("plain", "29", "cardinal")
    assert s.text == "ยี่สิบเก้าปี"


# ---- decision 2 and the ":" clarification: clock times --------------------------------------
@pytest.mark.parametrize("text", ["เวลา 08:30 น.", "เวลา 08.30 นาฬิกา", "เวลา 08:30 นาฬิกา"])
def test_clock_time_main_pair(text):
    # F3-04: digit = every digit with "." or ":" read จุด, plus นาฬิกา when a unit
    # is written; cardinal = hour นาฬิกา minute นาที
    s, d, c, _ = main_spans(text)
    assert s.format == "time"
    assert span_text(d) == "ศูนย์แปดจุดสามศูนย์นาฬิกา"
    assert span_text(c) == "แปดนาฬิกาสามสิบนาที"


def test_clock_time_minute_omitted_at_00():
    # F3-05
    _, d, c, _ = main_spans("เวลา 10.00 นาฬิกา")
    assert span_text(c) == "สิบนาฬิกา"
    assert span_text(d) == "หนึ่งศูนย์จุดศูนย์ศูนย์นาฬิกา"


def test_clock_time_without_a_written_unit():
    # F3-06: no นาฬิกา added to the digit reading when no unit is written
    s, d, c, _ = main_spans("เมื่อ 23:35")
    assert s.format == "time"
    assert span_text(d) == "สองสามจุดสามห้า"
    assert span_text(c) == "ยี่สิบสามนาฬิกาสามสิบห้านาที"


def test_colon_is_read_as_jud():
    # F3-07 (lead clarification): 08:30 -> ศูนย์แปดจุดสามศูนย์..., never ศูนย์แปดสามศูนย์
    _, d, _, _ = main_spans("เวลา 08:30")
    assert span_text(d).startswith("ศูนย์แปดจุดสามศูนย์")


def test_mong_and_jud_forms_are_variants():
    # F3-08: โมง and the จุด form are generated, never main
    _, d, c, variants = main_spans("เวลา 08:30 น.")
    assert any("โมง" in v for v in variants)
    assert any(v.startswith("แปดจุด") for v in variants)
    assert "โมง" not in span_text(c) and not span_text(c).startswith("แปดจุด")


# ---- decision 3: Arabic digits left in TVSpeech -------------------------------------------
@pytest.mark.parametrize(
    ("text", "flag"),
    [("ถนนพระราม 9 ราคายี่สิบบาท", True), ("พระราม ๙", True), ("ราคายี่สิบบาท", False)],
)
def test_tv_arabic_digits_flag(text, flag):
    # F3-09: flagged on the prenormalized text (Thai digits become Arabic first)
    assert mod("numbers.spans").tv_arabic_digits(pre(text)) is flag


def test_tv_arabic_digits_are_kept_as_transcribed_in_every_candidate():
    # F3-10
    p, spans = recover("ถนนพระราม 9 ราคายี่สิบบาท")
    s = only(spans)
    cands = mod("numbers.candidates").make_candidates(p, s, [])
    assert cands and all(c.text.startswith("ถนนพระราม9ราคา") for c in cands)


# ---- decision 4: approximations like สามสี่ ---------------------------------------------------
def test_approximation_is_not_a_span_and_is_counted():
    # F3-11
    p, spans = recover("มีปัจจัยสามสี่อย่าง")
    assert spans == []
    approx = mod("numbers.spans").spoken_approximations(p)
    assert len(approx) == 1
    s, e = approx[0]
    assert p[s:e] == "สามสี่"


@pytest.mark.parametrize(
    ("text", "value"),
    [("ปีหกเจ็ด", "67"), ("พฤษภาสามสี่", "34"), ("พุทธศักราชสองสาม", "23")],
)
def test_pair_after_a_date_cue_is_one_digit_read_date(text, value):
    # F3-12: with ปี, a month name or an era word right before, the pair is one
    # digit-read number, not an approximation
    p, spans = recover(text)
    s = only(spans)
    assert (s.format, s.value, s.label) == ("date", value, "digit")
    assert mod("numbers.spans").spoken_approximations(p) == []


def test_pair_after_wan_thi_is_one_digit_read_date():
    # F3-13: วันที่ is a date cue too (decision 4 lists it). newmm tokenizes
    # "วันที่สองสาม" as วัน|ที่สอง|สาม, and the build currently returns สาม = 3, plain.
    p, spans = recover("วันที่สองสาม")
    s = only(spans)
    assert (s.format, s.value, s.label) == ("date", "23", "digit")
    assert mod("numbers.spans").spoken_approximations(p) == []


def test_day_number_after_wan_thi_is_not_split_by_an_ordinal_token():
    # F3-14 (lead clarification "วันที่ N stays date"): newmm glues ที่ to the first
    # digit word (วัน|ที่สาม|สิบเอ็ด); the day must still be the whole number 31,
    # not 11 with สาม left in the context
    _, spans = recover("วันที่สามสิบเอ็ดธันวาคม")
    s = only(spans)
    assert (s.format, s.value, s.label) == ("date", "31", "cardinal")
    assert s.text == "สามสิบเอ็ดธันวาคม"


def test_single_digit_day_after_wan_thi_is_detected_and_flagged():
    # F3-15: วันที่หนึ่งมีนาคม (TVSpeech NDR985mXdBY_154784_184032) gives a day
    # span, which is single-digit and so left out and counted, not silently lost
    _, spans = recover("วันที่หนึ่งมีนาคม")
    s = only(spans)
    assert s.format == "date" and s.value == "1"
    assert s.single_digit is True


# ---- lead clarification: ที่ glued to a number word (after qa Phase B B1/N3) ------------------
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ราคาอยู่ที่สี่พันเหรียญ", [("สี่พัน", "4000", False)]),  # อยู่|ที่สี่|พัน
        ("ปีที่สี่ สิบล้าน", [("สี่", "4", True), ("สิบล้าน", "10000000", False)]),  # a space separates them
        ("อยู่ที่หนึ่งจุดสามหนึ่ง", [("หนึ่งจุดสามหนึ่ง", "1.31", True)]),  # decimal, one-digit integer part
    ],
)
def test_thi_is_split_off_a_glued_number_word(text, expected):
    # F3-21: ที่ is split off for every ที่; the number word joins the following run
    # of number words unless a space separates them (the lead's own examples)
    _, spans = recover(text)
    got = [(s.text, s.value, s.single_digit) for s in spans]
    assert got == expected
    assert all(s.format == "plain" for s in spans)


@pytest.mark.parametrize(("text", "value"), [("ปีที่สามสิบ", "30"), ("ครั้งที่สามสิบห้า", "35")])
def test_ordinals_after_pi_thi_and_khrang_thi_are_plain(text, value):
    # F3-22: ปีที่ / ครั้งที่ + number is an ordinal, `plain`, not a date (decision 1
    # "ปี before the number" means ปี + number only)
    _, spans = recover(text)
    s = only(spans)
    assert (s.format, s.value) == ("plain", value)


@pytest.mark.parametrize(
    "text",
    ["ที่สามารถทำได้", "ที่สี่แยกไฟแดง", "คนที่หกล้ม", "ที่ห้ามเข้า", "ที่เก้าอี้", "ที่สองแง่สองง่าม"],
)
def test_words_that_start_with_a_number_word_after_thi_are_not_numbers(text):
    # F3-23: regression guard for splitting ที่ off: สามารถ, สี่แยก, หกล้ม, ห้าม,
    # เก้าอี้ and สองแง่สองง่าม are words, not numbers
    _, spans = recover(text)
    assert spans == []


@pytest.mark.parametrize("text", ["เจ้าหน้าที่สองคน", "สถานที่สามแห่ง", "ได้ที่หนึ่ง"])
def test_thi_inside_a_word_only_yields_single_digit_spans(text):
    # F3-24: when newmm splits a word like เจ้าหน้าที่ as เจ้าหน้า|ที่สอง, the
    # recovered number is single-digit and so left out and counted; nothing is scored
    _, spans = recover(text)
    assert spans and all(s.single_digit for s in spans)


def test_approximation_stays_as_transcribed_context():
    # F3-16
    p, spans = recover("มีสามสี่คนจ่ายยี่สิบบาท")
    s = only(spans)
    assert s.value == "20"
    cands = mod("numbers.candidates").make_candidates(p, s, [])
    assert all("สามสี่" in c.text[: c.span_start] for c in cands)


# ---- decision 5: bare 4-digit years ---------------------------------------------------------
@pytest.mark.parametrize(
    ("text", "fmt"),
    [
        ("เมื่อ 2010", "date"),  # bare year
        ("มี 1001 คน", "plain"),  # classifier after it
        ("มี 2010 คน", "plain"),
        ("เพิ่มขึ้น 2010%", "plain"),  # % after it
        ("จำนวน 1,500", "plain"),  # thousands comma
    ],
)
def test_bare_four_digit_year_only_without_a_following_unit(text, fmt):
    # F3-17
    _, spans = detect(text)
    assert only(spans).format == fmt


# ---- decision 6: other currencies -------------------------------------------------------------
@pytest.mark.parametrize("unit", ["ดอลลาร์", "ยูโร", "เยน", "ปอนด์", "ฟรังก์", "หยวน", "เหรียญสหรัฐ"])
def test_other_currencies_are_price(unit):
    # F3-18
    _, spans = detect(f"ราคา 25 {unit}")
    s = only(spans)
    assert s.format == "price"
    assert s.text.replace(" ", "") == f"25{unit}"


@pytest.mark.parametrize("text", ["ได้ 25 เหรียญทอง", "รวม 12 เหรียญ"])
def test_rian_alone_is_not_a_price(text):
    # F3-19: เหรียญ counts only as เหรียญสหรัฐ (3 เหรียญทอง are medals)
    _, spans = detect(text)
    assert only(spans).format == "plain"


def test_vulgar_fractions_stay_for_the_vocab_check():
    # F3-20: ½ and ¾ are not spans and survive normalization, so the §3.6 check
    # skips and logs that clip (0003 decision 6)
    p, spans = detect("ได้ ½ และ ¾ ส่วน")
    assert spans == []
    out = mod("numbers.normalize").finalize_target(p)
    assert "½" in out and "¾" in out
