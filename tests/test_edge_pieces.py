"""0010: text and pieces (decision 8; clarification 5), pieces across the span edge
(decision 9 (a), `piece_cross`), the shared window W and the scores on edge
(decisions 7, 9, 12), and the digit-leak detector on the digit pieces (decision 10).

Owners: alignment-engineer (align/, scoring/); thai-number-builder (numbers/: the
spaced candidates, because candidate texts and offsets change; span offsets from
`detect_spans` / `recover_spoken_spans` do not).

Interface proposed by qa (docs/quality/catalog.md, "0010"):

    masked_asr_alignment.numbers.normalize
        prenormalize(text, *, zwsp_as_space=True) -> str
            # zwsp_as_space=False (edge, decision 8; clarification 8 (b)): U+200B, U+200C,
            # U+200D and U+FEFF are all removed; the default keeps model A's behaviour
            # (U+200B becomes a space) so its runs reproduce
    masked_asr_alignment.numbers.candidates
        make_candidates(text, span, other_spans=(), *, spaced=False) -> list[Candidate]
            # spaced=True (edge, decision 8): the transcript's own spaces are kept and runs
            # collapsed to one, with none at the ends; zero-width characters removed; no space
            # inside a reading (other spans' readings included); the spaces at the span edges
            # as in the transcript; punctuation, Latin words, ๆ, digits as before (0001 §3.1-3.4)
    masked_asr_alignment.align.pieces
        encode(text) -> (ids: list[int], offsets: list[(start, end)])
            # the downloaded tokenizer/tokenizer.model via sentencepiece (clarification 5);
            # half-open character offsets into `text`, contiguous, covering it; the `▁` of a
            # space belongs to the piece after it; a leading standalone dummy-prefix `▁`
            # (id 1880) gets (0, 0) and is left context, never a span piece (cl. 15 (c))
        encode_target(text) -> (ids, offsets)      # VocabError (align.vocab) if any id is <unk>
        decode(ids) -> str
        vocabulary() -> list[str]                  # the 2,048 pieces in id order
        load_tokenizer()                           # checks sha256 and the download record first
        span_pieces(offsets, span_start, span_end) -> (i0, i1)
            # the pieces overlapping [span_start, span_end): s < span_end and e > span_start;
            # ValueError if none
        piece_cross(offsets, text, span_start, span_end) -> bool
            # a span piece also covers a non-whitespace character outside the span
    masked_asr_alignment.scoring.span_score
        CandidateScore gains n_pieces: int | None = None, per_piece: float | None = None,
            piece_cross: bool = False
        score_span_edge(log_probs, candidates, encodings, blank=EDGE_BLANK_ID) -> list[CandidateScore]
            # encodings[i] = (ids, offsets) of candidates[i]; W = union over the main pair of
            # candidate_window(piece frame ranges, *span_pieces(...)); every candidate scored on
            # W; n_pieces = its span pieces; per_piece = sum over W / n_pieces; TooFewFrames
            # (align.ctc) if a main candidate does not fit; a variant that does not fit is left
            # out of the returned list (the driver counts it, clarification 9)
        digit_leak_pieces(log_probs, window, *, threshold, digit_ids=EDGE_DIGIT_PIECE_IDS)
            -> (max digit-piece posterior over W, flagged = max > threshold)

Clarification 8 (a), confirmed: a span piece that reaches outside the span only by the
space before it (`▁ยี่สิบ` after "ราคา ") is not `piece_cross`.
"""

from __future__ import annotations

import pytest
import torch

import _edge_helpers as E
from _helpers import mod

ZW = ("​", "‌", "‍", "﻿")


