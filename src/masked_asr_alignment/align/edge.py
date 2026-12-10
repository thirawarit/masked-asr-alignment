"""Our own loader for `typhoon-ai/typhoon-asr-edge` (0010 decisions 3, 4, 15).

The model is read only from the converted files in `models/typhoon-asr-edge/`:
`model.safetensors` (weights) and `model_config.json` (the archive's YAML as plain
JSON). Both, and `tokenizer/tokenizer.model`, are hash-checked against
`constants` before anything is parsed. The original archive is never opened here;
the one-time conversion is a separate command (0010 clarification 11).

NeMo is not used. Re-implemented from the config and the state dict:
- the front end (`log_mel_features`): pre-emphasis, centered STFT with the stored
  Hann window, power spectrum, the stored mel filterbank, log with a guard, and
  per-feature normalization. The values the YAML does not state are NeMo's usual
  defaults, kept as named constants (0010 clarification 1, [ASSUMPTION]);
- the FastConformer encoder: `dw_striding` 8x subsampling, relative-position
  multi-head attention (Transformer-XL style, untied biases), macaron feed-forward
  and the convolution module with batch norm;
- the auxiliary CTC head: a 1x1 convolution to 2,049 classes, then log-softmax.

The TDT decoder and joint (`decoder.*`, `joint.*`) are not used and not built.
Everything is fp32; the device follows 0009 (`align.model.device()`), with TF32 off.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from masked_asr_alignment import constants as C
from masked_asr_alignment.align.model import MODELS_DIR_ENV, _check_revision, configure_fp32_numerics, device

__all__ = [
    "EDGE_DIRNAME",
    "EdgeModel",
    "edge_dir",
    "check_edge_files",
    "log_mel_features",
    "build_edge",
    "load_edge",
]

EDGE_DIRNAME = "typhoon-asr-edge"
WEIGHTS_FILE = "model.safetensors"
CONFIG_FILE = "model_config.json"
TOKENIZER_FILE = "tokenizer/tokenizer.model"
UNUSED_PREFIXES = ("decoder.", "joint.")  # the TDT prediction net and joint (0010 decision 5)


# --------------------------------------------------------------------------- #
# Files
# --------------------------------------------------------------------------- #
def edge_dir() -> Path:
    """`$MASKED_ASR_MODELS_DIR/typhoon-asr-edge`, else `<ancestor>/models/typhoon-asr-edge`.

    The upward search also finds the main checkout's models/ from an agent
    worktree. Model A's files are not needed (0010 clarification 6b).
    """
    return _find_edge_dir()


def _find_edge_dir() -> Path:
    env = os.environ.get(MODELS_DIR_ENV)
    if env:
        p = Path(env)
        if not p.is_dir():
            raise FileNotFoundError(f"{MODELS_DIR_ENV} does not exist: {p}")
        return (p / EDGE_DIRNAME).resolve()
    for base in Path(__file__).resolve().parents:
        if (base / "models" / EDGE_DIRNAME).is_dir():
            return (base / "models" / EDGE_DIRNAME).resolve()
    raise FileNotFoundError(f"no models/{EDGE_DIRNAME} found above {Path(__file__).resolve()}; set {MODELS_DIR_ENV}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _safetensors_metadata(path: Path) -> dict:
    from safetensors import safe_open

    with safe_open(str(path), framework="pt") as f:
        return dict(f.metadata() or {})


def check_edge_files(edge_dir: Path | None = None) -> dict:
    """Check the three files the project reads, before anything is parsed or loaded.

    - sha256 of `model.safetensors`, `model_config.json` and `tokenizer/tokenizer.model`
      against `constants` (read when called);
    - the safetensors header names the pinned repo and revision and the recorded
      sha256 of the source archive and of its inner checkpoint;
    - the tokenizer's `hf download` record names `EDGE_REVISION`.

    Raises FileNotFoundError for a missing file and RuntimeError, naming the file,
    for any mismatch. Returns {"model_id", "revision", "files": {name: sha256}}.
    """
    d = Path(edge_dir) if edge_dir is not None else _find_edge_dir()
    paths = {name: d / name for name in (WEIGHTS_FILE, CONFIG_FILE, TOKENIZER_FILE)}
    for name, p in paths.items():
        if not p.is_file():
            raise FileNotFoundError(f"{p} not found (the edge model needs {name}; see README, model files)")
    expected = {
        WEIGHTS_FILE: C.EDGE_SAFETENSORS_SHA256,
        CONFIG_FILE: C.EDGE_CONFIG_SHA256,
        TOKENIZER_FILE: C.EDGE_TOKENIZER_SHA256,
    }
    files: dict[str, str] = {}
    for name in (WEIGHTS_FILE, CONFIG_FILE, TOKENIZER_FILE):
        got = sha256_file(paths[name])
        if got != expected[name]:
            raise RuntimeError(f"{d.name}/{name}: sha256 {got} differs from the pinned {expected[name]}")
        files[name] = got
        if name == WEIGHTS_FILE:
            meta = _safetensors_metadata(paths[name])
            want = {
                "source_repo": C.EDGE_ID,
                "source_revision": C.EDGE_REVISION,
                "source_nemo_sha256": C.EDGE_NEMO_SHA256,
                "source_ckpt_sha256": C.EDGE_CKPT_SHA256,
            }
            for key, value in want.items():
                if meta.get(key) != value:
                    raise RuntimeError(f"{d.name}/{name}: header {key}={meta.get(key)!r}, pinned {value!r}")
    _check_revision(d, TOKENIZER_FILE, C.EDGE_REVISION)
    return {"model_id": C.EDGE_ID, "revision": C.EDGE_REVISION, "files": files}


# --------------------------------------------------------------------------- #
# Front end (0010 decision 4; clarification 1)
# --------------------------------------------------------------------------- #
def log_mel_features(audio: np.ndarray, window: torch.Tensor, fb: torch.Tensor) -> torch.Tensor:
    """(80, n // 160 + 1) float32 log-mel features of one 16 kHz clip, on the CPU.

    Pre-emphasis, centered STFT (n_fft 512, hop 160, the given window), magnitude
    then power, the given mel filterbank `fb` [1, 80, 257], log with the guard,
    and per-feature normalization over time (unbiased std, plus EDGE_NORM_EPS).
    No dither. Follows NeMo's FilterbankFeatures for a single clip.
    """
    a = np.asarray(audio, dtype=np.float32)
    if a.ndim != 1 or a.size == 0:
        raise ValueError(f"audio must be a non-empty mono array, got shape {a.shape}")
    x = torch.from_numpy(a.copy()).unsqueeze(0)  # [1, n]
    win = window.detach().to(device="cpu", dtype=torch.float32)
    filt = fb.detach().to(device="cpu", dtype=torch.float32)
    if C.EDGE_DITHER:
        raise RuntimeError("dither is not used at inference (0010 clarification 1)")
    x = torch.cat((x[:, :1], x[:, 1:] - C.EDGE_PREEMPH * x[:, :-1]), dim=1)
    spec = torch.stft(
        x,
        n_fft=C.EDGE_N_FFT,
        hop_length=C.EDGE_HOP_LENGTH,
        win_length=C.EDGE_WIN_LENGTH,
        center=C.EDGE_STFT_CENTER,
        window=win,
        return_complex=True,
        pad_mode=C.EDGE_STFT_PAD_MODE,
    )
    spec = torch.view_as_real(spec)
    mag = torch.sqrt(spec.pow(2).sum(-1))
    if C.EDGE_MAG_POWER != 1.0:
        mag = mag.pow(C.EDGE_MAG_POWER)
    mel = torch.matmul(filt, mag)  # [1, 80, L]
    mel = torch.log(mel + C.EDGE_LOG_GUARD)
    n_t = mel.shape[-1]
    mean = mel.sum(dim=2) / n_t
    if n_t > 1:
        std = torch.sqrt(((mel - mean.unsqueeze(2)) ** 2).sum(dim=2) / (n_t - 1.0))
    else:
        std = torch.zeros_like(mean)
    std = std + C.EDGE_NORM_EPS
    out = (mel - mean.unsqueeze(2)) / std.unsqueeze(2)
    return out[0].contiguous()


class _Featurizer(nn.Module):
    """Holds the stored `window` [400] and `fb` [1, 80, 257] (names as in the checkpoint)."""

    def __init__(self, n_mels: int, n_fft: int, win_length: int) -> None:
        super().__init__()
        self.register_buffer("window", torch.zeros(win_length))
        self.register_buffer("fb", torch.zeros(1, n_mels, n_fft // 2 + 1))


class _Preprocessor(nn.Module):
    def __init__(self, n_mels: int, n_fft: int, win_length: int) -> None:
        super().__init__()
        self.featurizer = _Featurizer(n_mels, n_fft, win_length)


# --------------------------------------------------------------------------- #
# FastConformer encoder
# --------------------------------------------------------------------------- #
class _Subsampling(nn.Module):
    """`dw_striding`: a 3x3 stride-2 conv, then (depthwise 3x3 stride 2 + pointwise 1x1) twice, ReLU after each."""

    def __init__(self, feat_in: int, d_model: int, channels: int, factor: int) -> None:
        super().__init__()
        n = int(round(math.log2(factor)))
        if 2**n != factor or n < 1:
            raise RuntimeError(f"subsampling factor {factor} is not a power of 2")
        layers: list[nn.Module] = [nn.Conv2d(1, channels, kernel_size=3, stride=2, padding=1), nn.ReLU()]
        for _ in range(n - 1):
            layers += [
                nn.Conv2d(channels, channels, kernel_size=3, stride=2, padding=1, groups=channels),
                nn.Conv2d(channels, channels, kernel_size=1, stride=1, padding=0),
                nn.ReLU(),
            ]
        self.conv = nn.Sequential(*layers)
        freq = feat_in
        for _ in range(n):
            freq = (freq - 1) // 2 + 1
        self.out = nn.Linear(channels * freq, d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # [B, T, F] -> [B, T', d_model]
        x = self.conv(x.unsqueeze(1))
        b, c, t, f = x.size()
        return self.out(x.transpose(1, 2).reshape(b, t, c * f))


class _FeedForward(nn.Module):
    def __init__(self, d_model: int, d_ff: int) -> None:
        super().__init__()
        self.linear1 = nn.Linear(d_model, d_ff)
        self.linear2 = nn.Linear(d_ff, d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.linear2(F.silu(self.linear1(x)))


class _ConvModule(nn.Module):
    def __init__(self, d_model: int, kernel_size: int) -> None:
        super().__init__()
        if kernel_size % 2 != 1:
            raise RuntimeError(f"conv_kernel_size {kernel_size} must be odd")
        self.pointwise_conv1 = nn.Conv1d(d_model, 2 * d_model, kernel_size=1)
        self.depthwise_conv = nn.Conv1d(
            d_model, d_model, kernel_size=kernel_size, padding=(kernel_size - 1) // 2, groups=d_model
        )
        self.batch_norm = nn.BatchNorm1d(d_model)
        self.pointwise_conv2 = nn.Conv1d(d_model, d_model, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # [B, T, D]
        x = x.transpose(1, 2)
        x = F.glu(self.pointwise_conv1(x), dim=1)
        x = F.silu(self.batch_norm(self.depthwise_conv(x)))
        return self.pointwise_conv2(x).transpose(1, 2)


class _RelPosAttention(nn.Module):
    """Relative-position multi-head attention with untied biases (Transformer-XL, as in NeMo)."""

    def __init__(self, d_model: int, n_heads: int) -> None:
        super().__init__()
        if d_model % n_heads:
            raise RuntimeError(f"d_model {d_model} is not divisible by n_heads {n_heads}")
        self.h, self.d_k = n_heads, d_model // n_heads
        self.linear_q = nn.Linear(d_model, d_model)
        self.linear_k = nn.Linear(d_model, d_model)
        self.linear_v = nn.Linear(d_model, d_model)
        self.linear_out = nn.Linear(d_model, d_model)
        self.linear_pos = nn.Linear(d_model, d_model, bias=False)
        self.pos_bias_u = nn.Parameter(torch.zeros(n_heads, self.d_k))
        self.pos_bias_v = nn.Parameter(torch.zeros(n_heads, self.d_k))

    @staticmethod
    def _rel_shift(x: torch.Tensor) -> torch.Tensor:
        b, h, qlen, pos_len = x.size()
        x = F.pad(x, pad=(1, 0))
        x = x.view(b, h, -1, qlen)
        return x[:, :, 1:].view(b, h, qlen, pos_len)

    def forward(self, x: torch.Tensor, pos_emb: torch.Tensor) -> torch.Tensor:  # x [B, T, D], pos_emb [1, 2T-1, D]
        b, t, _ = x.shape
        q = self.linear_q(x).view(b, t, self.h, self.d_k)
        k = self.linear_k(x).view(b, t, self.h, self.d_k).transpose(1, 2)
        v = self.linear_v(x).view(b, t, self.h, self.d_k).transpose(1, 2)
        p = self.linear_pos(pos_emb).view(pos_emb.size(0), -1, self.h, self.d_k).transpose(1, 2)
        q_u = (q + self.pos_bias_u).transpose(1, 2)
        q_v = (q + self.pos_bias_v).transpose(1, 2)
        matrix_ac = torch.matmul(q_u, k.transpose(-2, -1))
        matrix_bd = self._rel_shift(torch.matmul(q_v, p.transpose(-2, -1)))[:, :, :, : matrix_ac.size(-1)]
        scores = (matrix_ac + matrix_bd) / math.sqrt(self.d_k)
        attn = torch.softmax(scores, dim=-1)
        out = torch.matmul(attn, v).transpose(1, 2).reshape(b, t, self.h * self.d_k)
        return self.linear_out(out)


class _ConformerLayer(nn.Module):
    def __init__(self, d_model: int, d_ff: int, n_heads: int, kernel_size: int) -> None:
        super().__init__()
        self.norm_feed_forward1 = nn.LayerNorm(d_model)
        self.feed_forward1 = _FeedForward(d_model, d_ff)
        self.norm_self_att = nn.LayerNorm(d_model)
        self.self_attn = _RelPosAttention(d_model, n_heads)
        self.norm_conv = nn.LayerNorm(d_model)
        self.conv = _ConvModule(d_model, kernel_size)
        self.norm_feed_forward2 = nn.LayerNorm(d_model)
        self.feed_forward2 = _FeedForward(d_model, d_ff)
        self.norm_out = nn.LayerNorm(d_model)

    def forward(self, x: torch.Tensor, pos_emb: torch.Tensor) -> torch.Tensor:
        residual = x + 0.5 * self.feed_forward1(self.norm_feed_forward1(x))
        residual = residual + self.self_attn(self.norm_self_att(residual), pos_emb)
        residual = residual + self.conv(self.norm_conv(residual))
        residual = residual + 0.5 * self.feed_forward2(self.norm_feed_forward2(residual))
        return self.norm_out(residual)


def rel_pos_embedding(n: int, d_model: int) -> torch.Tensor:
    """[1, 2n-1, d_model] sinusoidal embeddings of the relative positions n-1 ... -(n-1) (fp32)."""
    positions = torch.arange(n - 1, -n, -1, dtype=torch.float32).unsqueeze(1)
    div_term = torch.exp(torch.arange(0, d_model, 2, dtype=torch.float32) * -(math.log(10000.0) / d_model))
    pe = torch.zeros(positions.size(0), d_model)
    pe[:, 0::2] = torch.sin(positions * div_term)
    pe[:, 1::2] = torch.cos(positions * div_term)
    return pe.unsqueeze(0)


class _Encoder(nn.Module):
    def __init__(self, cfg: dict) -> None:
        super().__init__()
        d_model = int(cfg["d_model"])
        self.d_model = d_model
        self.xscale = math.sqrt(d_model) if cfg.get("xscaling", True) else None
        self.pre_encode = _Subsampling(
            int(cfg["feat_in"]), d_model, int(cfg["subsampling_conv_channels"]), int(cfg["subsampling_factor"])
        )
        d_ff = d_model * int(cfg["ff_expansion_factor"])
        self.layers = nn.ModuleList(
            _ConformerLayer(d_model, d_ff, int(cfg["n_heads"]), int(cfg["conv_kernel_size"]))
            for _ in range(int(cfg["n_layers"]))
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:  # [B, F, L] -> [B, T, D]
        x = self.pre_encode(features.transpose(1, 2))
        if self.xscale is not None:
            x = x * self.xscale
        pos_emb = rel_pos_embedding(x.size(1), self.d_model).to(device=x.device, dtype=x.dtype)
        for layer in self.layers:
            x = layer(x, pos_emb)
        return x


class _CTCDecoder(nn.Module):
    def __init__(self, d_model: int, num_classes: int) -> None:
        super().__init__()
        self.decoder_layers = nn.Sequential(nn.Conv1d(d_model, num_classes, kernel_size=1, bias=True))

    def forward(self, h: torch.Tensor) -> torch.Tensor:  # [B, T, D] -> [B, T, V] log-probs
        return torch.log_softmax(self.decoder_layers(h.transpose(1, 2)).transpose(1, 2), dim=-1)


class EdgeModule(nn.Module):
    """Front-end buffers + FastConformer encoder + CTC head; key names as in the converted file."""

    def __init__(self, config: dict) -> None:
        super().__init__()
        pre, enc = config["preprocessor"], config["encoder"]
        self.preprocessor = _Preprocessor(int(pre["features"]), int(pre["n_fft"]), C.EDGE_WIN_LENGTH)
        self.encoder = _Encoder(enc)
        self.ctc_decoder = _CTCDecoder(int(enc["d_model"]), int(config["aux_ctc"]["decoder"]["num_classes"]) + 1)

    def features(self, audio: np.ndarray) -> torch.Tensor:
        """(80, L) log-mel features on the CPU, from the stored window and filterbank."""
        f = self.preprocessor.featurizer
        return log_mel_features(audio, f.window, f.fb)

    def forward(self, features: torch.Tensor) -> torch.Tensor:  # [B, 80, L] -> [B, T, 2049] log-probs
        return self.ctc_decoder(self.encoder(features))


def _check_config(config: dict) -> None:
    """The config must describe the model this loader re-implements (constants of 0010 decision 4)."""
    try:
        pre, enc = config["preprocessor"], config["encoder"]
        facts = {
            "sample_rate": (config["sample_rate"], C.EDGE_SAMPLE_RATE),
            "preprocessor.features": (pre["features"], C.EDGE_N_MELS),
            "preprocessor.n_fft": (pre["n_fft"], C.EDGE_N_FFT),
            "preprocessor.window_size": (round(pre["window_size"] * C.EDGE_SAMPLE_RATE), C.EDGE_WIN_LENGTH),
            "preprocessor.window_stride": (round(pre["window_stride"] * C.EDGE_SAMPLE_RATE), C.EDGE_HOP_LENGTH),
            "preprocessor.window": (pre.get("window"), "hann"),
            "preprocessor.normalize": (pre.get("normalize"), "per_feature"),
            "preprocessor.frame_splicing": (pre.get("frame_splicing", 1), 1),
            "preprocessor.pad_to": (pre.get("pad_to", 0), 0),
            "encoder.feat_in": (enc["feat_in"], C.EDGE_N_MELS),
            "encoder.n_layers": (enc["n_layers"], C.EDGE_N_LAYERS),
            "encoder.d_model": (enc["d_model"], C.EDGE_D_MODEL),
            "encoder.subsampling": (enc.get("subsampling"), "dw_striding"),
            "encoder.subsampling_factor": (enc["subsampling_factor"], C.EDGE_SUBSAMPLING),
            "encoder.causal_downsampling": (bool(enc.get("causal_downsampling", False)), False),
            "encoder.self_attention_model": (enc.get("self_attention_model"), "rel_pos"),
            "encoder.att_context_size": (list(enc.get("att_context_size", [-1, -1])), [-1, -1]),
            "encoder.untie_biases": (bool(enc.get("untie_biases", True)), True),
            "encoder.conv_norm_type": (enc.get("conv_norm_type", "batch_norm"), "batch_norm"),
            "encoder.reduction": (enc.get("reduction"), None),
            "encoder.feat_out": (enc.get("feat_out", -1), -1),
            "aux_ctc.decoder.num_classes + 1": (config["aux_ctc"]["decoder"]["num_classes"] + 1, C.EDGE_NUM_CLASSES),
        }
    except (KeyError, TypeError) as e:
        raise RuntimeError(f"model_config.json lacks a field the edge loader needs: {e!r}") from e
    bad = {k: v for k, (v, want) in facts.items() if v != want}
    if bad:
        raise RuntimeError(f"model_config.json describes another model than the edge loader supports: {bad}")


def build_edge(state_dict: dict, config: dict) -> nn.Module:
    """The edge module (front-end buffers, encoder, CTC head) from the converted state dict.

    Strict: every key except the unused TDT ones (`decoder.*`, `joint.*`) must be
    present and used, with its stored shape and dtype (floating tensors fp32);
    RuntimeError otherwise. Returns the module in eval mode, on the CPU.
    """
    _check_config(config)
    sd = {k: v for k, v in state_dict.items() if not k.startswith(UNUSED_PREFIXES)}
    for k, v in sd.items():
        if v.is_floating_point() and v.dtype != torch.float32:
            raise RuntimeError(f"{k} is {v.dtype}, expected float32")
    module = EdgeModule(config)
    module.load_state_dict(sd, strict=True)
    for k, v in module.state_dict().items():
        if v.dtype != sd[k].dtype:
            raise RuntimeError(f"{k}: stored {sd[k].dtype}, built {v.dtype}")
    return module.eval()


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class EdgeModel:
    module: EdgeModule
    device: str
    record: dict  # check_edge_files(): model id, revision, file sha256 values


@functools.lru_cache(maxsize=1)
def _load(root: str, dev: str) -> EdgeModel:
    from safetensors.torch import load_file

    d = Path(root)
    record = check_edge_files(d)
    config = json.loads((d / CONFIG_FILE).read_text(encoding="utf-8"))
    module = build_edge(load_file(str(d / WEIGHTS_FILE)), config)
    module.to(dev)
    return EdgeModel(module, dev, record)


def load_edge() -> EdgeModel:
    """The edge model from `edge_dir()` on `device()`, loaded once per process (about 0.13 GB, fp32).

    The device is resolved first, so an invalid or missing device stops before
    any file is read (0009 decision 2); TF32 is turned off (0009 decision 3);
    then the files are checked (`check_edge_files`) before any weight is read.
    """
    dev = device()
    configure_fp32_numerics()
    return _load(str(edge_dir()), dev)
