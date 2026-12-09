"""Text normalization, 0001 §3 with 0002 clarifications 3, 4 and 17.

Two steps, with span detection in between (0001 §4 needs the digits, spaces and
Latin words that the second step removes):

- `prenormalize(text, *, zwsp_as_space=True) -> str` (§3.1-3.3). Folds ํ+า
  into ำ, maps ฌ -> ช, expands ฯ from `PAIYANNOI_TABLE` (any other ฯ is
  dropped), converts Thai digits to Arabic, verbalizes the abbreviations in
  `ABBREVIATIONS`, and expands ๆ by repeating the previous word (pythainlp
  newmm). Zero-width characters are handled before anything else:
  - `zwsp_as_space=True` (default, model A, 0002 cl. 17): U+200B becomes a
    space and U+200C, U+200D, U+FEFF are removed. Unchanged, so model A runs
    reproduce (0010 cl. 6b).
  - `zwsp_as_space=False` (edge, 0010 decision 8, cl. 8 (b) and 10): all four,
    U+200B, U+200C, U+200D and U+FEFF, are removed; none becomes a space.
  Spaces, punctuation, Arabic digits and Latin words are kept; runs of spaces
  are not collapsed here (span offsets refer to this text).
- `finalize_target(text) -> str` (§3.4-3.5). Removes Latin words, punctuation
  and symbols (Unicode categories P* and S*), spaces and zero-width characters.
  Anything else is kept as is, so a character outside model A's vocabulary
  (e.g. ¾) survives and the §3.6 vocabulary check skips the clip.

`finalize_target` is idempotent. Numbers are verbalized by `numbers.candidates`,
never here. The spaced targets of 0010 decision 8 are built by
`numbers.candidates.make_candidates(..., spaced=True)` with the private
`_finalize_spaced` below, which applies the same removals but keeps whitespace
(as " ") for the caller to collapse.
"""

from __future__ import annotations

import re

from masked_asr_alignment.numbers._thai import (
    SPACE_CHARS,
    ZERO_WIDTH,
    is_latin_letter,
    is_punct_or_symbol,
    tokens,
)

__all__ = ["prenormalize", "finalize_target", "PAIYANNOI_TABLE", "ABBREVIATIONS"]

_THAI_TO_ARABIC = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

# 0002 clarification 4: ฯ is expanded from this table; any other ฯ is dropped.
PAIYANNOI_TABLE: dict[str, str] = {
    "ฯลฯ": "และอื่นๆ",
    "กรุงเทพฯ": "กรุงเทพมหานคร",
    "ทูลเกล้าฯ": "ทูลเกล้าทูลกระหม่อม",
    "โปรดเกล้าฯ": "โปรดเกล้าโปรดกระหม่อม",
}

_NOT_AFTER_CONSONANT = r"(?<![\u0e01-\u0e2e.])"
_AFTER_DIGIT = r"(?<=[0-9])(\s*)"

# 0001 §3.3: a small fixed table, applied in this order. Unit abbreviations that
# are ambiguous on their own (น., ม., month abbreviations) are expanded only
# right after a number.
_MONTH_ABBR = {
    "ม.ค.": "มกราคม", "ก.พ.": "กุมภาพันธ์", "มี.ค.": "มีนาคม", "เม.ย.": "เมษายน",
    "พ.ค.": "พฤษภาคม", "มิ.ย.": "มิถุนายน", "ก.ค.": "กรกฎาคม", "ส.ค.": "สิงหาคม",
    "ก.ย.": "กันยายน", "ต.ค.": "ตุลาคม", "พ.ย.": "พฤศจิกายน", "ธ.ค.": "ธันวาคม",
}
ABBREVIATIONS: tuple[tuple[str, str], ...] = (
    *((_AFTER_DIGIT + re.escape(a), r"\1" + m) for a, m in _MONTH_ABBR.items()),
    (_NOT_AFTER_CONSONANT + r"พ\.ศ\.", "พุทธศักราช"),
    (_NOT_AFTER_CONSONANT + r"ค\.ศ\.", "คริสต์ศักราช"),
    (_NOT_AFTER_CONSONANT + r"กม\./ชม\.", "กิโลเมตรต่อชั่วโมง"),
    (_NOT_AFTER_CONSONANT + r"ตร\.กม\.", "ตารางกิโลเมตร"),
    (_NOT_AFTER_CONSONANT + r"ตร\.ม\.", "ตารางเมตร"),
    (_NOT_AFTER_CONSONANT + r"กม\.", "กิโลเมตร"),
    (_NOT_AFTER_CONSONANT + r"ชม\.", "ชั่วโมง"),
    (_NOT_AFTER_CONSONANT + r"มม\.", "มิลลิเมตร"),
    (_NOT_AFTER_CONSONANT + r"ซม\.", "เซนติเมตร"),
    (_NOT_AFTER_CONSONANT + r"กก\.", "กิโลกรัม"),
    (_NOT_AFTER_CONSONANT + r"ดร\.", "ดอกเตอร์"),
    (_AFTER_DIGIT + r"น\.", r"\1นาฬิกา"),
    (_AFTER_DIGIT + r"ม\.", r"\1เมตร"),
)
_ABBR_COMPILED = tuple((re.compile(p), r) for p, r in ABBREVIATIONS)

