"""Number spans, 0001 §3.7 and §4 with 0002 clarifications 1, 3, 4 and 0003.

Public interface (docs/quality/catalog.md):

- `FORMATS == ("price", "time", "phone", "date", "plain")`
- `Span` (frozen): `start, end, text, format, value, latin_adjacent, label,
  multi_span, single_digit`. Offsets are half-open into the text passed in, and
  `text[start:end] == span.text`.
  - `text` is the number plus its unit words (บาท, สตางค์, the 0003 currencies,
    นาฬิกา, โมง, นาที, วินาที, a month name, ปี). ปี and a month name may stand
    before the number (ปี 2567, มีนาคม 2017); the other units follow it, and so
    does ปี for an age or duration (29 ปี). A plain number written with % keeps
    the % inside the span.
  - `value` is the number in Arabic digits without thousands or phone
    separators ("30000", "0812345678"); decimals keep the point ("2.4") and
    clock times keep their separator ("23:35", "06.30").
  - `latin_adjacent`: the word right next to the span, on either side, is Latin
    (spaces and punctuation in between are skipped).
  - `label`: None for `detect_spans`; "digit" or "cardinal" for
    `recover_spoken_spans` (the reading as transcribed, the silver label).
  - `multi_span`: the transcript has more than one span (single-digit spans count).
  - `single_digit`: the integer part is one digit after its leading zeros, so
    the digit and cardinal readings are the same words (5, 05, 00, and decimals
    such as 2.4). Never set for phones or clock times. These spans are left out
    and counted (0002 cl. 4).
- `detect_spans(text) -> list[Span]`: Arabic-digit spans in `prenormalize()`
  output, sorted and disjoint. "15 มกราคม 2567" gives two spans (day with the
  month, then the year).
- `recover_spoken_spans(text) -> list[Span]`: TVSpeech. Runs of Thai number
  words (pythainlp newmm tokens made only of number morphemes) are parsed with
  pythainlp `thaiword_to_num`. A run of two or more digit words (สองศูนย์) is the
  digit reading; a valid cardinal (ยี่สิบ, ร้อยแห่ง) is the cardinal reading.
  A decimal (สามจุดสองสาม) is one span; digit words right after จุด whose
  integer part was not found are not a span. Spoken elision gets its spoken
  value: พันสอง = 1200, สองแสนแปด = 280000.
- `spoken_approximations(text) -> list[tuple[int, int]]`: 0003 decision 4. Two
  consecutive single-digit words (สามสี่, "three or four") with no date cue
  (ปี, an era word, วันที่, a month name) right before them are an
  approximation: not a span, excluded and counted. These are their offsets.
  With a date cue the pair is one digit-read number (ปีหกเจ็ด = 67).
- `tv_arabic_digits(text) -> bool`: 0003 decision 3. The prenormalized TVSpeech
  transcript still has Arabic digits (พระราม 9). They are kept as transcribed
  in every candidate; the clip is flagged and counted with this.
- Month names include the spoken short forms (พฤษภา, ตุลา, ...).

Format rules (first match wins):
- phone: a group starting with 0, groups split by "-" or a space, 9-10 digits
  (detected); a digit-word run starting with ศูนย์ of 9+ digits, or one after
  เบอร์/โทร/หมายเลข (recovered).
- time: HH:MM; HH.MM followed by นาฬิกา/โมง (น. is expanded by prenormalize),
  or with a two-digit hour after เวลา or in a range ending in a clock unit; any
  number followed by นาฬิกา, โมง, นาที, วินาที.
- price: followed by บาท, สตางค์, ดอลลาร์, ยูโร, เยน, ปอนด์, ฟรังก์, หยวน or
  เหรียญสหรัฐ (0003 decision 6).
- date (calendar dates and years only, 0003 decision 1): followed by a month
  name; after ปี, a month name, an era word (พุทธศักราช, คริสต์ศักราช, from
  พ.ศ./ค.ศ.) or วันที่; a bare 4-digit number 1000-2999 without a thousands
  comma and with no unit word, classifier or % after it (0003 decision 5).
- plain: everything else, including ages and durations "N ปี" (ปี in the span).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pythainlp.util import thaiword_to_num

from masked_asr_alignment.numbers._thai import (
    CLOCK_UNITS,
    DATE_CUES,
    DAY_WORD,
    DIGIT_WORDS,
    ERA_WORDS,
    MONTH_NAMES,
    MORPHEME_RE,
    MULTIPLIERS,
    NUMBER_TOKEN_RE,
    PHONE_WORDS,
    SPACE_CHARS,
    UNIT_FORMAT,
    UNIT_WORDS,
    YEAR_WORD,
    cardinal_forms,
    classifier_after,
    latin_next_to,
    tokens,
    unit_after,
    word_before,
)

__all__ = [
    "FORMATS",
    "Span",
    "detect_spans",
    "recover_spoken_spans",
    "spoken_approximations",
    "tv_arabic_digits",
]

FORMATS: tuple[str, ...] = ("price", "time", "phone", "date", "plain")


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    text: str
    format: str
    value: str
    latin_adjacent: bool = False
    label: str | None = None
    multi_span: bool = False
    single_digit: bool = False


# ---- Arabic-digit spans --------------------------------------------------------------
# not inside a number: no digit, and no digit + separator, right before (มทบ.11 is a number)
_NOT_AFTER = r"(?<![0-9])(?<![0-9][.,:])"
_PHONE_RE = re.compile(_NOT_AFTER + r"(?:0[0-9]{1,2}(?:[- ][0-9]{3,4}){1,3}|0[0-9]{8,9})(?![0-9])")
_CLOCK_RE = re.compile(_NOT_AFTER + r"([0-9]{1,2})([.:])([0-9]{2})(?![0-9]|[.,:][0-9])")
_NUMBER_RE = re.compile(
    _NOT_AFTER + r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?(?![0-9])"
)
_CLOCK_RANGE_RE = re.compile(
    r"\s*(?:-|–|ถึง|and|to)\s*[0-9]{1,2}[.:][0-9]{2}\s*(?:" + "|".join(CLOCK_UNITS) + ")"
)
_YEAR_RE = re.compile(r"[12][0-9]{3}")
_ARABIC_DIGIT_RE = re.compile(r"[0-9]")


def _is_clock(text: str, m: re.Match) -> bool:
    hour, sep, minute = m.group(1), m.group(2), m.group(3)
    if int(hour) > 24 or int(minute) > 59:
        return False
    if sep == ":":
        return True
    if unit_after(text, m.end(), CLOCK_UNITS):
        return True
    if len(hour) != 2:
        return False
    if "เวลา" in text[max(0, m.start() - 20) : m.start()]:
        return True
    return bool(_CLOCK_RANGE_RE.match(text, m.end()))


def _next_number(text: str, pos: int) -> tuple[str, int, int] | None:
    """The next number at or after `pos`: (kind, start, end), kind in phone/clock/number."""
    m = _NUMBER_RE.search(text, pos)
    while m is not None:
        s = m.start()
        p = _PHONE_RE.match(text, s)
        if p and 9 <= sum(c.isdigit() for c in p.group(0)) <= 10:
            return "phone", s, p.end()
        c = _CLOCK_RE.match(text, s)
        if c and _is_clock(text, c):
            return "clock", s, c.end()
        return "number", s, m.end()
    return None


def _date_context_before(text: str, pos: int, floor: int) -> tuple[int | None, bool]:
    """(start of a prefix to include, is_date) from the words before `pos`.

    ปี and a month name are included when they are not inside the previous span
    (`floor`); era words and วันที่ mark a date without being included.
    """
    hit = word_before(text, pos, (YEAR_WORD, *MONTH_NAMES))
    if hit:
        return (hit[1] if hit[1] >= floor else None), True
    if word_before(text, pos, (*ERA_WORDS, DAY_WORD)):
        return None, True
    return None, False


def _units_and_date(text: str, s: int, e: int, floor: int) -> tuple[int, int, str | None]:
    """(start, end, format or None) from the unit words and date cues around [s, e).

    A unit after the number decides price/time/date(month). Otherwise a date
    cue before it makes a date (ปี or a month name is included). Otherwise
    "N ปี" is an age or duration: plain, with ปี in the span (0003 decision 1).
    """
    unit = unit_after(text, e, UNIT_WORDS)
    if unit and unit[0] != YEAR_WORD:
        return s, unit[2], UNIT_FORMAT[unit[0]]
    prefix, is_date = _date_context_before(text, s, floor)
    if is_date:
        return (prefix if prefix is not None else s), e, "date"
    if unit:
        return s, unit[2], "plain"
    return s, e, None


def _detect_one(text: str, kind: str, s: int, e: int, floor: int) -> tuple[int, int, str, str, bool]:
    """(start, end, format, value, single_digit) for the number at [s, e)."""
    core = text[s:e]
    if kind == "phone":
        return s, e, "phone", re.sub(r"[- ]", "", core), False
    if kind == "clock":
        unit = unit_after(text, e, CLOCK_UNITS)
        return s, (unit[2] if unit else e), "time", core, False
    value = core.replace(",", "")
    start, end, fmt = _units_and_date(text, s, e, floor)
    if fmt is None and _YEAR_RE.fullmatch(core) and not classifier_after(text, e):
        fmt = "date"  # bare year (0003 decision 5)
    if fmt is None:
        fmt = "plain"
        j = e
        while j < len(text) and text[j] in SPACE_CHARS and j - e < 1:
            j += 1
        if j < len(text) and text[j] == "%":
            end = j + 1
    return start, end, fmt, value, _same_readings(value)


def _same_readings(value: str) -> bool:
    """The digit and cardinal readings are the same words (0002 cl. 4).

    True when the integer part is at most one digit after its leading zeros
    (5, 05, 00, 2.4): leading zeros are ศูนย์ in both readings and a fraction is
    read digit by digit in both. Phones and clock times are never single-digit.
    """
    whole = value.split(".")[0]
    return whole.isdigit() and len(whole.lstrip("0")) <= 1


_Raw = tuple[int, int, str, str, str | None, bool]  # start, end, format, value, label, single


def _finish(text: str, raw: list[_Raw]) -> list[Span]:
    multi = len(raw) > 1
    return [
        Span(
            start=s,
            end=e,
            text=text[s:e],
            format=fmt,
            value=value,
            latin_adjacent=latin_next_to(text, s, e),
            label=label,
            multi_span=multi,
            single_digit=single,
        )
        for s, e, fmt, value, label, single in raw
    ]


def detect_spans(text: str) -> list[Span]:
    """Arabic-digit number spans in prenormalized text, sorted and disjoint."""
    raw: list[_Raw] = []
    pos = 0
    floor = 0
    while (found := _next_number(text, pos)) is not None:
        kind, s, e = found
        start, end, fmt, value, single = _detect_one(text, kind, s, e, floor)
        raw.append((start, end, fmt, value, None, single))
        pos = floor = end
    return _finish(text, raw)


# ---- spoken-number spans (TVSpeech) -----------------------------------------------------
_DIGIT_VALUE = {w: i for i, w in enumerate(DIGIT_WORDS)}
_GLUED_THI_RE = re.compile(r".*?ที่(" + NUMBER_TOKEN_RE.pattern + r")")
_ELIDED_PLACE = {"พัน": 1_000, "หมื่น": 10_000, "แสน": 100_000, "ล้าน": 1_000_000}


def _morphemes(text: str) -> list[tuple[str, int, int]]:
    """Number morphemes (word, start, end) of every all-number newmm token, in order."""
    out: list[tuple[str, int, int]] = []
    pos = 0
    for tok in tokens(text):
        offset = 0
        if not NUMBER_TOKEN_RE.fullmatch(tok):
            # newmm glues ที่ to a number word (วัน|ที่สาม|สิบเอ็ด, อยู่|ที่สี่|พัน): split
            # ที่ off so the number word joins the run (0003 lead clarification)
            glued = _GLUED_THI_RE.fullmatch(tok)
            offset = glued.start(1) if glued else -1
        if offset >= 0:
            for m in MORPHEME_RE.finditer(tok, offset):
                out.append((m.group(0), pos + m.start(), pos + m.end()))
        pos += len(tok)
    return out


def _runs(morphs: list[tuple[str, int, int]]) -> list[list[tuple[str, int, int]]]:
    runs: list[list[tuple[str, int, int]]] = []
    for m in morphs:
        if runs and runs[-1][-1][2] == m[1]:
            runs[-1].append(m)
        else:
            runs.append([m])
    return runs


def _valid_cardinal(words: list[str]) -> int | None:
    s = "".join(words)
    try:
        v = thaiword_to_num(s)
    except (ValueError, TypeError):
        return None
    if not isinstance(v, int) or v < 0:
        return None
    if s not in cardinal_forms(v):
        return None
    # Spoken elision: a final digit word after พัน/หมื่น/แสน/ล้าน counts in the next
    # lower place (พันสอง = 1200, สองแสนแปด = 280000), not in the units.
    if len(words) >= 2 and words[-1] in _DIGIT_VALUE and words[-2] in _ELIDED_PLACE:
        d = _DIGIT_VALUE[words[-1]]
        v = v - d + d * _ELIDED_PLACE[words[-2]] // 10
    return v


def _parse_run(
    text: str, run: list[tuple[str, int, int]]
) -> tuple[list[tuple[int, int, str, str]], list[tuple[int, int]]]:
    """Split one run of number morphemes into numbers (start, end, value, label)
    and approximations (start, end)."""
    words = [w for w, _, _ in run]
    n = len(words)
    out: list[tuple[int, int, str, str]] = []
    approx: list[tuple[int, int]] = []
    i = 0
    while i < n:
        w = words[i]
        if w in _DIGIT_VALUE and i + 1 < n and words[i + 1] in _DIGIT_VALUE:
            k = i
            while k < n and words[k] in _DIGIT_VALUE:
                if k > i and k + 1 < n and words[k + 1] in MULTIPLIERS:
                    break  # this digit word starts a cardinal (สองสามร้อย -> สอง + สามร้อย)
                k += 1
            digits = "".join(str(_DIGIT_VALUE[x]) for x in words[i:k])
            if (
                len(digits) == 2
                and digits[0] != "0"
                and int(digits[1]) == int(digits[0]) + 1
                and not word_before(text, run[i][1], DATE_CUES)
            ):
                # สามสี่ = "three or four": an approximation, not a span (0003 decision 4)
                approx.append((run[i][1], run[i + 1][2]))
            elif k - i == 1:
                out.append((run[i][1], run[i][2], digits, "cardinal"))
            else:
                out.append((run[i][1], run[k - 1][2], digits, "digit"))
            i = k
            continue
        for j in range(n, i, -1):
            v = _valid_cardinal(words[i:j])
            if v is not None:
                out.append((run[i][1], run[j - 1][2], str(v), "cardinal"))
                i = j
                break
        else:
            i += 1  # a lone ยี่ or เอ็ด: not a number
    return out, approx


def _decimal_after(text: str, end: int) -> tuple[int, str] | None:
    """จุด followed by digit words right after `end`: (new end, fraction digits)."""
    if not text.startswith("จุด", end):
        return None
    pos = end + len("จุด")
    digits = ""
    for m in MORPHEME_RE.finditer(text, pos):
        if m.start() != pos or m.group(0) not in _DIGIT_VALUE:
            break
        digits += str(_DIGIT_VALUE[m.group(0)])
        pos = m.end()
    return (pos, digits) if digits else None


def _recover(text: str) -> tuple[list[Span], list[tuple[int, int]]]:
    numbers: list[tuple[int, int, str, str]] = []
    approx: list[tuple[int, int]] = []
    for run in _runs(_morphemes(text)):
        found, near = _parse_run(text, run)
        numbers.extend(found)
        approx.extend(near)
    raw: list[_Raw] = []
    floor = 0
    for s, e, value, label in numbers:
        if s < floor:
            continue  # swallowed by the previous span's decimal part
        if text.endswith("จุด", 0, s):
            continue  # fraction digits whose integer part newmm glued to a word (ที่หนึ่งจุดสาม)
        dec = _decimal_after(text, e)
        if dec:
            e, frac = dec
            value = f"{value}.{frac}"
        start, end, fmt = _units_and_date(text, s, e, floor)
        if fmt is None:
            if value.startswith("0") and label == "digit" and (
                len(value) >= 9 or word_before(text, s, PHONE_WORDS)
            ):
                fmt = "phone"
            else:
                fmt = "plain"
        single = fmt != "phone" and _same_readings(value)
        raw.append((start, end, fmt, value, label, single))
        floor = end
    # an approximation inside a span (e.g. a decimal's fraction) is part of that span
    spans = _finish(text, raw)
    approx = [a for a in approx if not any(sp.start <= a[0] < sp.end for sp in spans)]
    return spans, approx


def recover_spoken_spans(text: str) -> list[Span]:
    """TVSpeech: spans of Thai number words, labelled with the reading as transcribed."""
    return _recover(text)[0]


def spoken_approximations(text: str) -> list[tuple[int, int]]:
    """TVSpeech: offsets of excluded approximations such as สามสี่ (0003 decision 4)."""
    return _recover(text)[1]


def tv_arabic_digits(text: str) -> bool:
    """0003 decision 3: Arabic digits are left in this (prenormalized) TVSpeech transcript."""
    return _ARABIC_DIGIT_RE.search(text) is not None
