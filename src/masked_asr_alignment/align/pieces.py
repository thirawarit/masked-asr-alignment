"""Edge's SentencePiece pieces (0010 decision 8, 9 (a); clarification 5).

Candidate texts are encoded with the downloaded `tokenizer/tokenizer.model`
through `sentencepiece` (no re-implementation), the canonical way: the text's own
spaces become `▁` at the start of the following piece, and SentencePiece's dummy
prefix `▁` is kept as it encodes it. Each piece gets a half-open character range
of the text; a space belongs to the piece after it.

A target must encode with no `<unk>` piece (`encode_target`, VocabError), which
replaces model A's 80-character check. `span_pieces` and `piece_cross` give the
pieces that overlap a span and whether one of them also covers a non-space
character outside it (decision 9 (a): W is widened to whole pieces, and the span
is flagged).
"""

from __future__ import annotations

import functools
import hashlib
from pathlib import Path
from typing import Sequence

import sentencepiece as spm

from masked_asr_alignment import constants as C
from masked_asr_alignment.align import edge as _edge
from masked_asr_alignment.align.model import _check_revision
from masked_asr_alignment.align.vocab import VocabError

__all__ = [
    "load_tokenizer",
    "encode",
    "encode_target",
    "decode",
    "vocabulary",
    "span_pieces",
    "piece_cross",
]

TOKENIZER_FILE = _edge.TOKENIZER_FILE  # tokenizer/tokenizer.model


@functools.lru_cache(maxsize=2)
def _load(path: str) -> spm.SentencePieceProcessor:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"{p} not found")
    data = p.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != C.EDGE_TOKENIZER_SHA256:
        raise RuntimeError(f"{TOKENIZER_FILE}: sha256 {got} differs from the pinned {C.EDGE_TOKENIZER_SHA256}")
    _check_revision(p.parent.parent, TOKENIZER_FILE, C.EDGE_REVISION)
    sp = spm.SentencePieceProcessor(model_proto=data)
    n = sp.get_piece_size()
    if n != C.EDGE_BLANK_ID or sp.unk_id() != C.EDGE_UNK_ID:
        raise RuntimeError(f"{TOKENIZER_FILE}: {n} pieces with <unk> at {sp.unk_id()}, expected "
                           f"{C.EDGE_BLANK_ID} with <unk> at {C.EDGE_UNK_ID}")
    digits = [sp.id_to_piece(i) for i in C.EDGE_DIGIT_PIECE_IDS]
    if digits != list("0123456789"):
        raise RuntimeError(f"{TOKENIZER_FILE}: pieces {list(C.EDGE_DIGIT_PIECE_IDS)} are {digits}, not the digits")
    return sp


def load_tokenizer() -> spm.SentencePieceProcessor:
    """The edge tokenizer, after its sha256 and its download record are checked (before parsing)."""
    return _load(str(_edge.edge_dir() / TOKENIZER_FILE))


def _char_index(text: str) -> dict[int, int]:
    """UTF-8 byte offset -> character offset, at every character boundary."""
    out, b = {}, 0
    for i, ch in enumerate(text):
        out[b] = i
        b += len(ch.encode("utf-8"))
    out[b] = len(text)
    return out


def encode(text: str) -> tuple[list[int], list[tuple[int, int]]]:
    """(piece ids, half-open character offsets into `text`), one offset per piece.

    The offsets are in order and cover the text: whitespace that SentencePiece
    leaves out of every piece goes to the piece after it. SentencePiece's dummy
    prefix `▁` alone at the start of the text has no character, so its range is
    empty, (0, 0).
    """
    sp = load_tokenizer()
    proto = sp.encode(text, return_type="proto")
    to_char = _char_index(text)
    ids: list[int] = []
    offs: list[tuple[int, int]] = []
    for piece in proto.pieces:
        if piece.begin not in to_char or piece.end not in to_char:
            raise RuntimeError(f"piece {piece.piece!r} of {text!r} does not start and end on characters")
        ids.append(int(piece.id))
        offs.append((to_char[piece.begin], to_char[piece.end]))
    if not ids:
        return ids, offs
    # whitespace outside every piece (runs, ends) goes to the next piece; trailing whitespace to the last
    fixed: list[tuple[int, int]] = []
    pos = 0
    for a, b in offs:
        if a < pos or b < a:
            raise RuntimeError(f"pieces of {text!r} overlap or go backwards at {(a, b)}")
        if a > pos and not text[pos:a].isspace():
            raise RuntimeError(f"characters {text[pos:a]!r} of {text!r} are in no piece")
        fixed.append((pos, b))
        pos = b
    if pos < len(text):
        if not text[pos:].isspace():
            raise RuntimeError(f"characters {text[pos:]!r} of {text!r} are in no piece")
        fixed[-1] = (fixed[-1][0], len(text))
    return ids, fixed


def encode_target(text: str) -> tuple[list[int], list[tuple[int, int]]]:
    """`encode(text)`, or VocabError if any piece is `<unk>` (0010 decision 8)."""
    ids, offs = encode(text)
    bad = sorted({text[a:b] for i, (a, b) in zip(ids, offs) if i == C.EDGE_UNK_ID})
    if bad:
        raise VocabError("text encodes with <unk> pieces for " + ", ".join(
            f"{s!r} ({' '.join(f'U+{ord(c):04X}' for c in s)})" for s in bad))
    return ids, offs


def decode(ids: Sequence[int]) -> str:
    """Text of piece ids (the blank is not a piece)."""
    return load_tokenizer().decode([int(i) for i in ids])


def vocabulary() -> list[str]:
    """The 2,048 pieces in id order."""
    sp = load_tokenizer()
    return [sp.id_to_piece(i) for i in range(sp.get_piece_size())]


def span_pieces(offsets: Sequence[tuple[int, int]], span_start: int, span_end: int) -> tuple[int, int]:
    """[i0, i1): the pieces overlapping the span's characters [span_start, span_end).

    A piece (s, e) overlaps if s < span_end and e > span_start; a piece that only
    touches an edge does not. ValueError if no piece overlaps.
    """
    if not span_start < span_end:
        raise ValueError(f"empty span [{span_start}, {span_end})")
    hits = [i for i, (s, e) in enumerate(offsets) if s < span_end and e > span_start]
    if not hits:
        raise ValueError(f"no piece overlaps the span [{span_start}, {span_end})")
    return hits[0], hits[-1] + 1


def piece_cross(offsets: Sequence[tuple[int, int]], text: str, span_start: int, span_end: int) -> bool:
    """True if a span piece also covers a non-whitespace character outside the span.

    A piece that reaches outside only by the space of its leading `▁` does not
    cross (0010 clarification 8 (a)).
    """
    i0, i1 = span_pieces(offsets, span_start, span_end)
    for s, e in offsets[i0:i1]:
        for j in range(s, e):
            if not span_start <= j < span_end and not text[j].isspace():
                return True
    return False
