"""CTC emissions of the edge model (0010 decisions 4, 7).

Computed once per clip in fp32 on the model's device (CUDA, MPS or CPU; 0009)
and returned on the CPU, ready for `align.ctc.force_align`, which runs on the
CPU. Reuse the result for every candidate of the clip.
"""

from __future__ import annotations

import numpy as np
import torch

from masked_asr_alignment.align import edge as _edge
from masked_asr_alignment.align.model import SAMPLE_RATE, prepare_audio
from masked_asr_alignment.align.window import edge_n_frames
from masked_asr_alignment.constants import EDGE_NUM_CLASSES, EDGE_SAMPLE_RATE

__all__ = ["edge_log_probs"]


def _sync(dev: str) -> None:
    if dev == "mps":
        torch.mps.synchronize()
    elif dev.startswith("cuda"):
        torch.cuda.synchronize(dev)


def edge_log_probs(audio: np.ndarray, sr: int) -> torch.Tensor:
    """(T, 2049) float32 log-softmax of edge's CTC head, on the CPU (0010 decisions 4, 7).

    T = `edge_n_frames(n)` for the clip's n samples at 16 kHz (80 ms frames); the
    blank is the last class. The log-mel front end runs on the CPU, the encoder and
    the head on the model's device. Raises ValueError for audio over 30 s. Compute
    once per clip and reuse for every candidate.
    """
    a = prepare_audio(audio, sr)
    if SAMPLE_RATE != EDGE_SAMPLE_RATE:
        raise RuntimeError("prepare_audio does not return 16 kHz audio")
    n_frames = edge_n_frames(a.size)
    m = _edge.load_edge()
    feats = m.module.features(a)
    with torch.inference_mode():
        lp = m.module(feats.unsqueeze(0).to(m.device))[0]
    _sync(m.device)
    lp = lp.to(device="cpu", dtype=torch.float32).clone()
    if lp.shape != (n_frames, EDGE_NUM_CLASSES):
        raise RuntimeError(f"edge emissions have shape {tuple(lp.shape)}, expected ({n_frames}, {EDGE_NUM_CLASSES})")
    return lp
