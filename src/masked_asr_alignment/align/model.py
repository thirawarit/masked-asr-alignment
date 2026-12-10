"""Loading model A offline from local files (0000 decision 1; 0002 change 3).

Model A = the CTC head `HEAD_ID@HEAD_REVISION` on the frozen encoder
`ENCODER_ID@ENCODER_REVISION`. Both are read from the git-ignored models folder:
`$MASKED_ASR_MODELS_DIR`, else the first ancestor of this file holding
`models/typhoon-whisper-medium-ctc/ctc_vocab.json` (`<repo>/models`, also found
from an agent worktree inside the main checkout).

Safety rules (hard):
- weights come only from `.safetensors` files; nothing is unpickled;
- configs, feature extractor and tokenizer load with `local_files_only=True`;
  no remote code is trusted and nothing is downloaded;
- the CTC head is re-implemented below from its config and state dict; the
  Python file shipped next to the head weights is never imported or run;
- the pinned revisions are checked against the Hub download metadata.

The full Whisper model (encoder + decoder) is loaded once and shared: the encoder
feeds the CTC head (emissions) and the decoder (0002 teacher-forced scorer). The
checkpoint has no `proj_out` tensor, so it is tied to the decoder embedding.
Everything runs in exact fp32 (TF32 off) on the device `device()` selects:
`$MASKED_ASR_DEVICE` if set, else CUDA, else MPS, else the CPU (0009).
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import re
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from masked_asr_alignment.constants import (
    ENCODER_ID,
    ENCODER_REVISION,
    HEAD_ID,
    HEAD_REVISION,
    MAX_CLIP_SECONDS,
    VOCAB_SIZE,
)

MODELS_DIR_ENV = "MASKED_ASR_MODELS_DIR"
ENCODER_DIRNAME = ENCODER_ID.split("/")[-1]  # typhoon-whisper-medium
HEAD_DIRNAME = HEAD_ID.split("/")[-1]  # typhoon-whisper-medium-ctc
SAMPLE_RATE = 16000


def models_dir() -> Path:
    """The models folder: `$MASKED_ASR_MODELS_DIR`, else `<repo>/models` found upwards."""
    env = os.environ.get(MODELS_DIR_ENV)
    if env:
        p = Path(env)
        if not p.is_dir():
            raise FileNotFoundError(f"{MODELS_DIR_ENV} does not exist: {p}")
        return p.resolve()
    for base in Path(__file__).resolve().parents:
        if (base / "models" / HEAD_DIRNAME / "ctc_vocab.json").is_file():
            return (base / "models").resolve()
    raise FileNotFoundError(f"no models/{HEAD_DIRNAME} found above {Path(__file__).resolve()}; set {MODELS_DIR_ENV}")


DEVICE_ENV = "MASKED_ASR_DEVICE"
# cuda, cuda:N (decimal, no leading zero: torch rejects "cuda:01"), mps, cpu; matched exactly
_DEVICE_VALUE = re.compile(r"cuda(?::(0|[1-9][0-9]*))?|mps|cpu")


def device() -> str:
    """The device of model A (0009 decision 2).

    `$MASKED_ASR_DEVICE` if set and not empty, matched exactly against `cuda`,
    `cuda:N`, `mps`, `cpu` and returned as given; else `cuda` if CUDA is
    available, else `mps` if MPS is available, else `cpu`.

    Raises ValueError for any other value, and RuntimeError when the requested
    device is not available. Never falls back to another device.
    """
    want = os.environ.get(DEVICE_ENV, "")
    if want:
        m = _DEVICE_VALUE.fullmatch(want)
        if m is None:
            raise ValueError(f"{DEVICE_ENV}={want!r} is not one of cuda, cuda:N, mps, cpu")
        if want.startswith("cuda"):
            if not torch.cuda.is_available():
                raise RuntimeError(
                    f"{DEVICE_ENV}={want} requested, but CUDA is not available "
                    f"(torch {torch.__version__}, torch.version.cuda={torch.version.cuda}); "
                    "on an NVIDIA machine install with `uv sync --frozen --project cuda` "
                    "and run with `uv run --frozen --project cuda ...` "
                    "(plain `uv run` uses the root .venv with CPU torch)"
                )
            n, idx = torch.cuda.device_count(), int(m.group(1) or 0)
            if idx >= n:
                raise RuntimeError(f"{DEVICE_ENV}={want} requested, but this machine has {n} CUDA device(s)")
        elif want == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError(f"{DEVICE_ENV}=mps requested, but MPS is not available")
        return want
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def configure_fp32_numerics() -> None:
    """Exact fp32 (0009 decision 3): TF32 off for cuBLAS matmul and cuDNN.

    Uses the legacy `allow_tf32` flags only: torch 2.15 raises on reading them
    once the newer `fp32_precision` API has been used. Needs no GPU; idempotent.
    """
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False


def torch_provenance(dev: str) -> dict:
    """torch build and numerics of a run on `dev` (0009 decision 5), JSON-ready.

    `cuda_version` is the CUDA version torch was built with (None on a CPU or
    MPS build), not the driver's. `gpu_name` is the name of the GPU `dev` uses
    (the current device for plain `cuda`), None for `mps` and `cpu`. `tf32` is
    read when called.
    """
    d = torch.device(dev)
    gpu_name = None
    if d.type == "cuda":
        gpu_name = str(torch.cuda.get_device_name(torch.cuda.current_device() if d.index is None else d.index))
    return {
        "torch_version": str(torch.__version__),
        "cuda_version": torch.version.cuda,
        "gpu_name": gpu_name,
        "tf32": {
            "cuda_matmul": bool(torch.backends.cuda.matmul.allow_tf32),
            "cudnn": bool(torch.backends.cudnn.allow_tf32),
        },
    }


def _check_revision(repo_dir: Path, filename: str, revision: str) -> None:
    """The Hub download metadata of `filename` must name the pinned commit."""
    meta = repo_dir / ".cache" / "huggingface" / "download" / f"{filename}.metadata"
    if not meta.is_file():
        raise RuntimeError(f"no download record for {repo_dir.name}/{filename}; cannot verify revision {revision}")
    recorded = meta.read_text(encoding="utf-8").splitlines()[0].strip()
    if recorded != revision:
        raise RuntimeError(f"{repo_dir.name}/{filename} is at revision {recorded}, pinned {revision}")


# --------------------------------------------------------------------------- #
# CTC head (re-implemented from its state dict)
# --------------------------------------------------------------------------- #
class CTCHead(nn.Module):
    """Pre-norm Transformer + linear over the Whisper encoder output.

    Parameter names match `head.safetensors`: `proj`, `layers.layers.N`, `ln`, `out`.
    """

    def __init__(self, d_in: int, d_model: int, n_layers: int, n_heads: int, ffn: int, vocab_size: int) -> None:
        super().__init__()
        self.proj = nn.Linear(d_in, d_model)
        self.act = nn.GELU()
        layer = nn.TransformerEncoderLayer(
            d_model, n_heads, ffn, dropout=0.0, activation="gelu", batch_first=True, norm_first=True
        )
        self.layers = nn.TransformerEncoder(layer, n_layers, enable_nested_tensor=False)
        self.ln = nn.LayerNorm(d_model)
        self.out = nn.Linear(d_model, vocab_size)

    def forward(self, h: torch.Tensor) -> torch.Tensor:  # [B, T, d_in] -> [B, T, V] logits
        return self.out(self.ln(self.layers(self.act(self.proj(h)))))


def _load_head(head_dir: Path) -> tuple[CTCHead, list[str]]:
    from safetensors.torch import load_file

    from masked_asr_alignment.align.vocab import load_vocab

    for f in ("config.json", "ctc_vocab.json", "head.safetensors"):
        _check_revision(head_dir, f, HEAD_REVISION)
    cfg = json.loads((head_dir / "config.json").read_text(encoding="utf-8"))
    symbols = load_vocab(head_dir / "ctc_vocab.json")
    if cfg.get("encoder_id") != ENCODER_ID or cfg.get("encoder_revision") != ENCODER_REVISION:
        raise RuntimeError(f"head expects encoder {cfg.get('encoder_id')}@{cfg.get('encoder_revision')}")
    if cfg.get("upsample") != 1 or float(cfg.get("base_frames_per_sec", 0)) != 50.0:
        raise RuntimeError("only upsample=1 heads at 50 frames per second are supported")
    sd = load_file(str(head_dir / "head.safetensors"))
    n_layers = 1 + max(int(k.split(".")[2]) for k in sd if k.startswith("layers.layers."))
    shapes = {
        "d_in": sd["proj.weight"].shape[1],
        "d_model": sd["proj.weight"].shape[0],
        "ffn": sd["layers.layers.0.linear1.weight"].shape[0],
        "n_layers": n_layers,
        "vocab_size": sd["out.weight"].shape[0],
    }
    for k, v in shapes.items():
        if int(cfg[k]) != int(v):
            raise RuntimeError(f"head config {k}={cfg[k]} but the state dict has {v}")
    if shapes["vocab_size"] != VOCAB_SIZE or len(symbols) != VOCAB_SIZE:
        raise RuntimeError("head vocabulary size mismatch")
    head = CTCHead(shapes["d_in"], shapes["d_model"], n_layers, int(cfg["n_heads"]), shapes["ffn"], VOCAB_SIZE)
    head.load_state_dict(sd, strict=True)
    return head.float().eval(), symbols


# --------------------------------------------------------------------------- #
# Whisper (encoder + decoder), tied proj_out
# --------------------------------------------------------------------------- #
def _load_whisper(enc_dir: Path):
    from safetensors.torch import load_file
    from transformers import WhisperConfig, WhisperForConditionalGeneration

    for f in ("config.json", "model.safetensors", "preprocessor_config.json", "tokenizer.json"):
        _check_revision(enc_dir, f, ENCODER_REVISION)
    config = WhisperConfig.from_pretrained(str(enc_dir), local_files_only=True)
    config._attn_implementation = "sdpa"
    sd = load_file(str(enc_dir / "model.safetensors"))
    if "proj_out.weight" in sd:
        raise RuntimeError("unexpected untied proj_out in the checkpoint")
    sd["proj_out.weight"] = sd["model.decoder.embed_tokens.weight"]  # tie (0002 change 3)
    with torch.device("meta"):
        model = WhisperForConditionalGeneration(config)
    model.load_state_dict(sd, strict=True, assign=True)
    del sd
    meta_left = [
        n for n, t in list(model.named_parameters(remove_duplicate=False)) + list(model.named_buffers()) if t.is_meta
    ]
    if meta_left:
        raise RuntimeError(f"tensors left on the meta device: {meta_left[:5]}")
    model.proj_out.weight = model.model.decoder.embed_tokens.weight
    return model.float().eval()


@dataclass(frozen=True)
class ModelA:
    whisper: object  # WhisperForConditionalGeneration
    head: CTCHead
    feature_extractor: object  # WhisperFeatureExtractor
    tokenizer: object  # WhisperTokenizer (fast, offsets supported)
    symbols: list[str]
    device: str


@functools.lru_cache(maxsize=1)
def _load_tokenizer(root: str):
    from transformers import WhisperTokenizerFast

    enc_dir = Path(root) / ENCODER_DIRNAME
    for f in ("tokenizer.json", "tokenizer_config.json", "added_tokens.json", "special_tokens_map.json"):
        _check_revision(enc_dir, f, ENCODER_REVISION)
    tok = WhisperTokenizerFast.from_pretrained(str(enc_dir), local_files_only=True)
    if not getattr(tok, "is_fast", False):
        raise RuntimeError("the tokenizer must be a fast tokenizer (character offsets are needed)")
    return tok


def load_tokenizer():
    """The Whisper tokenizer of the pinned encoder checkpoint (no weights loaded)."""
    return _load_tokenizer(str(models_dir()))


@functools.lru_cache(maxsize=1)
def _load(root: str, dev: str) -> ModelA:
    from transformers import WhisperFeatureExtractor

    base = Path(root)
    enc_dir, head_dir = base / ENCODER_DIRNAME, base / HEAD_DIRNAME
    head, symbols = _load_head(head_dir)
    whisper = _load_whisper(enc_dir)
    fe = WhisperFeatureExtractor.from_pretrained(str(enc_dir), local_files_only=True)
    tok = _load_tokenizer(root)
    if fe.sampling_rate != SAMPLE_RATE or fe.hop_length != 160:
        raise RuntimeError("unexpected feature extractor settings")
    whisper.to(dev)
    head.to(dev)
    if whisper.proj_out.weight.data_ptr() != whisper.model.decoder.embed_tokens.weight.data_ptr():
        raise RuntimeError("proj_out is not tied to the decoder embedding")
    return ModelA(whisper, head, fe, tok, symbols, dev)


def load_model_a() -> ModelA:
    """Model A from `models_dir()` on `device()`, loaded once per process (about 3 GB, fp32).

    The device is resolved first, so an invalid or missing device stops the run
    before any model file is read. TF32 is turned off on every call (0009 dec. 3).
    """
    dev = device()
    configure_fp32_numerics()
    return _load(str(models_dir()), dev)


def head_symbols() -> list[str]:
    """The head's 80 symbols from the pinned `ctc_vocab.json` (no weights loaded)."""
    from masked_asr_alignment.align.vocab import load_vocab

    head_dir = models_dir() / HEAD_DIRNAME
    _check_revision(head_dir, "ctc_vocab.json", HEAD_REVISION)
    return load_vocab(head_dir / "ctc_vocab.json")