# ---- spaced candidates (decision 8) -------------------------------------------------------------
def _cands(transcript: str, which: int = 0, spoken: bool = False):
    n = mod("numbers")
    text = n.prenormalize(transcript, zwsp_as_space=False)
    spans = n.recover_spoken_spans(text) if spoken else n.detect_spans(text)
    spans = [s for s in spans if not s.single_digit]
    span = spans[which]
    others = [o for o in (n.recover_spoken_spans(text) if spoken else n.detect_spans(text)) if o != span]
    return {c.reading: c for c in n.make_candidates(text, span, others, spaced=True)}


SPACED = [
    # (transcript, expected main digit text, expected main cardinal text, reading digit, reading cardinal)
    ("ห้องหมายเลข 20 อยู่ที่ชั้นสาม", "ห้องหมายเลข สองศูนย์ อยู่ที่ชั้นสาม", "ห้องหมายเลข ยี่สิบ อยู่ที่ชั้นสาม",
     "สองศูนย์", "ยี่สิบ"),
    ("ราคา 20 บาท ต่อชิ้น", "ราคา สองศูนย์บาท ต่อชิ้น", "ราคา ยี่สิบบาท ต่อชิ้น", "สองศูนย์บาท", "ยี่สิบบาท"),
    ("ราคา   20 บาท  ต่อชิ้น.", "ราคา สองศูนย์บาท ต่อชิ้น", "ราคา ยี่สิบบาท ต่อชิ้น", "สองศูนย์บาท", "ยี่สิบบาท"),
    ("ราคา\u200cพิเศษ 20 บาท", "ราคาพิเศษ สองศูนย์บาท", "ราคาพิเศษ ยี่สิบบาท", "สองศูนย์บาท", "ยี่สิบบาท"),
    ("ราคา\u200bพิเศษ 20 บาท", "ราคาพิเศษ สองศูนย์บาท", "ราคาพิเศษ ยี่สิบบาท", "สองศูนย์บาท", "ยี่สิบบาท"),
    ("ราคา\ufeff 20 บาท\u200d ต่อชิ้น", "ราคา สองศูนย์บาท ต่อชิ้น", "ราคา ยี่สิบบาท ต่อชิ้น", "สองศูนย์บาท",
     "ยี่สิบบาท"),
    ("ในปี 2567 มีการเลือกตั้งทั่วประเทศ", "ในปีสองห้าหกเจ็ด มีการเลือกตั้งทั่วประเทศ",
     "ในปีสองพันห้าร้อยหกสิบเจ็ด มีการเลือกตั้งทั่วประเทศ", "ปีสองห้าหกเจ็ด", "ปีสองพันห้าร้อยหกสิบเจ็ด"),
    ("รุ่น iPhone 15 ขายดี", "รุ่น หนึ่งห้า ขายดี", "รุ่น สิบห้า ขายดี", "หนึ่งห้า", "สิบห้า"),
    ("โทร 081-234-5678 ได้เลย", "โทร ศูนย์แปดหนึ่งสองสามสี่ห้าหกเจ็ดแปด ได้เลย",
     "โทร ศูนย์แปดสิบเอ็ดสองร้อยสามสิบสี่ห้าพันหกร้อยเจ็ดสิบแปด ได้เลย",
     "ศูนย์แปดหนึ่งสองสามสี่ห้าหกเจ็ดแปด", "ศูนย์แปดสิบเอ็ดสองร้อยสามสิบสี่ห้าพันหกร้อยเจ็ดสิบแปด"),
]


@pytest.mark.parametrize("transcript, digit, cardinal, r_digit, r_cardinal", SPACED, ids=[s[0][:12] for s in SPACED])
def test_spaced_candidates(transcript, digit, cardinal, r_digit, r_cardinal):
    # CANDS-E01 (decision 8): the transcript's spaces kept, runs collapsed, none at the ends,
    # zero-width characters removed (ZWNJ, ZWSP, BOM, ZWJ; never a space, clarification 8 (b)),
    # punctuation and Latin words removed as before,
    # no space inside a reading, the span-edge spaces as in the transcript; offsets point at
    # the reading
    c = _cands(transcript)
    d, k = c["digit"], c["cardinal"]
    assert (d.text, k.text) == (digit, cardinal)
    assert d.text[d.span_start:d.span_end] == r_digit
    assert k.text[k.span_start:k.span_end] == r_cardinal


