"""Candidate transcripts, 0001 §3.4-3.6 and §4 with 0002 clarifications 1, 3 and 4,
and 0010 decision 8 (spaced targets for edge).

Public interface (docs/quality/catalog.md):

- `digit_reading(digits) -> str`: digit by digit, 0 -> ศูนย์ ("20" -> สองศูนย์).
  "." is read จุด; ",", "-", ":" and spaces are skipped; anything else raises
  ValueError.
- `Candidate` (frozen): `reading, main, text, span_start, span_end`.
  `text` is the finished alignment target for the whole transcript
  (`finalize_target` applied, no spaces), and `text[span_start:span_end]` is the
  span's reading with its unit words.
- `make_candidates(text, span, other_spans=(), *, spaced=False) -> list[Candidate]`.
  `text` is the `prenormalize()` output the spans were found in. The list is the
  main `digit` candidate, the main `cardinal` candidate, then the variants
  (`main=False`). Every candidate has the same left and right context: each
  other span is written in its cardinal reading, or kept as transcribed when it
  has a `label` (TVSpeech). Variants that repeat an earlier candidate's text
  are dropped. Text outside the spans keeps any Arabic digits as written, so
  TVSpeech digits (พระราม 9) stay as transcribed (0003 decision 3), and
  approximations such as สามสี่ stay as transcribed context (decision 4).

Spaces (`spaced`):
- `spaced=False` (default; model A, 0001 §3.5): `text` has no spaces at all.
  Unchanged, so model A runs reproduce (0010 cl. 6b).
- `spaced=True` (edge, 0010 decision 8, cl. 8 (b) and (d)): the context keeps
  the transcript's own spaces (any whitespace character counts as one space);
  runs are collapsed to one space and there is none at either end. Zero-width
  characters, punctuation, symbols and Latin words are removed exactly as with
  `finalize_target`, so a removed word leaves its surrounding spaces, which are
  then collapsed (รุ่น iPhone 15 -> รุ่น หนึ่งห้า). No reading contains a space,
  neither the scored span's nor the other spans' readings in the context
  ("ยี่สิบ บาท" -> ยี่สิบบาท). The spaces at the span's edges are those of the
  transcript. The caller should prenormalize with `zwsp_as_space=False`; any
  zero-width character left is removed here, never turned into a space.
  `text[span_start:span_end]` is still exactly the reading, and the context
  left and right of it is identical across the candidates of a span. Span
  offsets from `detect_spans` / `recover_spoken_spans` do not change.

Readings of the number (the unit words are kept and finalized):
- integer: digit = `digit_reading`; cardinal = pythainlp `num_to_thaiword`,
  with each leading 0 read ศูนย์.
- decimal: the integer part as above, then จุด and the fraction digit by digit.
- phone (0002 cl. 4): digit = every digit; cardinal = each "-"/space group as a
  cardinal with each leading 0 read ศูนย์ (081 -> ศูนย์แปดสิบเอ็ด).
- clock time HH:MM / HH.MM: cardinal = hour นาฬิกา minute นาที (minute left out
  when 00; a written นาฬิกา/โมง is absorbed); digit = every digit, "." or ":"
  read จุด (0003 decision 2), then นาฬิกา if a clock unit is written.
- recovered spans (TVSpeech): the labelled reading is the transcript as is;
  the other reading is generated from `span.value`.

Variants (secondary table, 0001 §4):
- `digit_o` (phone): the digit reading with 0 read โอ.
- `cardinal_o` (phone): the cardinal with leading zeros read โอ.
- `cardinal_mong` / `cardinal_nalika`: the cardinal with the clock unit swapped
  (สิบนาฬิกา <-> สิบโมง).
- `cardinal_jud`: clock time read as hour จุด minute digits.
- `cardinal_nueng`: a final เอ็ด read หนึ่ง (หนึ่งร้อยหนึ่ง).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from masked_asr_alignment.numbers._thai import (
    CLOCK_UNITS,
    DIGIT_O,
    DIGIT_WORDS,
    MONTH_NAMES,
    PERCENT,
    POINT,
    UNIT_WORDS,
    YEAR_WORD,
    cardinal_int,
    cardinal_number,
    read_digits,
)
from masked_asr_alignment.numbers.normalize import _finalize_spaced, finalize_target
from masked_asr_alignment.numbers.spans import Span

__all__ = ["Candidate", "digit_reading", "make_candidates"]

DIGIT = "digit"
CARDINAL = "cardinal"


@dataclass(frozen=True)
class Candidate:
    reading: str
    main: bool
    text: str
    span_start: int
    span_end: int


def digit_reading(digits: str) -> str:
    """Digit-by-digit reading, 0 -> ศูนย์ (see the module docstring)."""
    return read_digits(digits)


_PREFIX_RE = re.compile(r"^(?:" + "|".join((YEAR_WORD, *MONTH_NAMES)) + r")\s*")
_SUFFIX_RE = re.compile(r"\s*(?:" + "|".join(UNIT_WORDS) + r"|%)$")
_CLOCK_CORE_RE = re.compile(r"^([0-9]{1,2})([.:])([0-9]{2})$")
_SWAP = {"นาฬิกา": ("โมง", "cardinal_mong"), "โมง": ("นาฬิกา", "cardinal_nalika")}
# เอ็ด right after ร้อย/พัน/... may be spoken หนึ่ง (101, 1001); after สิบ it is always เอ็ด.
_NUENG_AFTER = tuple(m + "เอ็ด" for m in ("ร้อย", "พัน", "หมื่น", "แสน", "ล้าน"))


def _split(span: Span) -> tuple[str, str, str]:
    """(prefix, number, unit) parts of the span text."""
    text = span.text
    p = _PREFIX_RE.match(text)
    prefix = p.group(0) if p and p.end() < len(text) else ""
    rest = text[len(prefix):]
    s = _SUFFIX_RE.search(rest)
    suffix = s.group(0) if s and s.start() > 0 else ""
    core = rest[: len(rest) - len(suffix)]
    return prefix, core, suffix


def _unit(suffix: str) -> str:
    u = suffix.strip()
    return PERCENT if u == "%" else finalize_target(u)


def _with_zero_o(reading: str) -> str:
    return reading.replace(DIGIT_WORDS[0], DIGIT_O)


def _number_readings(fmt: str, core: str, unit: str) -> tuple[str, str, list[tuple[str, str]]]:
    """(digit, cardinal, variants) for an Arabic-digit core; `unit` is the finalized unit word."""
    variants: list[tuple[str, str]] = []
    clock = _CLOCK_CORE_RE.match(core)
    if fmt == "phone":
        digit = read_digits(core)
        groups = [g for g in re.split(r"[- ]", core) if g]
        cardinal = "".join(cardinal_int(g) for g in groups)
        variants.append(("cardinal_o", "".join(cardinal_int(g, zero=DIGIT_O) for g in groups)))
    elif fmt == "time" and clock and unit not in ("นาที", "วินาที"):
        hour, _, minute = clock.groups()
        h = cardinal_int(str(int(hour)))
        tail = "นาฬิกา" if unit in CLOCK_UNITS else ""
        cardinal = h + "นาฬิกา" + ("" if minute == "00" else cardinal_int(str(int(minute))) + "นาที")
        digit = read_digits(hour) + POINT + read_digits(minute) + tail  # "." and ":" -> จุด (0003 dec. 2)
        variants.append(("cardinal_mong", cardinal.replace("นาฬิกา", "โมง")))
        variants.append(("cardinal_jud", h + POINT + read_digits(minute) + tail))
        return digit, cardinal, variants
    else:
        digit = read_digits(core)
        cardinal = cardinal_number(core)
    digit += unit
    cardinal += unit
    return digit, cardinal, variants


def _readings(span: Span) -> list[tuple[str, bool, str]]:
    """[(reading name, main, span reading)]: digit, cardinal, then variants."""
    prefix, core, suffix = _split(span)
    pre = finalize_target(prefix)
    unit = _unit(suffix)
    if span.label is None:
        digit, cardinal, variants = _number_readings(span.format, core, unit)
    else:
        if span.label not in (DIGIT, CARDINAL):
            raise ValueError(f"unknown span label {span.label!r}")
        gen_digit = read_digits(span.value)
        gen_cardinal = cardinal_number(span.value)
        transcribed = finalize_target(core)
        digit = (transcribed if span.label == DIGIT else gen_digit) + unit
        cardinal = (transcribed if span.label == CARDINAL else gen_cardinal) + unit
        variants = []
    out: list[tuple[str, bool, str]] = [(DIGIT, True, pre + digit), (CARDINAL, True, pre + cardinal)]
    if span.format == "phone" and DIGIT_WORDS[0] in digit:
        out.append(("digit_o", False, pre + _with_zero_o(digit)))
    for name, reading in variants:
        out.append((name, False, pre + reading))
    if unit in _SWAP and cardinal.endswith(unit):
        other, name = _SWAP[unit]
        out.append((name, False, pre + cardinal[: -len(unit)] + other))
    number_part = cardinal[: len(cardinal) - len(unit)] if unit else cardinal
    if span.format != "phone" and number_part.endswith(_NUENG_AFTER):
        out.append(("cardinal_nueng", False, pre + number_part[: -len("เอ็ด")] + "หนึ่ง" + unit))
    seen: set[str] = set()
    unique = []
    for name, main, reading in out:
        if main or reading not in seen:
            unique.append((name, main, reading))
        seen.add(reading)
    return unique


def _context_reading(span: Span) -> str:
    """How an other span is written in the context (0002 cl. 1)."""
    if span.label is not None:
        return finalize_target(span.text)
    return next(r for name, _, r in _readings(span) if name == CARDINAL)


_SPACE_RUN_RE = re.compile(" {2,}")


def make_candidates(
    text: str, span: Span, other_spans: Sequence[Span] = (), *, spaced: bool = False
) -> list[Candidate]:
    """Full-transcript candidates for `span` (see the module docstring)."""
    fin = _finalize_spaced if spaced else finalize_target
    if text[span.start : span.end] != span.text:
        raise ValueError("span offsets do not match the text")
    others = sorted(other_spans, key=lambda s: s.start)
    for o in others:
        if text[o.start : o.end] != o.text:
            raise ValueError("other span offsets do not match the text")
        if o.start < span.end and span.start < o.end:
            raise ValueError("other spans must not overlap the scored span")
    left: list[str] = []
    right: list[str] = []
    pos = 0
    for o in (o for o in others if o.end <= span.start):
        left.append(fin(text[pos : o.start]))
        left.append(_context_reading(o))
        pos = o.end
    left.append(fin(text[pos : span.start]))
    pos = span.end
    for o in (o for o in others if o.start >= span.end):
        right.append(fin(text[pos : o.start]))
        right.append(_context_reading(o))
        pos = o.end
    right.append(fin(text[pos:]))
    left_text, right_text = "".join(left), "".join(right)
    readings = _readings(span)
    if spaced:
        # Readings never contain whitespace, so the space runs on either side of the
        # reading collapse independently and the offsets stay exact.
        if any(ch.isspace() for _, _, r in readings for ch in r):
            raise ValueError("a candidate reading contains whitespace")
        left_text = _SPACE_RUN_RE.sub(" ", left_text).lstrip(" ")
        right_text = _SPACE_RUN_RE.sub(" ", right_text).rstrip(" ")
    return [
        Candidate(
            reading=name,
            main=main,
            text=left_text + reading + right_text,
            span_start=len(left_text),
            span_end=len(left_text) + len(reading),
        )
        for name, main, reading in readings
    ]
