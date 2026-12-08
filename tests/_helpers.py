"""Test-only helpers: lazy imports, the model A vocabulary, synthetic emissions.

Imports of the package under test are lazy (inside each test) so that a
missing module shows up as a failing test, not as a collection error.
"""

from __future__ import annotations

import importlib
import itertools
import math
from types import ModuleType
from typing import Sequence

import torch


def mod(name: str) -> ModuleType:
    """Import `masked_asr_alignment.<name>` (fails the calling test if absent)."""
    return importlib.import_module(f"masked_asr_alignment.{name}")


# The 80 symbols of model A's CTC head, copied from
# models/typhoon-whisper-medium-ctc/ctc_vocab.json (head revision da0a5a69...).
# test_align_vocab.py::test_embedded_vocab_matches_model_file checks this copy
# against the real file when models/ is present.
VOCAB_SYMBOLS: list[str] = [
    "<blank>", "<unk>", " ", "%", ",", "-", ".",
    "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
    "ก", "ข", "ค", "ฆ", "ง", "จ", "ฉ", "ช", "ซ", "ญ", "ฎ", "ฏ", "ฐ", "ฑ", "ฒ",
    "ณ", "ด", "ต", "ถ", "ท", "ธ", "น", "บ", "ป", "ผ", "ฝ", "พ", "ฟ", "ภ", "ม",
    "ย", "ร", "ฤ", "ล", "ว", "ศ", "ษ", "ส", "ห", "ฬ", "อ", "ฮ",
    "ะ", "ั", "า", "ำ", "ิ", "ี", "ึ", "ื", "ุ", "ู", "เ", "แ", "โ", "ใ", "ไ",
    "็", "่", "้", "๊", "๋", "์",
]
assert len(VOCAB_SYMBOLS) == 80

# Characters a finished alignment target may contain: vocabulary symbols minus
# the special tokens, space, punctuation and digits (0001 §3.4, §3.5; 0000).
TARGET_CHARS: frozenset[str] = frozenset(
    s for s in VOCAB_SYMBOLS if len(s) == 1 and s not in " %,-.0123456789"
)

ARABIC_DIGITS = "0123456789"
THAI_DIGITS = "๐๑๒๓๔๕๖๗๘๙"

# A tiny vocabulary for synthetic alignment tests. Index 0 is the blank.
TINY_SYMBOLS: list[str] = ["<blank>", "a", "b", "c", "d", "e", "2", "5"]
TINY = {s: i for i, s in enumerate(TINY_SYMBOLS)}
BLANK = 0


def peaked_log_probs(
    frame_symbols: Sequence[str], symbols: Sequence[str] = TINY_SYMBOLS, peak: float = 0.9
) -> torch.Tensor:
    """(T, V) float32 log-probs: `peak` on the given symbol per frame, the rest spread evenly.

    Use "-" for a blank frame.
    """
    index = {s: i for i, s in enumerate(symbols)}
    v = len(symbols)
    rest = (1.0 - peak) / (v - 1)
    lp = torch.full((len(frame_symbols), v), math.log(rest), dtype=torch.float32)
    for t, s in enumerate(frame_symbols):
        lp[t, 0 if s == "-" else index[s]] = math.log(peak)
    return lp


def log_probs_from_probs(rows: Sequence[Sequence[float]]) -> torch.Tensor:
    """Turn explicit per-frame probability rows (each summing to 1) into float32 log-probs."""
    p = torch.tensor(rows, dtype=torch.float64)
    assert torch.allclose(p.sum(dim=1), torch.ones(p.shape[0], dtype=torch.float64))
    return p.log().to(torch.float32)


def ids(text: str, symbols: Sequence[str] = TINY_SYMBOLS) -> list[int]:
    index = {s: i for i, s in enumerate(symbols)}
    return [index[c] for c in text]


def ctc_collapse(path: Sequence[int], blank: int = BLANK) -> list[int]:
    out: list[int] = []
    prev = None
    for p in path:
        if p != blank and p != prev:
            out.append(p)
        prev = p
    return out


def brute_force_ctc_nll(log_probs: torch.Tensor, target: Sequence[int], blank: int = BLANK) -> float:
    """-log sum over every frame path that collapses to `target` (tiny T and V only)."""
    lp = log_probs.to(torch.float64)
    t_len, v = lp.shape
    terms = []
    for path in itertools.product(range(v), repeat=t_len):
        if ctc_collapse(path, blank) == list(target):
            terms.append(sum(lp[t, path[t]].item() for t in range(t_len)))
    assert terms, "target is unreachable in this many frames"
    m = max(terms)
    return -(m + math.log(sum(math.exp(x - m) for x in terms)))