def test_spaced_candidates_with_another_span_in_the_context():
    # CANDS-E02 (decision 8 with 0002 cl. 1): the other span is written as cardinal, without
    # spaces inside its reading; the context is identical across candidates
    c = _cands("ราคา 5 บาท และ 250 บาท")
    assert c["digit"].text == "ราคา ห้าบาท และ สองห้าศูนย์บาท"
    assert c["cardinal"].text == "ราคา ห้าบาท และ สองร้อยห้าสิบบาท"


def test_spaced_candidates_of_a_spoken_tvspeech_span():
    # CANDS-E03 (decision 8): a recovered span with a space inside ("ยี่สิบ บาท") gives readings
    # without it; the label is unchanged
    c = _cands("ราคา ยี่สิบ บาท ต่อชิ้น", spoken=True)
    assert c["cardinal"].text == "ราคา ยี่สิบบาท ต่อชิ้น"
    assert c["digit"].text == "ราคา สองศูนย์บาท ต่อชิ้น"


TRANSCRIPTS = [s[0] for s in SPACED] + [
    "ราคา​พิเศษ 20 บาท", "ราคา﻿ 20 บาท‍ ต่อชิ้น", "ต่าง ๆ 20 คน", " 20 บาท ", "ราคา 250 บาทต่อชิ้น"]


@pytest.mark.parametrize("transcript", TRANSCRIPTS, ids=range(len(TRANSCRIPTS)))
def test_spaced_candidate_invariants(transcript):
    # CANDS-E04 (decision 8): for every candidate, main or variant: no zero-width character, no
    # double space, no space at either end, no whitespace inside the reading, and the same
    # context left and right of the reading in every candidate of the span
    cands = list(_cands(transcript).values())
    ctx = set()
    for c in cands:
        assert not any(z in c.text for z in ZW), c
        assert "  " not in c.text and c.text == c.text.strip(), c
        reading = c.text[c.span_start:c.span_end]
        assert reading and not any(ch.isspace() for ch in reading), c
        ctx.add((c.text[:c.span_start], c.text[c.span_end:]))
    assert len(ctx) == 1, ctx


@pytest.mark.parametrize("zw", ZW, ids=["U+200B", "U+200C", "U+200D", "U+FEFF"])
def test_edge_prenormalize_removes_zero_width_characters(zw):
    # CANDS-E06 (decision 8; clarification 8 (b): "U+200B, U+200C, U+200D and U+FEFF are
    # removed, not turned into spaces"): also at the ends and before ๆ
    pre = mod("numbers").prenormalize
    assert pre(f"ราคา{zw}พิเศษ 20 บาท", zwsp_as_space=False) == "ราคาพิเศษ 20 บาท"
    assert pre(f"{zw}ไป{zw}ที่ 20 บาท{zw}", zwsp_as_space=False) == "ไปที่ 20 บาท"
    assert pre(f"ช้า{zw}ๆ", zwsp_as_space=False) == "ช้าช้า"


def test_model_a_prenormalize_is_unchanged():
    # CANDS-E07 (clarification 6b: model A stays available so old runs reproduce): by default
    # U+200B still becomes a space and the other three are removed (a guard; passes now)
    pre = mod("numbers").prenormalize
    assert pre("ราคา\u200bพิเศษ 20 บาท") == "ราคา พิเศษ 20 บาท"
    assert pre("ราคา\u200cพิเศษ\u200d 20\ufeff บาท") == "ราคาพิเศษ 20 บาท"