# --------------------------------------------------------------------------- #
# Audio -> encoder states (computed once per clip, shared by both scorers)
# --------------------------------------------------------------------------- #
def prepare_audio(audio: np.ndarray, sr: int) -> np.ndarray:
    """float32 mono at 16 kHz; ValueError for audio over MAX_CLIP_SECONDS."""
    a = np.asarray(audio, dtype=np.float32)
    if a.ndim == 2:
        a = a.mean(axis=1, dtype=np.float32)
    if a.ndim != 1 or a.size == 0:
        raise ValueError(f"audio must be a non-empty mono array, got shape {a.shape}")
    if int(sr) <= 0:
        raise ValueError(f"bad sample rate {sr!r}")
    if a.size / int(sr) > MAX_CLIP_SECONDS:
        raise ValueError(f"audio of {a.size / int(sr):.3f} s is longer than the {MAX_CLIP_SECONDS} s window")
    if int(sr) != SAMPLE_RATE:
        import librosa

        a = librosa.resample(a, orig_sr=int(sr), target_sr=SAMPLE_RATE, res_type="soxr_hq").astype(np.float32)
        a = a[: int(MAX_CLIP_SECONDS * SAMPLE_RATE)]
    if not np.isfinite(a).all():
        raise ValueError("audio has non-finite samples")
    return np.ascontiguousarray(a)


