"""Test-only helpers for 0010 (typhoon-asr-edge): pinned values, a fake tokenizer,
synthetic 2,049-class emissions, and a fake edge model for the run driver.

Nothing here imports the package under test at import time (lazy imports, as in
`_helpers.py`), so a missing module shows up as a failing test.

The pinned values are copied from docs/research/models-downloaded.md §1-§2 on
`alignment-engineer/edge-conversion` @ db7fe0b; they are the oracle the
constants are checked against.
"""

from __future__ import annotations

import inspect
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from _helpers import mod

# ---- pinned values (models-downloaded.md §1-§2) -------------------------------------------------
EDGE_ID = "typhoon-ai/typhoon-asr-edge"
EDGE_REVISION = "da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8"
EDGE_NEMO_SHA256 = "5a66e44bf6467c91ca01898cd166c7c57dc1482f5da66026fc87102fd78aa3b9"
EDGE_CKPT_SHA256 = "cc8e47f1993e78f4629790b281a0172792bafddac5bc187927d4f367aec69b8e"
EDGE_SAFETENSORS_SHA256 = "b1d44889d4f9f4830d802f1e9caddcd414e2c0dd0419cfd7a264cc26957b7a30"
EDGE_CONFIG_SHA256 = "37df1e8ab6319e7d1fb01b0d76edf2b3b59d432e39144df909761f61703058f1"
EDGE_TOKENIZER_SHA256 = "583a8eff9711bf6aef637d83ee617c5fcf8d56b25cb18f3a9b3f3ed45402f1f9"
EDGE_DIRNAME = "typhoon-asr-edge"

V = 2049  # 2,048 SentencePiece pieces + blank
BLANK = 2048  # provisional (0010 clarification 3)
UNK = 0
DIGIT_IDS = tuple(range(2033, 2043))  # "0" ... "9"
FRAME_SECONDS = 0.08

# 0010 decision 13 and 14, verbatim
VALIDATION_CAVEAT = "edge's training data includes FLEURS Thai train; validation speakers may overlap with it."
NUMBER_STYLE_CAVEAT = ("How edge's training labels wrote numbers is not stated; a preference for one reading "
                       "may reflect the label convention rather than the audio.")


def ref_n_frames(n_samples: int) -> int:
    """Encoder frames for a clip of `n_samples` at 16 kHz (qa derivation, NeMo defaults).

    Centered STFT, n_fft 512, hop 160: L = n // 160 + 1 mel frames. Three stride-2
    convolutions with kernel 3 and padding 1 (dw_striding, 8x): L -> (L - 1) // 2 + 1,
    three times. 1 s -> 13, 2 s -> 26, 30 s -> 376.
    """
    L = n_samples // 160 + 1
    for _ in range(3):
        L = (L - 1) // 2 + 1
    return L


# ---- a fake SentencePiece-like tokenizer ---------------------------------------------------------
UNK_CHARS = frozenset("½€数°")
MERGED = ("บาทต่อ",)  # one piece that crosses a price span's right edge (piece_cross)


def _char_id(ch: str, after_space: bool) -> int:
    if ch in UNK_CHARS:
        return UNK
    base = 3 + ((ord(ch) + (7 if after_space else 0)) % 2000)  # 3 ... 2002: never a digit piece or blank
    return base


def fake_encode(text: str) -> tuple[list[int], list[tuple[int, int]]]:
    """(ids, char offsets) like SentencePiece with `▁`: a space joins the following piece.

    One piece per character, except that MERGED strings are one piece. Offsets are
    half-open, ordered and cover the text exactly. Characters in UNK_CHARS give id 0.
    """
    ids: list[int] = []
    offs: list[tuple[int, int]] = []
    i, n = 0, len(text)
    while i < n:
        start = i
        lead_space = False
        while i < n and text[i] == " ":
            i += 1
            lead_space = True
        if i == n:  # trailing spaces: one piece
            ids.append(3)
            offs.append((start, n))
            break
        merged = next((m for m in MERGED if text.startswith(m, i)), None)
        if merged is not None:
            ids.append(2003 + MERGED.index(merged))
            i += len(merged)
        else:
            ids.append(_char_id(text[i], lead_space))
            i += 1
        offs.append((start, i))
    return ids, offs


