"""Text normalization, 0001 §3 (owner: thai-number-builder).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.numbers.normalize.prenormalize(text: str) -> str
        §3.1-3.3. Folds ํ+า into ำ, maps ฌ -> ช, expands ฯ from a table (drops it
        otherwise), converts Thai digits to Arabic, expands ๆ, verbalizes
        abbreviations. Keeps spaces, punctuation and Latin words (span
        detection and the latin_adjacent flag still need them).
    masked_asr_alignment.numbers.normalize.finalize_target(text: str) -> str
        §3.4-3.5 and 0002 clarification 3. Strips punctuation, spaces and Latin
        words from text that has no spans left.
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
    # NORM-04: neither character survives and the result is in the vocabulary.
    out = full(text)
    assert "ฌ" not in out and "ฯ" not in out
    assert out, "mapping must not delete the whole text"
    assert set(out) <= TARGET_CHARS


def test_cho_kachoe_maps_to_cho_chang():
    # NORM-16 (0002 clarification 4): ฌ -> ช
    assert full("เฌอ") == "เชอ"
    assert full("เณร ฌาน") == "เณรชาน"


def test_paiyannoi_expanded_from_table():
    # NORM-17 (0002 clarification 4): กรุงเทพฯ -> กรุงเทพมหานคร (the table's example)
    assert full("กรุงเทพฯ") == "กรุงเทพมหานคร"


def test_paiyannoi_not_in_table_is_dropped():
    # NORM-18 (0002 clarification 4): anything not in the table is dropped
    assert full("ทดสอบฯ") == "ทดสอบ"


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


# ---- Latin words (0002 clarification 3) ---------------------------------------
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ผมซื้อ iPhone วันนี้", "ผมซื้อวันนี้"),
        ("ความจุ GB", "ความจุ"),
        ("ใช้ PromptPay ได้ครับ", "ใช้ได้ครับ"),
    ],
)
def test_latin_words_are_removed_from_the_target(text, expected):
    # NORM-19: Latin words are removed from the alignment target (the clip is kept)
    assert full(text) == expected


def test_prenormalize_keeps_latin_words_for_the_flag():
    # NORM-20: latin_adjacent is decided on spans, so prenormalize keeps Latin
    assert "iPhone" in norm().prenormalize("ผมซื้อ iPhone 15")


# ---- zero-width characters (0002 clarification 17; PLAN-15) ------------------------
ZERO_WIDTH = ["​", "‌", "‍", "﻿"]  # ZWSP, ZWNJ, ZWJ, BOM / ZWNBSP


@pytest.mark.parametrize("zw", ZERO_WIDTH, ids=["U+200B", "U+200C", "U+200D", "U+FEFF"])
def test_zero_width_characters_are_removed(zw):
    # NORM-21: §3.5 "remove spaces" also removes U+200B, U+200C, U+200D and U+FEFF
    assert norm().finalize_target(f"ไป{zw}ที่{zw}บ้าน") == "ไปที่บ้าน"


@pytest.mark.parametrize("zw", ZERO_WIDTH, ids=["U+200B", "U+200C", "U+200D", "U+FEFF"])
def test_zero_width_characters_removed_through_the_whole_normalizer(zw):
    # NORM-22: also when mixed with ordinary spaces, ๆ and punctuation
    out = full(f"{zw}เด็ก{zw}ๆ {zw}ไป{zw} โรงเรียน.{zw}")
    assert out == "เด็กเด็กไปโรงเรียน"
    assert set(out) <= TARGET_CHARS


def test_zero_width_space_does_not_split_a_word_for_mai_yamok():
    # NORM-23: ๆ repeats the word, not the zero-width character in front of it
    out = full("ช้า​ๆ")
    assert out == "ช้าช้า"


FLEURS_ZW_CLIPS = 9  # Phase B report N4: 9 kept FLEURS transcripts contain U+200B


@pytest.mark.data
def test_fleurs_clips_with_zero_width_space_pass_the_vocab_check(data_path):
    # NORM-24 (0002 cl. 17 + §3.6): the 9 kept FLEURS clips with U+200B normalize
    # into model A's vocabulary (none has digits, so the whole transcript is the target;
    # three also contain the Latin word "AI", removed per cl. 3)
    import json

    manifest = data_path / "interim" / "manifests" / "fleurs_th_th.jsonl"
    assert manifest.is_file(), "run the data build first (python -m masked_asr_alignment.data.build)"
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    hit = [r for r in rows if any(z in r["transcript"] for z in ZERO_WIDTH)]
    assert len(hit) == FLEURS_ZW_CLIPS
    bad = {}
    for r in hit:
        out = full(r["transcript"])
        if not out or not set(out) <= TARGET_CHARS:
            bad[r["clip_id"]] = sorted(set(out) - TARGET_CHARS)
    assert not bad, bad
