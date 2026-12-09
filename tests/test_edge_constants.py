"""0010: the edge constants (decisions 3, 4, 7, 10, 11; clarifications 1-3).

Owner: alignment-engineer. Interface proposed by qa (docs/quality/catalog.md, "0010"):

    masked_asr_alignment.constants
        EDGE_ID = "typhoon-ai/typhoon-asr-edge"
        EDGE_REVISION = "da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8"
        EDGE_NEMO_SHA256, EDGE_CKPT_SHA256          # provenance of the one-time conversion
        EDGE_SAFETENSORS_SHA256, EDGE_CONFIG_SHA256  # the only weights/config the project loads
        EDGE_TOKENIZER_SHA256                        # tokenizer/tokenizer.model
        # front end (clarification 1: NeMo defaults, [ASSUMPTION], pinned as constants, not as truth)
        EDGE_SAMPLE_RATE = 16000, EDGE_N_MELS = 80, EDGE_WIN_LENGTH = 400, EDGE_HOP_LENGTH = 160,
        EDGE_N_FFT = 512, EDGE_PREEMPH = 0.97, EDGE_LOG_GUARD = 2**-24, EDGE_MAG_POWER = 2.0,
        EDGE_NORM_EPS = 1e-5, EDGE_DITHER = 0.0, EDGE_STFT_CENTER = True
        # encoder and CTC head (decision 4)
        EDGE_N_LAYERS = 16, EDGE_D_MODEL = 256, EDGE_SUBSAMPLING = 8
        EDGE_FRAME_SECONDS = 0.08, EDGE_FRAMES_PER_SECOND = 12.5     # decision 7
        EDGE_NUM_CLASSES = 2049, EDGE_BLANK_ID = 2048 (provisional, clarification 3), EDGE_UNK_ID = 0
        EDGE_DIGIT_PIECE_IDS = (2033, ..., 2042)                     # decision 10
        # decision 11: None until fixed on TTS + TVSpeech, then floats that never change
        EDGE_EPS, EDGE_LEAK_THRESHOLD

Model A's constants (CON-01 ... 10) are unchanged.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

import _edge_helpers as E
from _helpers import mod


def k():
    return mod("constants")


def test_edge_pinned_repo_and_revision():
    # CONE-01 (decision 2; models-downloaded.md §1)
    c = k()
    assert c.EDGE_ID == E.EDGE_ID
    assert c.EDGE_REVISION == E.EDGE_REVISION


def test_edge_file_hashes():
    # CONE-02 (decision 3: "Record the sha256 of the .nemo, of the inner checkpoint and of the
    # output .safetensors"; clarification 5: tokenizer.model 583a8eff…f1f9)
    c = k()
    assert c.EDGE_NEMO_SHA256 == E.EDGE_NEMO_SHA256
    assert c.EDGE_CKPT_SHA256 == E.EDGE_CKPT_SHA256
    assert c.EDGE_SAFETENSORS_SHA256 == E.EDGE_SAFETENSORS_SHA256
    assert c.EDGE_CONFIG_SHA256 == E.EDGE_CONFIG_SHA256
    assert c.EDGE_TOKENIZER_SHA256 == E.EDGE_TOKENIZER_SHA256


def test_edge_front_end_constants():
    # CONE-03 (decision 4; clarification 1: NeMo defaults as named constants; the decision 6
    # check validates them, so this pins the names and values, not their truth)
    c = k()
    assert c.EDGE_SAMPLE_RATE == 16000
    assert c.EDGE_N_MELS == 80
    assert c.EDGE_WIN_LENGTH == 400  # 25 ms
    assert c.EDGE_HOP_LENGTH == 160  # 10 ms
    assert c.EDGE_N_FFT == 512
    assert c.EDGE_PREEMPH == pytest.approx(0.97)
    assert c.EDGE_LOG_GUARD == 2.0 ** -24
    assert c.EDGE_MAG_POWER == pytest.approx(2.0)
    assert c.EDGE_NORM_EPS == pytest.approx(1e-5)
    assert c.EDGE_DITHER == 0.0  # no dither at inference
    assert c.EDGE_STFT_CENTER is True


def test_edge_encoder_and_frame_rate():
    # CONE-04 (decision 4: 16 layers, d_model 256, 8x subsampling; decision 7: 80 ms, 12.5 fps)
    c = k()
    assert (c.EDGE_N_LAYERS, c.EDGE_D_MODEL, c.EDGE_SUBSAMPLING) == (16, 256, 8)
    assert c.EDGE_FRAME_SECONDS == pytest.approx(0.08)
    assert c.EDGE_FRAMES_PER_SECOND == pytest.approx(12.5)
    assert c.EDGE_HOP_LENGTH * c.EDGE_SUBSAMPLING / c.EDGE_SAMPLE_RATE == pytest.approx(c.EDGE_FRAME_SECONDS)
    assert c.EDGE_FRAME_SECONDS * c.EDGE_FRAMES_PER_SECOND == pytest.approx(1.0)


def test_edge_ctc_head_and_provisional_blank():
    # CONE-05 (decision 4: 2,049 classes; clarification 3: blank 2048 is a named, provisional
    # constant, confirmed by the decision 6 check, LOAD-E09)
    c = k()
    assert c.EDGE_NUM_CLASSES == 2049
    assert c.EDGE_BLANK_ID == 2048 == c.EDGE_NUM_CLASSES - 1
    assert c.EDGE_UNK_ID == 0


def test_edge_digit_piece_ids():
    # CONE-06 (decision 10: the detector uses the Arabic-digit pieces, ids 2033-2042)
    assert tuple(k().EDGE_DIGIT_PIECE_IDS) == E.DIGIT_IDS


def test_edge_thresholds_are_unset_or_positive_floats():
    # CONE-07 (decision 11): EDGE_EPS (nats per frame at 80 ms) and EDGE_LEAK_THRESHOLD exist;
    # None until fixed on TTS + TVSpeech, then positive floats. The fixed values are PLAN-E01.
    c = k()
    for name in ("EDGE_EPS", "EDGE_LEAK_THRESHOLD"):
        assert hasattr(c, name), name
        v = getattr(c, name)
        assert v is None or (isinstance(v, float) and v > 0.0), (name, v)
    if c.EDGE_LEAK_THRESHOLD is not None:
        assert c.EDGE_LEAK_THRESHOLD < 1.0


RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
DECISION_0010 = Path(__file__).resolve().parents[1] / "docs" / "decisions" / "0010-model-typhoon-asr-edge.md"


def test_the_approved_tvspeech_run_is_a_named_constant():
    # CONE-11 (clarification 6: an edge FLEURS run needs "the run id the user approved, as
    # recorded in the decision log"): EDGE_TVSPEECH_APPROVED_RUN_ID exists; None until the
    # user approves, then a plain run folder name (no path separator)
    c = k()
    assert hasattr(c, "EDGE_TVSPEECH_APPROVED_RUN_ID")
    v = c.EDGE_TVSPEECH_APPROVED_RUN_ID
    assert v is None or (isinstance(v, str) and RUN_ID.fullmatch(v)), v


def test_the_approved_tvspeech_run_is_in_the_decision_log():
    # CONE-12 (clarification 6): once set, the id appears in 0010's decision log, where the lead
    # records the user's approval; while None there is nothing to check
    v = getattr(k(), "EDGE_TVSPEECH_APPROVED_RUN_ID", None)
    if v is None:
        return
    assert DECISION_0010.is_file(), DECISION_0010
    assert v in DECISION_0010.read_text(encoding="utf-8"), f"{v} is not recorded in {DECISION_0010.name}"


def test_the_30_second_limit_stays():
    # CONE-08 (decision 7: "Clips stay <= 30 s")
    assert k().MAX_CLIP_SECONDS == pytest.approx(30.0)


# ---- the constants against the real files (model) -------------------------------------------
def _sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


@pytest.mark.model
def test_edge_hashes_match_the_files(edge_path):
    # CONE-09 (decision 3; models-downloaded.md §2): the converted files and the tokenizer
    # have the pinned sha256 (recomputed here; the .nemo is not read)
    c = k()
    assert _sha(edge_path / "model.safetensors") == c.EDGE_SAFETENSORS_SHA256
    assert _sha(edge_path / "model_config.json") == c.EDGE_CONFIG_SHA256
    assert _sha(edge_path / "tokenizer" / "tokenizer.model") == c.EDGE_TOKENIZER_SHA256


@pytest.mark.model
def test_edge_config_agrees_with_the_constants(edge_path):
    # CONE-10 (decision 4; models-downloaded.md "Config facts"): model_config.json, read as
    # plain JSON, agrees with every constant it states
    c = k()
    cfg = json.loads((edge_path / "model_config.json").read_text(encoding="utf-8"))
    pre, enc = cfg["preprocessor"], cfg["encoder"]
    assert cfg["sample_rate"] == c.EDGE_SAMPLE_RATE
    assert pre["features"] == c.EDGE_N_MELS
    assert round(pre["window_size"] * c.EDGE_SAMPLE_RATE) == c.EDGE_WIN_LENGTH
    assert round(pre["window_stride"] * c.EDGE_SAMPLE_RATE) == c.EDGE_HOP_LENGTH
    assert pre["n_fft"] == c.EDGE_N_FFT
    assert pre["normalize"] == "per_feature"
    assert (enc["n_layers"], enc["d_model"], enc["subsampling_factor"], enc["feat_in"]) == (
        c.EDGE_N_LAYERS, c.EDGE_D_MODEL, c.EDGE_SUBSAMPLING, c.EDGE_N_MELS)
    assert cfg["aux_ctc"]["decoder"]["num_classes"] + 1 == c.EDGE_NUM_CLASSES
    labels = cfg["labels"]
    assert len(labels) == c.EDGE_BLANK_ID == 2048
    assert labels[c.EDGE_UNK_ID] == "<unk>"
    assert [labels[i] for i in c.EDGE_DIGIT_PIECE_IDS] == list("0123456789")
    others = [i for i, p in enumerate(labels) if i not in c.EDGE_DIGIT_PIECE_IDS and any(ch.isdigit() and ch.isascii() for ch in p)]
    assert not others, f"other pieces hold an Arabic digit: {others[:5]}"
