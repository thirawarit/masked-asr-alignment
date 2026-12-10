"""0010: our own edge loader (decision 4), frames (decision 7) and the loader check
against the published greedy outputs (decision 6 (a)); clarifications 1-3.

Owner: alignment-engineer. Interface proposed by qa (docs/quality/catalog.md, "0010"):

    masked_asr_alignment.align.edge
        log_mel_features(audio: np.ndarray, window: Tensor[400], fb: Tensor[1, 80, 257]) -> Tensor[80, L]
            # fp32; L = n // 160 + 1 (centered STFT); pre-emphasis, power spectrum, mel,
            # log with the guard, per-feature normalization with std + 1e-5; no dither
        build_edge(state_dict: dict, config: dict) -> torch.nn.Module
            # preprocessor + encoder + CTC head with the converted key names; strict load
            # of every key except the TDT ones (`decoder.*`, `joint.*`), which are not used;
            # RuntimeError for any other missing or unexpected key
        load_edge() -> EdgeModel   # fields: module (that nn.Module, eval, fp32), device, record
            # device from align.model.device() (0009, decision 15), resolved first;
            # check_edge_files() next; loaded once per process
    masked_asr_alignment.align.emissions
        edge_log_probs(audio: np.ndarray, sr: int) -> Tensor[T, 2049]
            # fp32 log-softmax on the CPU, T = align.window.edge_n_frames(n_samples at 16 kHz);
            # ValueError over 30 s
    masked_asr_alignment.align.window
        edge_n_frames(n_samples: int) -> int            # ValueError for n <= 0 or over 30 s
        frames_to_seconds(window, frame_seconds=FRAME_SECONDS)   # edge passes EDGE_FRAME_SECONDS
    masked_asr_alignment.align.ctc
        TooFewFrames(ValueError)                        # force_align when T < pieces + repeats
        ctc_greedy_ids(log_probs: Tensor[T, V], blank: int) -> list[int]
    masked_asr_alignment.align.pieces
        decode(ids: Sequence[int]) -> str               # the downloaded tokenizer.model

The `model` tests read models/typhoon-asr-edge/ (MASKED_ASR_RUN_MODEL=1, decision 16).
The loader check also reads the TVSpeech clips (`data`): the clip manifest
`<data root>/interim/manifests/tvspeech.jsonl` (570 clips, audio inside the parquet,
`data.audio.load_audio`), matched by `clip_id` to `audio_id` in
`models/typhoon-asr-edge/eval/tvspeech.ctc_greedy.jsonl`.
"""

from __future__ import annotations

import json
import math
import warnings

import numpy as np
import pytest
import torch

import _edge_helpers as E
from _helpers import mod


# ---- frames (decision 7) --------------------------------------------------------------------
@pytest.mark.parametrize("n, t", [(16000, 13), (32000, 26), (16208, 13), (124432, 98), (479840, 375),
                                  (480000, 376), (160, 1), (1, 1)])
def test_edge_frame_count(n, t):
    # LOAD-E01 (decision 7: 80 ms frames; clarification 1: centered STFT; 8x dw_striding): the
    # encoder frame count of a clip of n samples, qa's derivation from NeMo's defaults
    # (ref_n_frames); LOAD-E06 checks it against the real encoder
    assert E.ref_n_frames(n) == t
    assert mod("align.window").edge_n_frames(n) == t


@pytest.mark.parametrize("n", [0, -1, 480001, 16000 * 31])
def test_edge_frame_count_refuses_empty_and_over_30_s(n):
    # LOAD-E02 (decision 7: "Clips stay <= 30 s"): no frames for an empty clip; over 30 s refused
    with pytest.raises(ValueError):
        mod("align.window").edge_n_frames(n)


def test_frames_to_seconds_at_80_ms():
    # LOAD-E03 (decision 7: "frames_to_seconds and W are recomputed"): frame t starts at
    # t * 0.08 s; model A's 20 ms stays the default for its old runs
    w = mod("align.window")
    c = mod("constants")
    assert w.frames_to_seconds((5, 11), frame_seconds=c.EDGE_FRAME_SECONDS) == (0.4, 0.88)
    assert w.frames_to_seconds((0, 376), frame_seconds=c.EDGE_FRAME_SECONDS) == (0.0, 30.08)
    assert w.frames_to_seconds((5, 11)) == (0.4, 0.88)  # edge's 80 ms frames are the default


# ---- CTC helpers -------------------------------------------------------------------------------
def test_too_few_frames_is_its_own_error():
    # LOAD-E04 (decision 7: "A candidate that cannot be aligned is skipped and logged, never
    # forced"): force_align raises TooFewFrames, a ValueError, when T < pieces + repeats
    ctc = mod("align.ctc")
    assert issubclass(ctc.TooFewFrames, ValueError)
    lp = E.uniform_log_probs(3)
    with pytest.raises(ctc.TooFewFrames):
        ctc.force_align(lp, [5, 6, 7, 8], blank=E.BLANK)
    with pytest.raises(ctc.TooFewFrames):
        ctc.force_align(E.uniform_log_probs(2), [5, 5], blank=E.BLANK)  # a repeat needs a blank between
    path = ctc.force_align(E.uniform_log_probs(3), [5, 5], blank=E.BLANK)
    assert len(path) == 3 and E.BLANK in path
    assert ctc.char_frame_ranges(path, 2, blank=E.BLANK) == [(0, 1), (2, 3)]


