"""Device selection, exact fp32 numerics and audio preparation for the edge model.

The model itself is loaded by `align.edge.load_edge`. Everything runs in exact
fp32 (TF32 off) on the device `device()` selects: `$MASKED_ASR_DEVICE` if set,
else CUDA, else MPS, else the CPU (0009).
"""

from __future__ import annotations

import os
import re

import numpy as np
import torch

from masked_asr_alignment.constants import MAX_CLIP_SECONDS

MODELS_DIR_ENV = "MASKED_ASR_MODELS_DIR"
SAMPLE_RATE = 16000

DEVICE_ENV = "MASKED_ASR_DEVICE"
# cuda, cuda:N (decimal, no leading zero: torch rejects "cuda:01"), mps, cpu; matched exactly
_DEVICE_VALUE = re.compile(r"cuda(?::(0|[1-9][0-9]*))?|mps|cpu")


def device() -> str:
    """The device the model runs on (0009 decision 2).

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


# --------------------------------------------------------------------------- #
# Audio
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