def test_unspaced_candidates_are_unchanged():
    # CANDS-E05 (0001 §3.5 for model A's history runs): spaced defaults to False, which keeps
    # the old no-space texts
    n = mod("numbers")
    text = n.prenormalize("ราคา 20 บาท ต่อชิ้น")
    span = n.detect_spans(text)[0]
    old = {c.reading: c.text for c in n.make_candidates(text, span, [])}
    assert old["cardinal"] == "ราคายี่สิบบาทต่อชิ้น"
    assert {c.reading: c.text for c in n.make_candidates(text, span, [], spaced=False)} == old


# ---- pieces at the span edge (decision 9 (a)) ---------------------------------------------------
# digit "ab uvwcd": span [3, 6) "uvw"; pieces "ab" | " uv" | "wc" | "d" ("wc" crosses the right edge)
OFF_D = [(0, 2), (2, 5), (5, 7), (7, 8)]
# cardinal "ab rscd": span [3, 5) "rs"; pieces "ab" | " rs" | "cd" (" rs" reaches out only by its space)
OFF_C = [(0, 2), (2, 5), (5, 7)]


def test_span_pieces_overlap_rule():
    # PCE-01 (decision 9 (a): "every piece that overlaps the span's characters"): s < end and
    # e > start; touching the span at an edge is not overlapping; no piece raises
    p = mod("align.pieces")
    assert p.span_pieces(OFF_D, 3, 6) == (1, 3)
    assert p.span_pieces(OFF_C, 3, 5) == (1, 2)
    assert p.span_pieces([(0, 2), (2, 5), (5, 7)], 2, 5) == (1, 2)
    assert p.span_pieces([(0, 2), (2, 5), (5, 7)], 0, 7) == (0, 3)
    # cl. 15 (c): a standalone dummy-prefix ▁ has the range (0, 0), covers no character and is
    # left context, never a span piece, even for a span that starts at character 0
    assert p.span_pieces([(0, 0), (0, 4), (4, 9)], 0, 4) == (1, 2)
    with pytest.raises(ValueError):
        p.span_pieces(OFF_D, 4, 4)


def test_piece_cross_flags_a_piece_with_outside_characters():
    # PCE-02 (decision 9 (a): the `piece_cross` flag): a span piece covering a non-space
    # character outside the span crosses, on either edge; reaching out only by the leading
    # space of `▁` does not (qa reading, question 2)
    p = mod("align.pieces")
    assert p.piece_cross(OFF_D, "ab uvwcd", 3, 6) is True  # "wc": 'c' is outside
    assert p.piece_cross(OFF_C, "ab rscd", 3, 5) is False  # " rs": only the space is outside
    assert p.piece_cross([(0, 3), (3, 5), (5, 8)], "abuvw cd", 2, 5) is True  # "abu": 'a', 'b' outside
    # cl. 15 (b): span (3, 6) "uvw", as the comment means; the last piece now covers the text
    assert p.piece_cross([(0, 2), (2, 5), (5, 9)], "ab uvw cd", 3, 6) is True  # " uv" fine; "w cd" holds 'c', 'd'


def test_w_is_the_union_of_the_overlapping_pieces_frames():
    # PCE-03 (decision 9 (a): W is the union, over both candidates, of the frames of every
    # piece that overlaps the span's characters), hand-computed on 10 frames:
    # digit pieces at frames [0,2) [3,5) [5,6) [7,8): span pieces 1..2 -> W_d = (2, 7)
    # (it would be (2, 5) if the crossing piece "wc" were left out);
    # cardinal pieces at [0,2) [3,4) [6,8): span piece 1 -> W_c = (2, 6); W = (2, 7)
    p, w = mod("align.pieces"), mod("align.window")
    fr_d = [(0, 2), (3, 5), (5, 6), (7, 8)]
    fr_c = [(0, 2), (3, 4), (6, 8)]
    w_d = w.candidate_window(fr_d, *p.span_pieces(OFF_D, 3, 6), 10)
    w_c = w.candidate_window(fr_c, *p.span_pieces(OFF_C, 3, 5), 10)
    assert (w_d, w_c) == ((2, 7), (2, 6))
    assert w.common_window(w_d, w_c) == (2, 7)