def test_ctc_greedy_ids_collapses_repeats_and_drops_the_blank():
    # LOAD-E05 (decision 6: "our loader's greedy CTC decode"): argmax per frame, repeats
    # collapsed, blank (last class) dropped; a blank separates two equal pieces
    frames = [5, 5, E.BLANK, 5, 7, 7, E.BLANK, E.BLANK, 9]
    lp = torch.full((len(frames), E.V), -20.0)
    for t, i in enumerate(frames):
        lp[t, i] = 0.0
    assert mod("align.ctc").ctc_greedy_ids(lp, blank=E.BLANK) == [5, 5, 7, 9]
    assert mod("align.ctc").ctc_greedy_ids(lp[2:3], blank=E.BLANK) == []


# ---- front end (decision 4; clarification 1) -----------------------------------------------------
def _fb(seed: int = 0, zero_row: int | None = None) -> torch.Tensor:
    g = torch.Generator().manual_seed(seed)
    fb = torch.rand(1, 80, 257, generator=g, dtype=torch.float32)
    if zero_row is not None:
        fb[0, zero_row] = 0.0
    return fb


def _audio(n: int, seed: int = 1) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32) * 0.1


@pytest.mark.parametrize("n, frames", [(16000, 101), (16159, 101), (15999, 100), (48000, 301)])
def test_log_mel_shape_and_dtype(n, frames):
    # LOAD-E06a (decision 4: 80 mel, 10 ms hop; clarification 1: centered STFT): (80, n // 160 + 1), fp32
    x = mod("align.edge").log_mel_features(_audio(n), torch.hann_window(400, periodic=False), _fb())
    assert tuple(x.shape) == (80, frames)
    assert x.dtype == torch.float32
    assert torch.isfinite(x).all()


def test_log_mel_is_deterministic():
    # LOAD-E06b (clarification 1: "no dither at inference"): the same audio gives the same features
    f = mod("align.edge").log_mel_features
    a = _audio(16000)
    win = torch.hann_window(400, periodic=False)
    assert torch.equal(f(a, win, _fb()), f(a.copy(), win, _fb()))


def test_log_mel_is_normalized_per_feature():
    # LOAD-E06c (clarification 1: per-feature normalization with std + 1e-5): every mel row has
    # mean ~0 and std ~1 over time; a mel filter of zeros gives a finite, constant, near-zero row
    # (the log guard keeps log(0) finite, the + 1e-5 keeps the division finite)
    x = mod("align.edge").log_mel_features(_audio(32000), torch.hann_window(400, periodic=False), _fb(zero_row=7))
    rows = [i for i in range(80) if i != 7]
    assert x[rows].mean(dim=1).abs().max().item() < 1e-4
    std = x[rows].double().std(dim=1)
    assert (std - 1.0).abs().max().item() < 1e-2
    assert torch.isfinite(x[7]).all()
    assert (x[7].max() - x[7].min()).item() < 1e-6
    assert x[7].abs().max().item() <= 1.0


def test_log_mel_uses_the_given_window_and_filterbank():
    # LOAD-E06d (clarification 1: "the stored window and fb tensors"): the output depends on
    # the window and fb passed in, not on a recomputed copy
    f = mod("align.edge").log_mel_features
    a = _audio(16000)
    win = torch.hann_window(400, periodic=False)
    base = f(a, win, _fb(0))
    assert not torch.equal(base, f(a, win, _fb(3)))
    assert not torch.equal(base, f(a, torch.ones(400), _fb(0)))


# ---- the real model (model) -------------------------------------------------------------------
def _real_state_dict(edge_path):
    from safetensors.torch import load_file

    return load_file(str(edge_path / "model.safetensors"))


def _config(edge_path) -> dict:
    return json.loads((edge_path / "model_config.json").read_text(encoding="utf-8"))


TDT = ("decoder.", "joint.")


@pytest.mark.model
def test_load_edge_strict_names_fp32_device_and_no_tdt(edge_path):
    # LOAD-E07 (decision 4; clarification 2): load_edge() is cached, on device(); its module's
    # state dict is exactly the file's keys minus the TDT ones (decoder.*, joint.*), every
    # tensor equal to the stored one (so the stored window and fb are used); floating
    # tensors fp32, the 16 num_batches_tracked counters int64; 16 encoder layers of width 256
    edge = mod("align.edge")
    m = edge.load_edge()
    assert edge.load_edge() is m
    assert m.device == mod("align.model").device()
    sd = _real_state_dict(edge_path)
    want = {k for k in sd if not k.startswith(TDT)}
    got = m.module.state_dict()
    assert set(got) == want
    for key in want:
        assert torch.equal(got[key].detach().cpu(), sd[key]), key
        if got[key].is_floating_point():
            assert got[key].dtype == torch.float32, key
    counters = [k for k in got if k.endswith("num_batches_tracked")]
    assert len(counters) == 16 and all(got[k].dtype == torch.int64 for k in counters)
    layers = {k.split(".")[2] for k in got if k.startswith("encoder.layers.")}
    assert len(layers) == 16
    assert got["ctc_decoder.decoder_layers.0.weight"].shape == (2049, 256, 1)


