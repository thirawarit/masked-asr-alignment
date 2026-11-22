"""Whisper-decoder scorer, 0002 changes 2-5 (owner: alignment-engineer).

Synthetic per-token log-probs stand in for the teacher-forced decoder; only the
two `model` tests at the end touch the real checkpoint.

Interface (docs/quality/catalog.md):
    masked_asr_alignment.scoring.decoder_score
    span_token_indices(token_offsets: Sequence[tuple[int, int]], span_start: int, span_end: int) -> list[int]
        Indices of BPE tokens whose character offsets [s, e) overlap the span
        [span_start, span_end) (half-open: s < span_end and e > span_start).
    @dataclass(frozen=True) class DecoderScore:
        reading: str; main: bool
        span_ce: float              # main measure: summed -log p over span tokens
        n_span_tokens: int
        mean_ce: float              # span_ce / n_span_tokens        (sensitivity)
        sentence_ce: float          # summed -log p over all tokens   (sensitivity, bpe_cross fallback)
        prior_subtracted: float | None  # span_ce - span_ce with 1 s of silent input (sensitivity)
        bpe_cross: bool             # a span token extends outside the span
    decoder_span_score(candidate: Candidate, token_logprobs: Sequence[float],
                       token_offsets: Sequence[tuple[int, int]],
                       silent_token_logprobs: Sequence[float] | None = None) -> DecoderScore
        token_logprobs[i] = log p(token i | prompt, previous tokens, audio), offsets
        into candidate.text (the same normalized text as the CTC target, 0002 change 3).
        Raises ValueError if the sequences differ in length.
    decoder_delta(digit: DecoderScore, cardinal: DecoderScore) -> float
        ΔDEC = CE(digit) - CE(cardinal) on span_ce; positive means cardinal wins.
        If either candidate is bpe_cross, uses sentence_ce instead (0002 change 4).
    attach_decoder(score: CandidateScore, dec: DecoderScore) -> CandidateScore
        Same record plus dec_span_ce, dec_n_tokens, dec_mean_ce, dec_sentence_ce,
        dec_prior_subtracted, bpe_cross. Raises ValueError if reading or main differ.
    token_char_offsets(text: str) -> list[tuple[int, int]]           # real tokenizer
    decoder_token_logprobs(audio: np.ndarray, sr: int, text: str)
        -> tuple[list[float], list[tuple[int, int]]]                 # real model, prompt excluded
The real-model functions read the models folder from MASKED_ASR_MODELS_DIR
(default: <repo>/models).
Ties: eval.metrics.span_winner(ΔDEC, constants.EPS_DEC), strict |ΔDEC| < ε_dec.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from _helpers import mod


def dec():
    return mod("scoring.decoder_score")


def cand(reading: str, text: str, s: int, e: int, main: bool = True):
    return mod("numbers.candidates").Candidate(reading=reading, main=main, text=text, span_start=s, span_end=e)


# ---- span tokens ------------------------------------------------------------------
@pytest.mark.parametrize(
    ("offsets", "span", "expected"),
    [
        ([(0, 2), (2, 3), (3, 4), (4, 5)], (2, 4), [1, 2]),  # tokens inside the span
        ([(0, 2), (2, 4), (4, 5)], (2, 4), [1]),  # touching at a boundary is not overlap
        ([(0, 2), (2, 3), (3, 5)], (2, 4), [1, 2]),  # last token crosses the right edge
        ([(0, 3), (3, 5)], (2, 4), [0, 1]),  # tokens cross both edges
    ],
)
def test_span_token_indices_by_overlap(offsets, span, expected):
    # DEC-01 (0002 change 2): all tokens whose character offsets overlap the span
    assert dec().span_token_indices(offsets, *span) == expected


# ---- the decoder measure ------------------------------------------------------------
def test_span_cross_entropy_hand_computed():
    # DEC-02: summed span CE is the main measure; mean per token and sentence CE recorded
    c = cand("digit", "abcde", 2, 4)
    s = dec().decoder_span_score(c, [-1.0, -2.0, -3.0, -0.5], [(0, 2), (2, 3), (3, 4), (4, 5)])
    assert s.span_ce == pytest.approx(5.0)
    assert s.n_span_tokens == 2
    assert s.mean_ce == pytest.approx(2.5)
    assert s.sentence_ce == pytest.approx(6.5)
    assert s.bpe_cross is False
    assert s.prior_subtracted is None
    assert s.reading == "digit" and s.main is True


@pytest.mark.parametrize(
    "offsets",
    [
        [(0, 2), (2, 3), (3, 5)],  # ห้า|นาที-style token crossing the right edge
        [(0, 3), (3, 4), (4, 5)],  # crossing the left edge
    ],
)
def test_token_crossing_a_span_boundary_is_flagged(offsets):
    # DEC-03 (0002 change 4)
    c = cand("cardinal", "abcde", 2, 4)
    s = dec().decoder_span_score(c, [-1.0] * len(offsets), offsets)
    assert s.bpe_cross is True


def test_prior_subtracted_score():
    # DEC-04 (0002 change 2): span CE minus the span CE with 1 s of silent input
    c = cand("digit", "abcde", 2, 4)
    offs = [(0, 2), (2, 3), (3, 4), (4, 5)]
    s = dec().decoder_span_score(c, [-1.0, -2.0, -3.0, -0.5], offs, silent_token_logprobs=[-0.5, -1.0, -1.0, -0.2])
    assert s.prior_subtracted == pytest.approx(5.0 - 2.0)
    assert s.span_ce == pytest.approx(5.0)  # the main measure is unchanged


def test_mismatched_lengths_raise():
    # DEC-05
    c = cand("digit", "abcde", 2, 4)
    with pytest.raises(ValueError):
        dec().decoder_span_score(c, [-1.0, -2.0], [(0, 2), (2, 3), (3, 5)])


# ---- ΔDEC -------------------------------------------------------------------------------
def score(reading, logprobs, offsets, text="abcde", span=(2, 4)):
    return dec().decoder_span_score(cand(reading, text, *span), logprobs, offsets)


def test_decoder_delta_sign_positive_means_cardinal():
    # DEC-06 (0002 change 2): ΔDEC = CE(digit) - CE(cardinal)
    offs = [(0, 2), (2, 3), (3, 4), (4, 5)]
    d = score("digit", [-1.0, -4.0, -4.0, -0.5], offs)  # span CE 8
    c = score("cardinal", [-1.0, -1.0, -2.0, -0.5], offs)  # span CE 3
    assert dec().decoder_delta(d, c) == pytest.approx(5.0)


def test_decoder_delta_uses_sentence_ce_when_a_token_crosses():
    # DEC-07 (0002 change 4): span CE says digit, sentence CE says cardinal;
    # with bpe_cross the sentence CE decides
    clean = [(0, 2), (2, 3), (3, 4), (4, 5)]
    crossing = [(0, 2), (2, 3), (3, 5)]
    d = score("digit", [-1.0, -0.5, -0.5, -9.0], clean)  # span 1.0, sentence 11.0
    c = score("cardinal", [-1.0, -2.0, -1.0], crossing)  # span 3.0, sentence 4.0, bpe_cross
    assert c.bpe_cross and not d.bpe_cross
    assert dec().decoder_delta(d, c) == pytest.approx(11.0 - 4.0)


@pytest.mark.parametrize("order", ["swapped", "variant"])
def test_decoder_delta_needs_the_main_digit_and_cardinal(order):
    # DEC-14 (lead answer 4): ΔDEC is defined only for (digit, cardinal); anything
    # else raises instead of silently flipping the sign
    offs = [(0, 2), (2, 3), (3, 4), (4, 5)]
    d = score("digit", [-1.0, -4.0, -4.0, -0.5], offs)
    c = score("cardinal", [-1.0, -1.0, -2.0, -0.5], offs)
    v = score("cardinal_mong", [-1.0, -1.0, -2.0, -0.5], offs)
    args = (c, d) if order == "swapped" else (d, v)
    with pytest.raises(ValueError):
        dec().decoder_delta(*args)


def test_decoder_ties_use_eps_dec_strictly():
    # DEC-08 (0002 change 5): |ΔDEC| < ε_dec is a tie; ε_dec = constants.EPS_DEC
    eps_dec = mod("constants").EPS_DEC
    w = mod("eval.metrics").span_winner
    assert w(eps_dec * 0.5, eps_dec) == "tie"
    assert w(eps_dec, eps_dec) == "cardinal"
    assert w(-eps_dec, eps_dec) == "digit"


# ---- same CandidateScore record -------------------------------------------------------
def ctc_score(reading="digit", main=True):
    return mod("scoring.span_score").CandidateScore(
        reading=reading, main=main, window=(3, 8), sum_logprob=-4.0, n_frames=5, n_blank=2,
        n_chars=2, span_score=-0.8, per_char=-2.0, sentence_loss=30.0,
    )


def test_candidate_score_decoder_fields_default_empty():
    # DEC-09
    s = ctc_score()
    assert s.dec_span_ce is None and s.dec_sentence_ce is None and s.bpe_cross is False


def test_attach_decoder_adds_fields_and_keeps_ctc_values():
    # DEC-10 (0002 clarification 6)
    s = ctc_score()
    d = dec().decoder_span_score(cand("digit", "abcde", 2, 4), [-1.0, -2.0, -3.0, -0.5],
                                 [(0, 2), (2, 3), (3, 4), (4, 5)], silent_token_logprobs=[-0.5, -1.0, -1.0, -0.2])
    out = dec().attach_decoder(s, d)
    assert type(out) is type(s)
    assert (out.window, out.sum_logprob, out.span_score, out.sentence_loss) == (s.window, s.sum_logprob, s.span_score, s.sentence_loss)
    assert out.dec_span_ce == pytest.approx(5.0)
    assert out.dec_n_tokens == 2
    assert out.dec_mean_ce == pytest.approx(2.5)
    assert out.dec_sentence_ce == pytest.approx(6.5)
    assert out.dec_prior_subtracted == pytest.approx(3.0)
    assert out.bpe_cross is False


def test_attach_decoder_refuses_a_different_candidate():
    # DEC-11
    d = dec().decoder_span_score(cand("cardinal", "abde", 2, 3), [-1.0, -1.0, -1.0], [(0, 2), (2, 3), (3, 4)])
    with pytest.raises(ValueError):
        dec().attach_decoder(ctc_score("digit"), d)


# ---- real checkpoint (skipped without models/) -----------------------------------------
@pytest.mark.model
def test_real_tokenizer_offsets_cover_the_text(models_path, monkeypatch):
    # DEC-12: offsets are into the normalized text, ordered, inside it, and cover it
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    text = "ราคายี่สิบบาท"
    offs = dec().token_char_offsets(text)
    assert offs
    assert offs[0][0] == 0 and offs[-1][1] == len(text)
    for (s1, e1), (s2, e2) in zip(offs, offs[1:]):
        assert s1 <= s2 and e1 <= e2
    for s, e in offs:
        assert 0 <= s < e <= len(text)
    covered = set()
    for s, e in offs:
        covered.update(range(s, e))
    assert covered == set(range(len(text)))


@pytest.mark.model
def test_real_decoder_token_logprobs_on_silence(models_path, monkeypatch):
    # DEC-13: one finite log-prob <= 0 per text token; the prompt is not included
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    text = "ราคายี่สิบบาท"
    lps, offs = dec().decoder_token_logprobs(np.zeros(16000, dtype=np.float32), 16000, text)
    assert offs == dec().token_char_offsets(text)
    assert len(lps) == len(offs)
    assert all(math.isfinite(x) and x <= 0.0 for x in lps)