_ENCODER_CACHE: OrderedDict[tuple[str, str, str], tuple[torch.Tensor, int]] = OrderedDict()
_ENCODER_CACHE_SIZE = 3  # the current clip, the 1 s of silence, one spare


def encoder_states(audio: np.ndarray, sr: int) -> tuple[torch.Tensor, int]:
    """(encoder output [1, 1500, d] on the model device, number of real frames).

    The input is padded to one 30 s window; the real frame count comes from the
    feature extractor's attention mask. Cached on the audio content, so the
    encoder runs once per clip for the CTC head and the decoder, and once for
    the 1 s of silence used by the prior-subtracted score.
    """
    a = prepare_audio(audio, sr)
    m = load_model_a()
    key = (str(models_dir()), m.device, hashlib.sha256(a.tobytes()).hexdigest())
    if key in _ENCODER_CACHE:
        _ENCODER_CACHE.move_to_end(key)
        return _ENCODER_CACHE[key]
    fb = m.feature_extractor(a, sampling_rate=SAMPLE_RATE, return_attention_mask=True, return_tensors="pt")
    mel_len = int(fb.attention_mask.sum())
    n_frames = (mel_len - 1) // 2 + 1
    with torch.inference_mode():
        h = m.whisper.model.encoder(input_features=fb.input_features.to(m.device, torch.float32)).last_hidden_state
    _ENCODER_CACHE[key] = (h, n_frames)
    while len(_ENCODER_CACHE) > _ENCODER_CACHE_SIZE:
        _ENCODER_CACHE.popitem(last=False)
    return h, n_frames
