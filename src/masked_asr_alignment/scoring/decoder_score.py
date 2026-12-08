"""Teacher-forced Whisper-decoder scorer, 0002 changes 1-5.

The decoder of the same Typhoon Whisper checkpoint is fed each full candidate
transcript (the same normalized, space-free text as the CTC target) after the
prompt `<|startoftranscript|><|th|><|transcribe|><|notimestamps|>`. The span
tokens are the BPE tokens whose character offsets overlap the span.

- Main measure: summed span cross-entropy, span_ce = -sum log p over span tokens.
- ΔDEC = CE(digit) - CE(cardinal); positive means cardinal wins.
- A span token that extends outside the span sets `bpe_cross`. If either main
  candidate is `bpe_cross`, ΔDEC uses the full-sentence cross-entropy instead
  (0002 change 4, clarification 16).
- Sensitivity checks: mean per span token, sentence CE, and the prior-subtracted
  score (span CE minus the span CE with 1 s of silent input).

The sentence CE sums the text tokens only; the prompt and <|endoftext|> are not
scored, so it matches `decoder_token_logprobs`, which returns one value per text
token.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np
import torch

from masked_asr_alignment.numbers.candidates import Candidate
from masked_asr_alignment.scoring.span_score import CARDINAL, DIGIT, CandidateScore

__all__ = [
    "span_token_indices",
    "DecoderScore",
    "decoder_span_score",
    "decoder_delta",
    "attach_decoder",
    "token_char_offsets",
    "decoder_token_logprobs",
    "PROMPT",
    "SILENCE_SECONDS",
]

PROMPT = ("<|startoftranscript|>", "<|th|>", "<|transcribe|>", "<|notimestamps|>")
SILENCE_SECONDS = 1.0  # silent input for the prior-subtracted score (0002 change 2)


def span_token_indices(token_offsets: Sequence[tuple[int, int]], span_start: int, span_end: int) -> list[int]:
    """Indices of tokens whose [s, e) overlaps [span_start, span_end): s < span_end and e > span_start."""
    return [i for i, (s, e) in enumerate(token_offsets) if s < span_end and e > span_start]


@dataclass(frozen=True)
class DecoderScore:
    reading: str
    main: bool
    span_ce: float  # main measure: summed -log p over the span tokens
    n_span_tokens: int
    mean_ce: float  # span_ce / n_span_tokens (sensitivity)
    sentence_ce: float  # summed -log p over all text tokens (sensitivity; bpe_cross fallback)
    prior_subtracted: float | None  # span_ce - span_ce with 1 s of silent input (sensitivity)
    bpe_cross: bool  # a span token extends outside the span


def decoder_span_score(
    candidate: Candidate,
    token_logprobs: Sequence[float],
    token_offsets: Sequence[tuple[int, int]],
    silent_token_logprobs: Sequence[float] | None = None,
) -> DecoderScore:
    """Decoder scores of one candidate from its per-token log-probs.

    `token_logprobs[i]` = log p(token i | prompt, previous tokens, audio) and
    `token_offsets[i]` its character offsets into `candidate.text`.
    `silent_token_logprobs` are the same tokens scored on 1 s of silence.
    Raises ValueError if the sequences differ in length or no token overlaps the span.
    """
    if len(token_logprobs) != len(token_offsets):
        raise ValueError(f"{len(token_logprobs)} log-probs for {len(token_offsets)} tokens")
    if silent_token_logprobs is not None and len(silent_token_logprobs) != len(token_offsets):
        raise ValueError(f"{len(silent_token_logprobs)} silent log-probs for {len(token_offsets)} tokens")
    lps = [float(x) for x in token_logprobs]
    if not all(math.isfinite(x) for x in lps):
        raise ValueError("non-finite token log-prob")
    a, b = candidate.span_start, candidate.span_end
    idx = span_token_indices(token_offsets, a, b)
    if not idx:
        raise ValueError(f"{candidate.reading}: no token overlaps the span [{a}, {b})")
    span_ce = -sum(lps[i] for i in idx)
    bpe_cross = any(token_offsets[i][0] < a or token_offsets[i][1] > b for i in idx)
    prior = None
    if silent_token_logprobs is not None:
        prior = span_ce - (-sum(float(silent_token_logprobs[i]) for i in idx))
    return DecoderScore(
        reading=candidate.reading,
        main=candidate.main,
        span_ce=span_ce,
        n_span_tokens=len(idx),
        mean_ce=span_ce / len(idx),
        sentence_ce=-sum(lps),
        prior_subtracted=prior,
        bpe_cross=bpe_cross,
    )


def decoder_delta(digit: DecoderScore, cardinal: DecoderScore) -> float:
    """ΔDEC = CE(digit) - CE(cardinal); positive means cardinal wins.

    Uses `span_ce`, or `sentence_ce` if either candidate is `bpe_cross`.
    """
    if digit.reading != DIGIT or cardinal.reading != CARDINAL:
        raise ValueError(f"expected the digit and cardinal scores, got {digit.reading!r}, {cardinal.reading!r}")
    if digit.bpe_cross or cardinal.bpe_cross:
        return digit.sentence_ce - cardinal.sentence_ce
    return digit.span_ce - cardinal.span_ce


def attach_decoder(score: CandidateScore, dec: DecoderScore) -> CandidateScore:
    """The CTC record with the decoder fields filled; the CTC values are kept.

    Raises ValueError if `reading` or `main` differ.
    """
    if score.reading != dec.reading or score.main != dec.main:
        raise ValueError(
            f"decoder score is for ({dec.reading!r}, main={dec.main}), "
            f"CTC score for ({score.reading!r}, main={score.main})"
        )
    return dataclasses.replace(
        score,
        dec_span_ce=dec.span_ce,
        dec_n_tokens=dec.n_span_tokens,
        dec_mean_ce=dec.mean_ce,
        dec_sentence_ce=dec.sentence_ce,
        dec_prior_subtracted=dec.prior_subtracted,
        bpe_cross=dec.bpe_cross,
    )


# --------------------------------------------------------------------------- #
# Real model
# --------------------------------------------------------------------------- #
def _tokenize(text: str) -> tuple[list[int], list[tuple[int, int]]]:
    from masked_asr_alignment.align.model import load_tokenizer

    if not text:
        raise ValueError("empty text")
    tok = load_tokenizer()
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    ids = [int(i) for i in enc["input_ids"]]
    offs = [(int(s), int(e)) for s, e in enc["offset_mapping"]]
    if len(ids) != len(offs) or not ids:
        raise RuntimeError("tokenizer returned no tokens or mismatched offsets")
    covered: set[int] = set()
    for (s1, e1), (s2, e2) in zip(offs, offs[1:]):
        if s2 < s1 or e2 < e1:
            raise RuntimeError(f"token offsets are not ordered: {(s1, e1)} then {(s2, e2)}")
    for s, e in offs:
        if not 0 <= s < e <= len(text):
            raise RuntimeError(f"bad token offsets {(s, e)} for a text of {len(text)} characters")
        covered.update(range(s, e))
    if covered != set(range(len(text))):
        raise RuntimeError("token offsets do not cover the text")
    return ids, offs


def token_char_offsets(text: str) -> list[tuple[int, int]]:
    """Character offsets [s, e) of each BPE token of `text` (real tokenizer, no special tokens).

    Ordered and covering the text. A token holding part of a multi-byte
    character gets that whole character, so neighbouring tokens may share one.
    """
    return _tokenize(text)[1]


def decoder_token_logprobs(
    audio: np.ndarray, sr: int, text: str
) -> tuple[list[float], list[tuple[int, int]]]:
    """Teacher-forced log p of each text token of `text` given the audio.

    Real model, fp32. The prompt is fed but not scored, and <|endoftext|> is not
    scored. Returns (log-probs, offsets), one entry per text token, with the
    offsets of `token_char_offsets(text)`. The encoder output is shared with
    `align.emissions.clip_log_probs` for the same audio.
    """
    from transformers.modeling_outputs import BaseModelOutput

    from masked_asr_alignment.align.model import encoder_states, load_model_a

    m = load_model_a()
    ids, offs = _tokenize(text)
    prompt = m.tokenizer.convert_tokens_to_ids(list(PROMPT))
    if any(p is None or p == m.tokenizer.unk_token_id for p in prompt):
        raise RuntimeError(f"prompt tokens missing from the tokenizer: {prompt}")
    max_len = int(m.whisper.config.max_target_positions)
    if len(prompt) + len(ids) > max_len:
        raise ValueError(f"{len(prompt) + len(ids)} decoder tokens exceed the limit of {max_len}")
    h, _ = encoder_states(audio, sr)
    dec_in = torch.tensor([list(prompt) + ids], dtype=torch.long, device=m.device)
    with torch.inference_mode():
        logits = m.whisper(
            encoder_outputs=BaseModelOutput(last_hidden_state=h), decoder_input_ids=dec_in, use_cache=False
        ).logits
        p = len(prompt)
        # Position p-1+i predicts text token i.
        lp = torch.log_softmax(logits[0, p - 1 : p - 1 + len(ids)].float(), dim=-1).to("cpu")
    labels = torch.tensor(ids, dtype=torch.long)
    out = lp[torch.arange(len(ids)), labels].to(torch.float64).tolist()
    return [float(x) for x in out], offs