@pytest.mark.model
def test_build_edge_is_strict(edge_path):
    # LOAD-E08 (decision 4: strict state-dict load; the TDT tensors are not used): dropping a
    # non-TDT key or adding an unknown one raises; dropping every TDT key changes nothing
    build = mod("align.edge").build_edge
    sd, cfg = _real_state_dict(edge_path), _config(edge_path)
    no_tdt = {k: v for k, v in sd.items() if not k.startswith(TDT)}
    assert set(build(no_tdt, cfg).state_dict()) == set(no_tdt)
    missing = dict(no_tdt)
    missing.pop("encoder.layers.3.self_attn.linear_q.weight")
    with pytest.raises(RuntimeError):
        build(missing, cfg)
    extra = dict(no_tdt)
    extra["encoder.layers.3.surprise"] = torch.zeros(1)
    with pytest.raises(RuntimeError):
        build(extra, cfg)


@pytest.mark.model
@pytest.mark.parametrize("seconds", [1.0, 1.013, 7.777, 29.99, 30.0])
def test_edge_log_probs_shape_and_values(edge_path, seconds):
    # LOAD-E09 (decisions 4, 7): (edge_n_frames(n), 2049), fp32 on the CPU, finite, each frame a
    # log-softmax; the real encoder's frame count equals qa's derivation; deterministic
    n = int(round(seconds * 16000))
    a = _audio(n, seed=int(seconds * 1000))
    lp = mod("align.emissions").edge_log_probs(a, 16000)
    assert tuple(lp.shape) == (E.ref_n_frames(n), 2049)
    assert lp.dtype == torch.float32 and lp.device.type == "cpu"
    assert torch.isfinite(lp).all()
    assert torch.allclose(torch.logsumexp(lp.double(), dim=-1), torch.zeros(lp.shape[0], dtype=torch.float64),
                          atol=1e-4)
    assert torch.equal(lp, mod("align.emissions").edge_log_probs(a.copy(), 16000))


@pytest.mark.model
def test_edge_log_probs_refuse_over_30_s(edge_path):
    # LOAD-E10 (decision 7: clips stay <= 30 s)
    with pytest.raises(ValueError):
        mod("align.emissions").edge_log_probs(np.zeros(480001, dtype=np.float32), 16000)


# ---- the loader check (decision 6 (a); clarification 3) -----------------------------------------
PASS_SHARE = 0.99  # decision 6 (a): "identical text on >= 99 % of the 570 clips"


@pytest.mark.model
@pytest.mark.data
def test_greedy_decode_reproduces_the_published_tvspeech_outputs(edge_path, data_path):
    # LOAD-E11 (decision 6 (a); clarifications 1 and 3): our greedy CTC decode (blank =
    # EDGE_BLANK_ID) of every TVSpeech clip equals `hyp` in eval/tvspeech.ctc_greedy.jsonl on
    # >= 99 % of the 570 clips (>= 565). Every mismatch is listed in a warning, pass or fail.
    published = {}
    with open(edge_path / "eval" / "tvspeech.ctc_greedy.jsonl", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            published[row["audio_id"]] = row["hyp"]
    manifest = data_path / "interim" / "manifests" / "tvspeech.jsonl"
    if not manifest.is_file():
        pytest.skip(f"{manifest} not built")
    clips = mod("data.manifest").read_manifest(manifest)
    assert len(clips) == len(published) == 570
    assert {c.clip_id for c in clips} == set(published)
    blank = mod("constants").EDGE_BLANK_ID
    load_audio = mod("data.audio").load_audio
    lp_of = mod("align.emissions").edge_log_probs
    greedy, decode = mod("align.ctc").ctc_greedy_ids, mod("align.pieces").decode
    mismatches = []
    for c in clips:
        ours = decode(greedy(lp_of(load_audio(c, data_path), 16000), blank=blank))
        if ours != published[c.clip_id]:
            mismatches.append((c.clip_id, published[c.clip_id], ours))
    listing = "\n".join(f"{cid}\n  published: {pub!r}\n  ours:      {got!r}" for cid, pub, got in mismatches)
    if mismatches:
        warnings.warn(f"loader check: {len(mismatches)} of 570 clips differ\n{listing}", stacklevel=1)
    need = math.ceil(PASS_SHARE * len(clips))
    assert len(clips) - len(mismatches) >= need, f"{len(mismatches)} mismatches (at most {len(clips) - need}):\n{listing}"
