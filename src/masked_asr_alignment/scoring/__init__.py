"""Span scores for the digit and cardinal candidates (0001 §5.3-§7; 0002 changes 1-5).

- `span_score`: the CTC span score over the common window W, the per-character
  and sentence-level checks, and the digit-leak detector.
- `decoder_score`: the teacher-forced Whisper-decoder scorer.
"""