# ---- score_span_edge on synthetic emissions (decisions 9, 12) -----------------------------------
def _candidates():
    C = mod("numbers.candidates").Candidate
    return [
        C("digit", True, "ab uvwcd", 3, 6),
        C("cardinal", True, "ab rscd", 3, 5),
        C("cardinal_v", False, "ab xcd", 3, 4),  # variant; " xc" crosses (holds 'c')
    ]


ENC = [
    ([10, 11, 12, 13], OFF_D),
    ([10, 21, 22], OFF_C),
    ([10, 31, 13], [(0, 2), (2, 5), (5, 6)]),
]


def _oracle(lp, ids, offs, s, e, blank=E.BLANK):
    ctc, w = mod("align.ctc"), mod("align.window")
    path = ctc.force_align(lp, ids, blank=blank)
    ranges = ctc.char_frame_ranges(path, len(ids), blank=blank)
    span = [i for i, (a, b) in enumerate(offs) if a < e and b > s]
    own = w.candidate_window(ranges, span[0], span[-1] + 1, lp.shape[0])
    return path, own, len(span)


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_score_span_edge_on_the_shared_piece_window(seed):
    # PCE-04 (decisions 9 (a), 12; 0001 §5.3, §6): W is the union of the two mains' piece
    # windows; every candidate, the variant included, is scored on that W (a variant never
    # widens it); sum, frames, span score, per-piece score, n_pieces, the candidate's own
    # piece_cross, and the full-sentence CTC loss (blank 2048)
    ctc = mod("align.ctc")
    lp = E.random_log_probs(12, seed=seed)
    cands = _candidates()
    scores = mod("scoring.span_score").score_span_edge(lp, cands, ENC, blank=E.BLANK)
    paths, owns, n_span = zip(*(_oracle(lp, ids, offs, c.span_start, c.span_end)
                                for c, (ids, offs) in zip(cands, ENC)))
    w = mod("align.window").common_window(owns[0], owns[1])
    assert [s.reading for s in scores] == ["digit", "cardinal", "cardinal_v"]
    for s, c, path, n, (ids, offs) in zip(scores, cands, paths, n_span, ENC):
        assert tuple(s.window) == w
        total = float(sum(lp[t, path[t]].double() for t in range(*w)))
        assert s.sum_logprob == pytest.approx(total, abs=1e-5)
        assert s.n_frames == w[1] - w[0]
        assert s.span_score == pytest.approx(total / s.n_frames, abs=1e-6)
        assert s.n_pieces == n
        assert s.per_piece == pytest.approx(total / n, abs=1e-6)
        assert s.per_char == pytest.approx(total / (c.span_end - c.span_start), abs=1e-6)
        assert s.sentence_loss == pytest.approx(ctc.sentence_ctc_loss(lp, ids, blank=E.BLANK), abs=1e-6)
    assert [s.piece_cross for s in scores] == [True, False, True]


def test_score_span_edge_needs_the_main_pair_to_fit():
    # PCE-05 (decision 7: a main candidate that cannot be aligned is never forced; the span is
    # excluded as `too_few_frames` by the driver): 3 frames for 4 digit pieces -> TooFewFrames
    lp = E.random_log_probs(3)
    with pytest.raises(mod("align.ctc").TooFewFrames):
        mod("scoring.span_score").score_span_edge(lp, _candidates()[:2], ENC[:2], blank=E.BLANK)


