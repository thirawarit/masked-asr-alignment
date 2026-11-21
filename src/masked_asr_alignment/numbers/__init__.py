"""Thai number spans and candidate transcripts (owner: thai-number-builder).

Implements 0001 §3-4 as amended by 0002 clarifications 1, 3, 4 and 17, and
0003 decisions 1-6. The
public interface is the one in docs/quality/catalog.md; anything else
(including `numbers._thai`) is private.

Pipeline:
1. `normalize.prenormalize(text)`: §3.1-3.3. Keeps spaces, punctuation,
   Arabic digits and Latin words.
2. Spans on the prenormalized text:
   - `spans.detect_spans(text)` for Arabic digits (FLEURS, `transcript` field);
   - `spans.recover_spoken_spans(text)` for number words (TVSpeech), with the
     silver `label`.
3. `candidates.make_candidates(text, span, other_spans)` for each span. It calls
   `normalize.finalize_target` on the context, so each `Candidate.text` is a
   finished alignment target, and `[span_start, span_end)` is the span reading.

Public names:
- `normalize`: `prenormalize(text) -> str`, `finalize_target(text) -> str`
- `spans`: `FORMATS`, `Span(start, end, text, format, value, latin_adjacent,
  label, multi_span, single_digit)`, `detect_spans(text)`,
  `recover_spoken_spans(text)`, and for 0003 decisions 3-4
  `spoken_approximations(text) -> list[(start, end)]` (excluded, counted) and
  `tv_arabic_digits(text) -> bool` (clip flag; the digits stay as transcribed)
- `candidates`: `digit_reading(digits) -> str`, `Candidate(reading, main,
  text, span_start, span_end)`, `make_candidates(text, span, other_spans=())`

Offsets are half-open. The §3.6 vocabulary check is not done here; it belongs
to the caller (align.vocab), which skips and logs a clip that fails.
"""

from masked_asr_alignment.numbers.candidates import Candidate, digit_reading, make_candidates
from masked_asr_alignment.numbers.normalize import finalize_target, prenormalize
from masked_asr_alignment.numbers.spans import (
    FORMATS,
    Span,
    detect_spans,
    recover_spoken_spans,
    spoken_approximations,
    tv_arabic_digits,
)

__all__ = [
    "Candidate",
    "FORMATS",
    "Span",
    "detect_spans",
    "digit_reading",
    "finalize_target",
    "make_candidates",
    "prenormalize",
    "recover_spoken_spans",
    "spoken_approximations",
    "tv_arabic_digits",
]
