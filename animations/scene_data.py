"""Loading the animation data: the extracted paths plus the recorded scores.

The scenes never compute a score. Span scores, sentence losses, decoder CEs and
the leak posterior come from the recorded run's `scores.jsonl` records (copied
into the extracted JSON by `extract_alignment.py`, which checked them against
a recomputation). Δ, ΔDEC and the winner come from `eval.metrics`, applied to
the `SpanResult` that `eval.run_io.span_results_from_records` builds from those
records.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from clips import BY_KEY, ClipRef, anim_data_path, run_dir

__all__ = ["Cand", "ClipData", "load_clip", "frame_states"]


@dataclass(frozen=True)
class Cand:
    reading: str
    main: bool
    text: str
    span_start: int
    span_end: int
    chars: list
    ids: list
    path: list
    char_ranges: list
    own_window: tuple
    path_logprob: list
    trellis_rows: tuple
    trellis_logprob: list
    recorded: dict

    @property
    def span_text(self) -> str:
        return self.text[self.span_start:self.span_end]

    @property
    def left(self) -> str:
        return self.text[: self.span_start]

    @property
    def right(self) -> str:
        return self.text[self.span_end:]


@dataclass
class ClipData:
    ref: ClipRef
    doc: dict
    candidates: list
    result: object  # eval.metrics.SpanResult
    delta: float  # CTC Δ = span score(cardinal) - span score(digit)
    decoder_delta: float  # ΔDEC = CE(digit) - CE(cardinal), sentence CE when bpe_cross
    ctc_winner: str
    decoder_winner: str
    winner: str  # by the span's deciding scorer
    eps: float
    eps_dec: float
    leak_threshold: float
    source_note: str

    @property
    def digit(self) -> Cand:
        return next(c for c in self.candidates if c.main and c.reading == "digit")

    @property
    def cardinal(self) -> Cand:
        return next(c for c in self.candidates if c.main and c.reading == "cardinal")

    @property
    def window(self) -> tuple:
        return tuple(self.doc["window"])

    @property
    def display(self) -> tuple:
        return tuple(self.doc["display_frames"])

    def __getattr__(self, name):  # doc fields as attributes (clip_id, span_id, n_frames, ...)
        doc = self.__dict__.get("doc")
        if doc is not None and name in doc:
            return doc[name]
        raise AttributeError(name)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_clip(key: str) -> ClipData:
    """The extracted data of clip `key` (see clips.py), with Δ and winners from eval.metrics."""
    from masked_asr_alignment.eval import metrics
    from masked_asr_alignment.eval.run_io import span_results_from_records

    ref = BY_KEY[key]
    path = anim_data_path(ref)
    if not path.is_file():
        raise FileNotFoundError(
            f"{path} is missing. Run animations/extract_alignment.py first (see animations/README.md)."
        )
    doc = json.loads(path.read_text(encoding="utf-8"))
    if (doc["clip_id"], doc["span_id"], doc["run_id"]) != (ref.clip_id, ref.span_id, ref.run_id):
        raise ValueError(f"{path} holds {doc['clip_id']} {doc['span_id']}, expected {ref.clip_id} {ref.span_id}")
    scores = run_dir(ref.run_id) / "scores.jsonl"
    if scores.is_file():
        if _sha256(scores) != doc["scores_sha256"]:
            raise ValueError(f"{scores} changed since the extraction; re-run extract_alignment.py")
        note = f"scores.jsonl sha256 {doc['scores_sha256'][:8]}… verified"
    else:
        note = "run folder not found; using the records copied at extraction"
    cands = [
        Cand(
            reading=c["reading"], main=c["main"], text=c["text"], span_start=c["span_start"],
            span_end=c["span_end"], chars=c["chars"], ids=c["ids"], path=c["path"],
            char_ranges=[tuple(x) for x in c["char_ranges"]], own_window=tuple(c["own_window"]),
            path_logprob=c["path_logprob"], trellis_rows=tuple(c["trellis_rows"]),
            trellis_logprob=c["trellis_logprob"], recorded=c["recorded"],
        )
        for c in doc["candidates"]
    ]
    (result,) = span_results_from_records([c.recorded for c in cands])
    eps, eps_dec = doc["settings"]["eps"], doc["settings"]["eps_dec"]
    return ClipData(
        ref=ref,
        doc=doc,
        candidates=cands,
        result=result,
        delta=metrics.delta(result),
        decoder_delta=metrics.decoder_delta(result),
        ctc_winner=metrics.span_winner(metrics.delta(result), eps),
        decoder_winner=metrics.span_winner(metrics.decoder_delta(result), eps_dec),
        winner=metrics.winner(result, eps, eps_dec),
        eps=eps,
        eps_dec=eps_dec,
        leak_threshold=doc["settings"]["leak_threshold"],
        source_note=note,
    )


def frame_states(cand: Cand, frames: range) -> list[tuple[str, int]]:
    """For each frame: ("char", k) if the path emits character k there, else ("blank", k).

    For a blank frame, k is the index of the next character, so the blank sits
    between characters k - 1 and k (the CTC trellis's blank state). This only
    reads `char_ranges`, the output of `align.ctc.char_frame_ranges`.
    """
    out = []
    ranges = cand.char_ranges
    for t in frames:
        k_next = 0
        state = None
        for k, (s, e) in enumerate(ranges):
            if s <= t < e:
                state = ("char", k)
                break
            if e <= t:
                k_next = k + 1
        out.append(state or ("blank", k_next))
    return out
