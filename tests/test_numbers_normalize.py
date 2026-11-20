"""Text normalization, 0001 §3 (owner: thai-number-builder).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.numbers.normalize.prenormalize(text: str) -> str
        §3.1-3.3. Folds ํ+า into ำ, maps ฌ and ฯ, converts Thai digits to Arabic,
        expands ๆ, verbalizes abbreviations. Keeps spaces and punctuation
        (span detection still needs them).
    masked_asr_alignment.numbers.normalize.finalize_target(text: str) -> str
        §3.4-3.5. Strips punctuation and spaces from text that has no spans left.
"""

from __future__ import annotations

import pytest

from _helpers import TARGET_CHARS, THAI_DIGITS, mod


def norm():
    return mod("numbers.normalize")


def full(text: str) -> str:
    m = norm()
    return m.finalize_target(m.prenormalize(text))


# ---- §3.1 -----------------------------------------------------------------
def test_nikhahit_plus_sara_aa_folds_to_sara_am():
    # NORM-01
    decomposed = "ทํางาน"  # ท + ํ + า + งาน
    out = norm().prenormalize(decomposed)
    assert "ํ" not in out
    assert "ทำงาน" in out
    assert full(decomposed) == "ทำงาน"


def test_thai_digits_become_arabic_digits():
    # NORM-02
    assert norm().prenormalize("๐๑๒๓๔๕๖๗๘๙") == "0123456789"


def test_thai_digits_inside_text_become_arabic():
    # NORM-03
    out = norm().prenormalize("ราคา ๒๐ บาท")
    assert "20" in out
    assert not any(c in THAI_DIGITS for c in out)


@pytest.mark.parametrize("text", ["เฌอ", "กรุงเทพฯ", "ฯลฯ", "เณร ฌาน"])
def test_cho_kachoe_and_paiyannoi_are_mapped_out(text):
    # NORM-04: the exact mapping rule is not in the spec (open question); only
    # check that neither character survives and the result is in the vocabulary.
    out = full(text)
    assert "ฌ" not in out and "ฯ" not in out
    assert out, "mapping must not delete the whole text"
    assert set(out) <= TARGET_CHARS


# ---- §3.2 ๆ expansion -----------------------------------------------------
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("เด็กๆ", "เด็กเด็ก"),
        ("เด็กๆ เล่น", "เด็กเด็กเล่น"),
        ("ช้า ๆ", "ช้าช้า"),  # space before ๆ: repeat the previous word, not the space
        ("ไปๆมาๆ", "ไปไปมามา"),
    ],
)
def test_mai_yamok_repeats_previous_word(text, expected):
    # NORM-05
    assert full(text) == expected


def test_mai_yamok_never_survives():
    # NORM-06
    assert "ๆ" not in norm().prenormalize("ดีๆ มากๆ เร็วๆ นี้")


# ---- §3.3 abbreviations -----------------------------------------------------
def test_buddhist_era_abbreviation_is_verbalized():
    # NORM-07
    out = norm().prenormalize("พ.ศ. 2567")
    assert "พ.ศ." not in out
    assert "พุทธศักราช" in out
    assert "2567" in out  # the number is left for span detection


def test_christian_era_abbreviation_is_verbalized():
    # NORM-08
    out = norm().prenormalize("ค.ศ. 2024")
    assert "ค.ศ." not in out
    assert "คริสต์ศักราช" in out
    assert "2024" in out


# ---- §3.4 punctuation, §3.5 spaces -----------------------------------------
def test_punctuation_outside_spans_is_stripped():
    # NORM-09
    assert norm().finalize_target("สวัสดี, ครับ. ไป-มา!") == "สวัสดีครับไปมา"


@pytest.mark.parametrize("p", [".", ",", "-", "%", "!", "?", "(", ")", '"', "'", ":", ";", "/"])
def test_each_punctuation_mark_is_stripped(p):
    # NORM-10
    assert norm().finalize_target(f"ไป{p}มา") == "ไปมา"


def test_spaces_are_removed():
    # NORM-11
    assert norm().finalize_target("ไป  ที่ บ้าน ") == "ไปที่บ้าน"


def test_prenormalize_keeps_spaces_for_span_detection():
    # NORM-12: spaces are removed only at the finalize step (§3.5 after §4 spans).
    assert " " in norm().prenormalize("ราคา 20 บาท")


# ---- whole normalizer -------------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "เด็กๆ ไปโรงเรียน, ทุกวัน.",
        "กรุงเทพฯ เป็นเมืองหลวง",
        "ทําไม (ครับ)?",
        "ช้า ๆ ได้พร้าเล่มงาม",
    ],
)
def test_normalized_text_without_numbers_is_inside_the_vocabulary(text):
    # NORM-13: §3.6 precondition: a number-free Thai sentence normalizes to
    # characters that all exist in model A's vocabulary (no space, no punctuation).
    out = full(text)
    assert set(out) <= TARGET_CHARS, sorted(set(out) - TARGET_CHARS)


def test_finalize_is_idempotent():
    # NORM-14
    m = norm()
    once = m.finalize_target("ไป ที่, บ้าน.")
    assert m.finalize_target(once) == once


def test_arabic_digits_untouched_by_prenormalize():
    # NORM-15: digits are verbalized by the candidates (§4), not by prenormalize.
    assert "20" in norm().prenormalize("ราคา 20 บาท")