# ---- synthetic emissions ---------------------------------------------------------------------------
def uniform_log_probs(t: int, leak_id: int | None = None, leak_p: float = 0.6) -> torch.Tensor:
    """(t, 2049) float32: uniform, or `leak_p` on one digit piece in every frame."""
    if leak_id is None:
        return torch.full((t, V), math.log(1.0 / V), dtype=torch.float32)
    lp = torch.full((t, V), math.log((1.0 - leak_p) / (V - 1)), dtype=torch.float32)
    lp[:, leak_id] = math.log(leak_p)
    return lp


def random_log_probs(t: int, seed: int = 0, scale: float = 3.0) -> torch.Tensor:
    g = torch.Generator().manual_seed(seed)
    return torch.log_softmax(torch.randn(t, V, generator=g, dtype=torch.float64) * scale, dim=-1).to(torch.float32)


# ---- the fake edge model for eval.run ------------------------------------------------------------
FAKE_RECORD = {
    "model_id": EDGE_ID,
    "revision": EDGE_REVISION,
    "files": {"model.safetensors": "a" * 64, "model_config.json": "b" * 64, "tokenizer/tokenizer.model": "c" * 64},
}


def _forbidden(name: str):
    def boom(*a, **k):  # noqa: ANN002, ANN003
        raise AssertionError(f"{name} was called in an edge run (0010 decisions 1, 5)")
    return boom


def _setattr_if(monkeypatch: pytest.MonkeyPatch, module_name: str, attr: str, value) -> None:
    try:
        m = mod(module_name)
    except ImportError:
        return
    if hasattr(m, attr):
        monkeypatch.setattr(m, attr, value)


