"""0009 decision 9: the `model` tests run on the device MASKED_ASR_DEVICE selects (all `model`).

On the server (0009 Clarification 10):
`MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen --project cuda pytest -m model -rs`.
On the Mac they run on MPS (or whatever MASKED_ASR_DEVICE names). When the
requested device is not available, conftest.py skips every `model` test with a
reason naming MASKED_ASR_DEVICE (SELF-05, SELF-06), instead of failing or
falling back.

SMK-01  the loaded model is on the selected device, every tensor included.
SMK-02  after the load: TF32 off, matmul precision "highest", every float tensor fp32.
SMK-03  the run manifest of a real run records the device provenance (decision 5).
"""

from __future__ import annotations

import json
import os

import pytest
import torch

from _helpers import mod
from test_eval_run_model import _tts_run

pytestmark = pytest.mark.model


@pytest.fixture
def loaded(models_path, monkeypatch):
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    return mod("align.model").load_model_a()


def _tensors(m):
    for module in (m.whisper, m.head):
        yield from module.named_parameters(remove_duplicate=False)
        yield from module.named_buffers()


def test_smk01_model_is_on_the_selected_device(loaded):
    # SMK-01 (dec. 2, 9): device() decides, MASKED_ASR_DEVICE first; every parameter and buffer is there
    amodel = mod("align.model")
    want = os.environ.get("MASKED_ASR_DEVICE") or amodel.device()
    assert loaded.device == want == amodel.device()
    target = torch.device(want)
    wrong = [(n, str(t.device)) for n, t in _tensors(loaded)
             if t.device.type != target.type or (target.index is not None and t.device.index != target.index)]
    assert not wrong, wrong[:5]


def test_smk02_fp32_and_tf32_off_after_the_load(loaded):
    # SMK-02 (dec. 3; 0000 dec. 1): the loader turned TF32 off; nothing was cast to a reduced precision
    assert torch.backends.cuda.matmul.allow_tf32 is False
    assert torch.backends.cudnn.allow_tf32 is False
    assert torch.get_float32_matmul_precision() == "highest"
    bad = [(n, t.dtype) for n, t in _tensors(loaded) if t.is_floating_point() and t.dtype != torch.float32]
    assert not bad, bad[:5]


@pytest.mark.synthetic
def test_smk03_real_run_manifest_records_the_device_provenance(tmp_path_factory, data_path, models_path,
                                                                monkeypatch):
    # SMK-03 (dec. 5; dec. 9 step 3): the TTS fixture run (shared with E2E-01/02) records device, the
    # torch and CUDA versions, the GPU name exactly when the run used CUDA, and TF32 off
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    _, _, out, _, _ = _tts_run(tmp_path_factory, data_path)
    m = json.loads(out.files["manifest"].read_text(encoding="utf-8"))
    dev = mod("align.model").load_model_a().device
    assert m["device"] == dev
    assert m["torch_version"] == torch.__version__
    assert m["cuda_version"] == torch.version.cuda
    if dev.startswith("cuda"):
        assert m["gpu_name"] == torch.cuda.get_device_name(torch.device(dev))
    else:
        assert m["gpu_name"] is None
    assert m["tf32"] == {"cuda_matmul": False, "cudnn": False}