_MAI_YAMOK = "ๆ"


def _fold_sara_am(text: str) -> str:
    # ํ + (tone mark) + า -> (tone mark) + ำ, then ํ + า -> ำ
    text = re.sub("\u0e4d([\u0e48-\u0e4b])\u0e32", "\\1\u0e33", text)
    return text.replace("\u0e4d\u0e32", "\u0e33")


def _expand_paiyannoi(text: str) -> str:
    for short, full in PAIYANNOI_TABLE.items():
        text = text.replace(short, full)
    return text.replace("ฯ", "")


def _expand_mai_yamok(text: str) -> str:
    """§3.2: each ๆ is replaced by the previous word (pythainlp newmm)."""
    if _MAI_YAMOK not in text:
        return text
    pieces: list[str] = []
    for tok in tokens(text):
        if _MAI_YAMOK in tok and tok != _MAI_YAMOK:
            parts = re.split(f"({_MAI_YAMOK})", tok)
            pieces.extend(p for p in parts if p)
        else:
            pieces.append(tok)
    out: list[str] = []
    prev_word = ""
    for p in pieces:
        if p == _MAI_YAMOK:
            out.append(prev_word)  # nothing to repeat at the start: dropped
        else:
            out.append(p)
            if p.strip(SPACE_CHARS):
                prev_word = p
    return "".join(out)


def prenormalize(text: str, *, zwsp_as_space: bool = True) -> str:
    """0001 §3.1-3.3 (see the module docstring). Keeps spaces, punctuation and Latin.

    `zwsp_as_space=False` is edge's setting (0010 cl. 8 (b), 10): U+200B is removed
    like the other zero-width characters instead of becoming a space."""
    if zwsp_as_space:
        text = text.replace("\u200b", " ")
    text = "".join(ch for ch in text if ch not in ZERO_WIDTH)
    text = _fold_sara_am(text)
    text = text.replace("ฌ", "ช")
    text = text.translate(_THAI_TO_ARABIC)
    text = _expand_paiyannoi(text)
    for pattern, repl in _ABBR_COMPILED:
        text = pattern.sub(repl, text)
    return _expand_mai_yamok(text)


def finalize_target(text: str) -> str:
    """0001 §3.4-3.5, 0002 cl. 3 and 17: drop Latin words, punctuation, symbols, spaces
    and zero-width characters."""
    return "".join(
        ch
        for ch in text
        if not (
            ch in SPACE_CHARS
            or ch.isspace()
            or ch in ZERO_WIDTH
            or is_latin_letter(ch)
            or is_punct_or_symbol(ch)
        )
    )


def _finalize_spaced(text: str) -> str:
    """0010 decision 8: `finalize_target` except that each whitespace character becomes
    " " instead of being removed. Runs are not collapsed here; the caller collapses
    them once the whole candidate text is assembled."""
    out: list[str] = []
    for ch in text:
        if ch in SPACE_CHARS or ch.isspace():
            out.append(" ")
        elif not (ch in ZERO_WIDTH or is_latin_letter(ch) or is_punct_or_symbol(ch)):
            out.append(ch)
    return "".join(out)