class EdgeFake:
    """The run driver with a fake edge model; no model files, no data, no sentencepiece.

    Patches (the driver must look these up when it runs):
    - `align.edge.load_edge` -> SimpleNamespace(device="cpu", module=None, record=FAKE_RECORD);
    - `align.emissions.edge_log_probs` -> uniform (T, 2049) log-probs with T from
      `ref_n_frames`; on a clip whose id holds "leak", digit piece 2035 has 0.6 in every frame;
    - `align.pieces.encode` -> `fake_encode` (every tokenization in the run goes through it);
    - `data.audio.load_audio` -> a constant signal of the clip's length.
    Model A and the 0002 decoder are poisoned: `align.model.load_model_a`, `head_symbols`,
    `align.emissions.clip_log_probs`, `scoring.decoder_score.decoder_token_logprobs` and
    `token_char_offsets` raise AssertionError if called.
    The edge thresholds are set on `constants` (`EDGE_EPS`, `EDGE_LEAK_THRESHOLD`) unless
    `fixed=False`, which sets both to None (not yet fixed, decision 11).
    `EDGE_TVSPEECH_APPROVED_RUN_ID` starts as None (no TVSpeech run approved yet,
    clarification 6); `approve(run_dir)` sets it to the run folder's name, as the lead
    does after the user's review.
    """

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, fixed: bool = True,
                 eps: float = 0.05, leak: float = 0.5):
        self.tmp = tmp_path
        self.mp = monkeypatch
        self.load_calls = 0
        consts = mod("constants")
        monkeypatch.setattr(consts, "EDGE_EPS", eps if fixed else None, raising=False)
        monkeypatch.setattr(consts, "EDGE_LEAK_THRESHOLD", leak if fixed else None, raising=False)
        monkeypatch.setattr(consts, "EDGE_TVSPEECH_APPROVED_RUN_ID", None, raising=False)
        self.eps, self.leak = eps, leak
        self.models = tmp_path / "models"
        (self.models / EDGE_DIRNAME).mkdir(parents=True)
        monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(self.models))
        self.data = tmp_path / "data"
        (self.data / "interim" / "manifests").mkdir(parents=True)
        monkeypatch.setattr(mod("align.edge"), "load_edge", self.load_edge, raising=False)
        monkeypatch.setattr(mod("align.emissions"), "edge_log_probs", self.edge_log_probs, raising=False)
        monkeypatch.setattr(mod("align.pieces"), "encode", fake_encode, raising=False)
        monkeypatch.setattr(mod("data.audio"), "load_audio", self.load_audio)
        for module_name, attr in (("align.model", "load_model_a"), ("align.model", "head_symbols"),
                                  ("align.emissions", "clip_log_probs"),
                                  ("scoring.decoder_score", "decoder_token_logprobs"),
                                  ("scoring.decoder_score", "token_char_offsets")):
            _setattr_if(monkeypatch, module_name, attr, _forbidden(f"{module_name}.{attr}"))

    # -- fakes -------------------------------------------------------------------------------
    def load_edge(self):
        self.load_calls += 1
        return SimpleNamespace(device="cpu", module=None, record=json.loads(json.dumps(FAKE_RECORD)))

    def load_audio(self, clip, root=None, target_sr=16000):
        return np.full(clip.n_samples, 0.2 if "leak" in clip.clip_id else 0.1, dtype=np.float32)

    def edge_log_probs(self, audio, sr):
        t = ref_n_frames(len(audio))
        leak = math.isclose(float(audio[0]), 0.2, abs_tol=1e-6)
        return uniform_log_probs(t, leak_id=2035 if leak else None)

    # -- inputs ------------------------------------------------------------------------------
    def manifest(self, name: str, dataset: str, texts: dict[str, str], seconds: float = 10.0,
                 clip_seconds: dict[str, float] | None = None, splits: dict[str, str] | None = None,
                 dropped: list[dict] | None = None) -> Path:
        clips = mod("data.clips")
        rows = []
        for cid, t in texts.items():
            s = (clip_seconds or {}).get(cid, seconds)
            rows.append(clips.Clip(
                clip_id=cid, dataset=dataset, split=(splits or {}).get(cid, "test"), transcript=t, duration_s=s,
                sample_rate=16000, n_samples=int(round(s * 16000)), audio_path=f"raw/fake/{cid}.wav",
                license="test", source_revision="fake",
                fleurs_sentence_id=f"sent-{cid}" if dataset.startswith("fleurs") else None))
        path = self.data / "interim" / "manifests" / f"{name}.jsonl"
        mod("data.manifest").write_manifest(path, rows)
        meta = {"dataset": dataset, "dropped": dropped or []}
        path.with_name(f"{name}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return path

    def run(self, manifest: Path, out: str, **kw):
        kw.setdefault("n_resamples", 50)
        kw.setdefault("model", "edge")
        return mod("eval.run").run_dataset(manifest, self.tmp / out, data_root=self.data, **kw)

    def approve(self, run_dir: Path) -> str:
        """Record `run_dir` as the user-approved edge TVSpeech run (0010 cl. 6); its id is the folder name."""
        rid = Path(run_dir).name
        self.mp.setattr(mod("constants"), "EDGE_TVSPEECH_APPROVED_RUN_ID", rid, raising=False)
        return rid


# ---- model A runs after the edge build (0010 decision 1; catalog "Retirement") -----------------
def model_a_kw() -> dict:
    """{"model": "model_a"} once `eval.run.run_dataset` takes a `model` keyword, else {}.

    The model-A driver tests (RUND, RGRP, RVAR, PROV, E2E, SMK) name model A explicitly
    when the driver can run both models (retirement option K in the catalog); before the
    edge build this is a no-op, so they are unchanged.
    """
    try:
        params = inspect.signature(mod("eval.run").run_dataset).parameters
    except Exception:  # noqa: BLE001 - a missing driver fails in the tests themselves
        return {}
    return {"model": "model_a"} if "model" in params else {}


def model_a_argv() -> list[str]:
    """["--model", "model_a"] for `eval.run.main` under the same condition as `model_a_kw`."""
    return ["--model", "model_a"] if model_a_kw() else []
