"""The CTC head's vocabulary and the target check, 0001 §3.6.

The head has 80 symbols and would silently drop anything outside them, so every
target is checked character by character before alignment: one id per
character, or a `VocabError`. Nothing is ever mapped to <blank> or <unk>, and
nothing is normalized here (normalization belongs to `numbers.normalize`).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Iterable, Sequence

from masked_asr_alignment.constants import VOCAB_SIZE

__all__ = ["VocabError", "load_vocab", "encode_target", "targets_in_vocab"]

log = logging.getLogger(__name__)

BLANK_SYMBOL = "<blank>"
UNK_SYMBOL = "<unk>"
_SPECIAL = frozenset({BLANK_SYMBOL, UNK_SYMBOL})


class VocabError(ValueError):
    """A target character has no symbol in the head's vocabulary."""


def load_vocab(path: str | Path) -> list[str]:
    """Read "symbols" from `ctc_vocab.json`.

    Raises ValueError unless there are exactly VOCAB_SIZE symbols with "<blank>"
    at index 0 and no duplicates.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    symbols = data.get("symbols") if isinstance(data, dict) else None
    if not isinstance(symbols, list) or not all(isinstance(s, str) for s in symbols):
        raise ValueError(f"{path}: no list of string 'symbols'")
    if len(symbols) != VOCAB_SIZE:
        raise ValueError(f"{path}: {len(symbols)} symbols, expected {VOCAB_SIZE}")
    if symbols[0] != BLANK_SYMBOL:
        raise ValueError(f"{path}: symbol 0 is {symbols[0]!r}, expected {BLANK_SYMBOL!r}")
    if len(set(symbols)) != len(symbols):
        raise ValueError(f"{path}: duplicate symbols")
    return list(symbols)


def _index(symbols: Sequence[str]) -> dict[str, int]:
    return {s: i for i, s in enumerate(symbols) if s not in _SPECIAL and len(s) == 1}


def encode_target(target: str, symbols: Sequence[str]) -> list[int]:
    """One symbol id per character of `target` (0001 §3.6).

    Raises VocabError if any character is not a symbol, or is whitespace:
    alignment targets contain no space (0001 §3.5). `len(result) == len(target)`.
    """
    index = _index(symbols)
    bad = sorted({c for c in target if c not in index or c.isspace()})
    if bad:
        raise VocabError(
            "characters not allowed in an alignment target: "
            + ", ".join(f"{c!r} (U+{ord(c):04X})" for c in bad)
        )
    out = [index[c] for c in target]
    assert len(out) == len(target)
    return out


def targets_in_vocab(clip_id: str, texts: Iterable[str], symbols: Sequence[str]) -> bool:
    """True if every text encodes; otherwise False and one WARNING naming the clip.

    A clip that fails is skipped by the caller and never aligned silently.
    """
    failures: list[str] = []
    for text in texts:
        try:
            encode_target(text, symbols)
        except VocabError as e:
            failures.append(str(e))
    if failures:
        log.warning("clip %s skipped: target not in the vocabulary (%s)", clip_id, "; ".join(failures))
        return False
    return True