def test_a_variant_that_does_not_fit_is_left_out():
    # PCE-07 (clarification 9: "A variant that cannot be aligned is skipped and counted; the main
    # span is not excluded for it"): 8 frames fit both mains (4 and 3 pieces) but not a variant
    # of 7 pieces with 4 repeats (11 frames); the mains are scored exactly as without it
    C = mod("numbers.candidates").Candidate
    lp = E.random_log_probs(8, seed=4)
    variant = C("cardinal_v", False, "ab zzzzzcd", 3, 8)
    enc = ([10, 40, 40, 40, 40, 40, 13], [(0, 2), (2, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 10)])
    s = mod("scoring.span_score")
    got = s.score_span_edge(lp, _candidates()[:2] + [variant], ENC[:2] + [enc], blank=E.BLANK)
    want = s.score_span_edge(lp, _candidates()[:2], ENC[:2], blank=E.BLANK)
    assert [c.reading for c in got] == ["digit", "cardinal"]
    assert [(tuple(c.window), c.sum_logprob) for c in got] == [(tuple(c.window), c.sum_logprob) for c in want]


def test_score_span_edge_needs_one_main_pair():
    # PCE-06 (0001 §4, unchanged): exactly one main digit and one main cardinal
    with pytest.raises(ValueError):
        mod("scoring.span_score").score_span_edge(E.random_log_probs(12), _candidates()[1:], ENC[1:], blank=E.BLANK)


# ---- digit leak on the digit pieces (decision 10) -----------------------------------------------
def _leak_lp():
    rows = []
    for t in range(6):
        p = torch.full((E.V,), 1.0)
        if t == 0:
            p[2040] = 9000.0  # a digit piece outside W
        if t == 3:
            p[2035] = 4778.0  # "2" inside W: 4778 / (4778 + 2048) ~ 0.7
        if t == 4:
            p[5] = 40000.0  # a non-digit piece
            p[E.BLANK] = 1.0
        rows.append(p / p.sum())
    return torch.stack(rows).log().to(torch.float32)


def test_digit_leak_uses_the_digit_pieces_over_w():
    # LEAK-E01 (decision 10; 0001 §7): the maximum posterior of pieces 2033-2042 over the
    # frames of W from the unconstrained emissions; other pieces and frames outside W do not count
    s = mod("scoring.span_score")
    p, flagged = s.digit_leak_pieces(_leak_lp(), (2, 5), threshold=0.5)
    assert p == pytest.approx(4778.0 / (4778.0 + 2048.0), abs=1e-5)
    assert flagged is True
    assert s.digit_leak_pieces(_leak_lp(), (2, 5), threshold=0.75)[1] is False
    assert s.digit_leak_pieces(_leak_lp(), (4, 6), threshold=0.5)[0] < 0.01


def test_digit_leak_threshold_is_required_and_the_ids_are_the_digit_pieces():
    # LEAK-E02 (decision 11: model A's 0.5 is not carried over; the edge threshold is fixed on
    # TTS + TVSpeech): the threshold has no default; the default ids are EDGE_DIGIT_PIECE_IDS
    import inspect

    params = inspect.signature(mod("scoring.span_score").digit_leak_pieces).parameters
    assert params["threshold"].default is inspect.Parameter.empty
    assert params["threshold"].kind is inspect.Parameter.KEYWORD_ONLY
    assert tuple(params["digit_ids"].default) == E.DIGIT_IDS


def test_digit_leak_is_strictly_above_the_threshold():
    # LEAK-E03 (0001 §7: "above"): exactly the threshold is not flagged
    # (float32 log(0.5) gives back 0.5 in float32 and 0.4999999991 in float64: not above, either way)
    lp = E.uniform_log_probs(4, leak_id=2033, leak_p=0.5)
    p, flagged = mod("scoring.span_score").digit_leak_pieces(lp, (0, 4), threshold=0.5)
    assert p == pytest.approx(0.5, abs=1e-6)
    assert flagged is False


# ---- the real tokenizer (model; clarification 5) --------------------------------------------------
TEXTS = ["ห้องหมายเลข ยี่สิบ อยู่ที่ชั้นสาม", "ราคา สองศูนย์บาท ต่อชิ้น", "ในปีสองพันห้าร้อยหกสิบเจ็ด มีการเลือกตั้ง",
         "โทร ศูนย์แปดหนึ่งสองสามสี่ห้าหกเจ็ดแปด ได้เลย"]


