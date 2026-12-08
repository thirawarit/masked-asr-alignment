"""Private Thai lexicon and reading helpers shared by `spans` and `candidates`.

Nothing here is public interface; import from `numbers.normalize`,
`numbers.spans` or `numbers.candidates` instead.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

from pythainlp.tokenize import word_tokenize
from pythainlp.util import num_to_thaiword

# ---- digits -------------------------------------------------------------------
DIGIT_WORDS: tuple[str, ...] = (
    "ศูนย์", "หนึ่ง", "สอง", "สาม", "สี่", "ห้า", "หก", "เจ็ด", "แปด", "เก้า",
)
DIGIT_O = "โอ"  # 0 read as the English letter O (variant only, 0001 §4)
POINT = "จุด"  # decimal point
PERCENT = "เปอร์เซ็นต์"

# ---- unit words (0001 §4) ----------------------------------------------------------
# 0003 decision 6: other currencies count as price; เหรียญ only as เหรียญสหรัฐ
# (3 เหรียญทอง is medals).
PRICE_UNITS: tuple[str, ...] = (
    "บาท", "สตางค์", "ดอลลาร์", "ยูโร", "เยน", "ปอนด์", "ฟรังก์", "หยวน", "เหรียญสหรัฐ",
)
TIME_UNITS: tuple[str, ...] = ("นาฬิกา", "โมง", "วินาที", "นาที")
CLOCK_UNITS: tuple[str, ...] = ("นาฬิกา", "โมง")
MONTHS: tuple[str, ...] = (
    "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
)
# Spoken short forms (TVSpeech: "พฤษภาสามห้า").
MONTHS_SHORT: tuple[str, ...] = (
    "มกรา", "กุมภา", "มีนา", "เมษา", "พฤษภา", "มิถุนา",
    "กรกฎา", "สิงหา", "กันยา", "ตุลา", "พฤศจิกา", "ธันวา",
)
MONTH_NAMES: tuple[str, ...] = tuple(sorted((*MONTHS, *MONTHS_SHORT), key=len, reverse=True))
YEAR_WORD = "ปี"
# Era words that mark the next number as a year (after the §3.3 table has run).
ERA_WORDS: tuple[str, ...] = ("พุทธศักราช", "คริสต์ศักราช", "คริสตศักราช")
DAY_WORD = "วันที่"
# 0003 decision 4: words that make a following pair like หกเจ็ด one digit-read number.
DATE_CUES: tuple[str, ...] = (YEAR_WORD, *ERA_WORDS, DAY_WORD, *MONTH_NAMES)
# 0003 decision 5: a bare 4-digit number followed by one of these (or by any
# unit word or %) is a quantity, not a year.
CLASSIFIERS: frozenset[str] = frozenset({
    "คน", "ราย", "ตัว", "ครั้ง", "แห่ง", "ฉบับ", "เล่ม", "หลัง", "คัน", "ลำ", "เครื่อง",
    "ชิ้น", "อัน", "ใบ", "ข้อ", "กรณี", "เกาะ", "แผ่น", "ดวง", "รัน", "ประเทศ", "เมือง",
    "ครอบครัว", "หน่วย", "จุด", "คะแนน", "เสียง", "ที่นั่ง", "ต้น", "หัว", "ชนิด", "สายพันธุ์",
    "เรื่อง", "บท", "หน้า", "ตอน", "รอบ", "เท่า", "ล้าน", "พัน", "หมื่น", "แสน",
    "เมตร", "กิโลเมตร", "เซนติเมตร", "มิลลิเมตร", "ไมล์", "ฟุต", "นิ้ว", "หลา",
    "กิโลกรัม", "กรัม", "ตัน", "ลิตร", "ตารางเมตร", "ตารางกิโลเมตร", "ไร่", "องศา",
    "เปอร์เซ็นต์", "วัน", "เดือน", "สัปดาห์", "ชั่วโมง", "เหรียญ",
})
PHONE_WORDS: tuple[str, ...] = ("เบอร์โทรศัพท์", "โทรศัพท์", "เบอร์", "โทร", "หมายเลข")

# Every word that can sit inside a span next to the number, longest first.
UNIT_WORDS: tuple[str, ...] = tuple(
    sorted({*PRICE_UNITS, *TIME_UNITS, *MONTH_NAMES, YEAR_WORD}, key=len, reverse=True)
)
UNIT_FORMAT: dict[str, str] = {
    **{u: "price" for u in PRICE_UNITS},
    **{u: "time" for u in TIME_UNITS},
    **{m: "date" for m in MONTH_NAMES},
    YEAR_WORD: "date",
}
# newmm glues ปี to the next word in a few phrases (ปีก่อน), so a token that
# starts with ปี counts as ปี unless it is one of these words.
# The glued unit word itself is the span's unit; the rest of the token stays context.
NOT_YEAR: frozenset[str] = frozenset({"ปีก", "ปีกนก", "ปีน", "ปีศาจ", "ปีติ", "ปีป"})
# Same for currency names (ดอลลาร์แคนาดา, ฟรังก์คองโก are single newmm tokens).
GLUED_UNITS: frozenset[str] = frozenset({YEAR_WORD, "ดอลลาร์", "ยูโร", "เยน", "ปอนด์", "ฟรังก์", "หยวน"})

# ---- Thai number words (TVSpeech recovery) ------------------------------------------
MULTIPLIERS: tuple[str, ...] = ("สิบ", "ร้อย", "พัน", "หมื่น", "แสน", "ล้าน")
NUMBER_MORPHEMES: tuple[str, ...] = (*DIGIT_WORDS, "เอ็ด", "ยี่", *MULTIPLIERS)
_MORPHEME_ALT = "|".join(sorted(NUMBER_MORPHEMES, key=len, reverse=True))
MORPHEME_RE = re.compile(_MORPHEME_ALT)
NUMBER_TOKEN_RE = re.compile(f"(?:{_MORPHEME_ALT})+")

SPACE_CHARS = " \t\n\r\f\v "
ZERO_WIDTH = "​‌‍﻿"


def is_latin_letter(ch: str) -> bool:
    return ch.isalpha() and unicodedata.name(ch, "").startswith("LATIN")


def is_thai_char(ch: str) -> bool:
    return "ก" <= ch <= "๛"


def is_punct_or_symbol(ch: str) -> bool:
    return unicodedata.category(ch)[0] in "PS"


# ---- readings ------------------------------------------------------------------------
def read_digits(digits: str, zero: str = DIGIT_WORDS[0]) -> str:
    """Digit by digit. '.' is read จุด; ',', '-', ':' and spaces are dropped."""
    out = []
    for ch in digits:
        if "0" <= ch <= "9":
            out.append(zero if ch == "0" else DIGIT_WORDS[int(ch)])
        elif ch == ".":
            out.append(POINT)
        elif ch in ",-: ":
            continue
        else:
            raise ValueError(f"not a digit string: {digits!r}")
    return "".join(out)


def cardinal_int(digits: str, zero: str = DIGIT_WORDS[0]) -> str:
    """Cardinal of a digit string: each leading 0 read as `zero`, the rest by num_to_thaiword.

    "20" -> ยี่สิบ, "081" -> ศูนย์แปดสิบเอ็ด, "0" -> ศูนย์ (0002 clarification 4).
    """
    if not digits or not digits.isdigit():
        raise ValueError(f"not an integer digit string: {digits!r}")
    if set(digits) == {"0"}:
        return zero * len(digits)
    rest = digits.lstrip("0")
    return zero * (len(digits) - len(rest)) + num_to_thaiword(int(rest))


def cardinal_number(number: str) -> str:
    """Cardinal of an integer or decimal ("30,000", "2.4"): integer part as a cardinal,
    fraction digit by digit after จุด."""
    number = number.replace(",", "")
    whole, _, frac = number.partition(".")
    out = cardinal_int(whole)
    if frac:
        out += POINT + read_digits(frac)
    return out


@lru_cache(maxsize=4096)
def cardinal_forms(value: int) -> frozenset[str]:
    """Accepted spellings of a cardinal when parsing transcripts.

    num_to_thaiword's form, plus the common spoken forms: final หนึ่ง for เอ็ด
    (หนึ่งร้อยหนึ่ง) and a dropped leading หนึ่ง before ร้อย/พัน/... (ร้อยแห่ง).
    """
    base = num_to_thaiword(value)
    forms = {base}
    if value > 10 and base.endswith("เอ็ด"):
        forms.add(base[: -len("เอ็ด")] + "หนึ่ง")
    for f in list(forms):
        if f.startswith("หนึ่ง") and f[len("หนึ่ง"):].startswith(MULTIPLIERS[1:]):
            forms.add(f[len("หนึ่ง"):])
    return frozenset(forms)


# ---- word boundaries (pythainlp newmm) -------------------------------------------------
@lru_cache(maxsize=8192)
def tokens(text: str) -> tuple[str, ...]:
    return tuple(word_tokenize(text, engine="newmm", keep_whitespace=True))


def unit_after(text: str, pos: int, units: tuple[str, ...] = UNIT_WORDS) -> tuple[str, int, int] | None:
    """The unit word that follows `pos` (after optional spaces): (unit, start, end), or None."""
    j = pos
    while j < len(text) and text[j] in SPACE_CHARS:
        j += 1
    for u in units:
        if text.startswith(u, j):
            toks = tokens(text[j : j + 30])
            if len(u) in _boundaries(toks) or (
                u in GLUED_UNITS and toks[0].startswith(u) and toks[0] not in NOT_YEAR
            ):
                return u, j, j + len(u)
    return None


def classifier_after(text: str, pos: int) -> bool:
    """0003 decision 5: a unit word, a classifier or % follows `pos` (after optional spaces)."""
    j = pos
    while j < len(text) and text[j] in SPACE_CHARS:
        j += 1
    if j >= len(text):
        return False
    if text[j] == "%" or unit_after(text, j) is not None:
        return True
    return tokens(text[j : j + 30])[0] in CLASSIFIERS


def _boundaries(toks: tuple[str, ...]) -> set[int]:
    out, pos = {0}, 0
    for t in toks:
        pos += len(t)
        out.add(pos)
    return out


def word_before(text: str, pos: int, words: tuple[str, ...]) -> tuple[str, int, int] | None:
    """The listed word that ends right before `pos` (before optional spaces): (word, start, end)."""
    k = pos
    while k > 0 and text[k - 1] in SPACE_CHARS:
        k -= 1
    for w in sorted(words, key=len, reverse=True):
        if text.endswith(w, 0, k):
            base = max(0, k - 30)
            if k - len(w) - base in _boundaries(tokens(text[base:k])):
                return w, k - len(w), k
    return None


def latin_next_to(text: str, start: int, end: int) -> bool:
    """0002 clarification 3: the word right next to [start, end), on either side, is Latin.

    Spaces and punctuation between the span and the word are skipped.
    """
    i = start - 1
    while i >= 0 and (text[i] in SPACE_CHARS or text[i] in ZERO_WIDTH or is_punct_or_symbol(text[i])):
        i -= 1
    if i >= 0 and is_latin_letter(text[i]):
        return True
    j = end
    while j < len(text) and (text[j] in SPACE_CHARS or text[j] in ZERO_WIDTH or is_punct_or_symbol(text[j])):
        j += 1
    return j < len(text) and is_latin_letter(text[j])