@pytest.mark.model
def test_vocabulary_matches_the_model(edge_path):
    # PIECE-E01 (clarification 5; models-downloaded.md "Vocabulary spot checks"): 2,048 pieces
    # in id order equal to model_config.json `labels`; ▁ is 1880, "0"-"9" are 2033-2042,
    # <unk> is 0; blank (2048) is not a piece
    import json

    voc = mod("align.pieces").vocabulary()
    labels = json.loads((edge_path / "model_config.json").read_text(encoding="utf-8"))["labels"]
    assert voc == labels
    assert len(voc) == 2048 == E.BLANK
    assert voc[1880] == "▁" and voc[0] == "<unk>"
    assert [voc[i] for i in E.DIGIT_IDS] == list("0123456789")


@pytest.mark.model
@pytest.mark.parametrize("text", TEXTS)
def test_encode_offsets_cover_the_text_and_decode_round_trips(edge_path, text):
    # PIECE-E02 (decision 8: SentencePiece encodes the text normally, with ▁): ids are pieces
    # (no blank), offsets are contiguous and cover the text, the ▁ of a space belongs to the
    # piece after it, and decode gives the text back. Cl. 15 (b), (c): the canonical encoding
    # may start with SentencePiece's standalone dummy-prefix ▁ (id 1880), which covers no
    # character and has the range (0, 0); every other range is non-empty
    p = mod("align.pieces")
    ids, offs = p.encode(text)
    assert len(ids) == len(offs) > 0
    assert all(0 <= i < 2048 for i in ids)
    assert offs[0][0] == 0 and offs[-1][1] == len(text)
    k = 1 if offs[0] == (0, 0) and ids[0] == 1880 else 0  # SentencePiece's dummy prefix ▁: no character
    assert all(a[1] == b[0] for a, b in zip(offs, offs[1:]))
    assert all(a < b for a, b in offs[k:])
    for a, b in offs:
        assert text[a:b].strip() == text[a:b].lstrip(), (text, a, b)  # spaces only at a piece's start
    assert p.decode(ids) == text


@pytest.mark.model
@pytest.mark.parametrize("bad", ["½", "€", "数", "°"])
def test_unk_piece_is_refused(edge_path, bad):
    # PIECE-E03 (decision 8: "a candidate must encode with no <unk> piece. Otherwise the clip is
    # skipped and logged. This replaces the 80-character check")
    p = mod("align.pieces")
    with pytest.raises(mod("align.vocab").VocabError):
        p.encode_target(f"ราคา {bad} ยี่สิบบาท")
    ids, _ = p.encode_target("ราคา ยี่สิบบาท ฅน ฦ ๆ")  # outside model A's 80 symbols, inside edge's pieces
    assert E.UNK not in ids


def test_load_tokenizer_refuses_another_file(tmp_path, monkeypatch):
    # PIECE-E04 (clarification 5: "encoded with the downloaded tokenizer/tokenizer.model
    # (sha256 583a8eff…f1f9)"): a different file is refused before it is parsed
    d = tmp_path / E.EDGE_DIRNAME / "tokenizer"
    d.mkdir(parents=True)
    (d / "tokenizer.model").write_bytes(b"not the tokenizer")
    rec = tmp_path / E.EDGE_DIRNAME / ".cache" / "huggingface" / "download" / "tokenizer"
    rec.mkdir(parents=True)
    (rec / "tokenizer.model.metadata").write_text(f"{E.EDGE_REVISION}\n{'0' * 64}\n1.0\n", encoding="utf-8")
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    p = mod("align.pieces")
    cache_clear = getattr(p.load_tokenizer, "cache_clear", None)
    if cache_clear:
        cache_clear()
    with pytest.raises(RuntimeError, match="tokenizer"):
        p.load_tokenizer()
