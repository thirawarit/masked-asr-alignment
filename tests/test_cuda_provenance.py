"""0009 decision 5: device provenance in run_manifest.json (owner: alignment-engineer).

No GPU is needed: the CUDA build and the GPU are faked (`torch.version.cuda`,
`torch.cuda.is_available`, `torch.cuda.device_count`, `torch.cuda.current_device`,
`torch.cuda.get_device_name`), and the run uses the fake model of
`tests/_edge_helpers.py` (EdgeFake).

Proposed interface (qa, Phase A of 0009):
    masked_asr_alignment.align.model.torch_provenance(dev: str) -> dict
        exactly these keys, JSON-ready:
        - "torch_version": torch.__version__ (str)
        - "cuda_version":  torch.version.cuda, the CUDA version torch was built
                           with (str), or None for a CPU or MPS build
        - "gpu_name":      torch.cuda.get_device_name(<index of dev>) when `dev`
                           is "cuda" (the current device) or "cuda:N"; None for
                           "mps" and "cpu", even on a CUDA build
        - "tf32":          {"cuda_matmul": torch.backends.cuda.matmul.allow_tf32,
                            "cudnn": torch.backends.cudnn.allow_tf32} (bools),
                           read when called
    eval.run.run_dataset writes these four keys into run_manifest.json beside
        "device" and "dtype" (unchanged), with `dev` = the loaded model's device,
        read after the model is loaded.

PROV-01 … PROV-06.
"""

from __future__ import annotations

import json

import pytest
import torch

from _helpers import mod
from _edge_helpers import EdgeFake
from test_edge_run import FLEURS

KEYS = {"torch_version", "cuda_version", "gpu_name", "tf32"}
GPUS = {0: "NVIDIA H100 80GB HBM3", 1: "NVIDIA H100 PCIe"}


def _index(d) -> int:
    if d is None:
        return 0
    if isinstance(d, int):
        return d
    d = torch.device(d) if isinstance(d, str) else d
    return 0 if d.index is None else d.index


@pytest.fixture
def fake_cuda_build(monkeypatch):
    """A CUDA 12.8 build with two GPUs; returns the list of get_device_name calls."""
    calls: list = []
    monkeypatch.setattr(torch.version, "cuda", "12.8")
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 2)
    monkeypatch.setattr(torch.cuda, "current_device", lambda: 0)

    def name(d=None):
        calls.append(d)
        return GPUS[_index(d)]

    monkeypatch.setattr(torch.cuda, "get_device_name", name)
    return calls


@pytest.fixture
def tf32_mixed():
    """matmul off, cuDNN on (legacy API), restored afterwards: a state the record must show as it is."""
    b = torch.backends
    saved = (b.cuda.matmul.allow_tf32, b.cudnn.allow_tf32)
    b.cuda.matmul.allow_tf32 = False
    b.cudnn.allow_tf32 = True
    yield {"cuda_matmul": False, "cudnn": True}
    b.cuda.matmul.allow_tf32, b.cudnn.allow_tf32 = saved


def _flags() -> dict:
    return {"cuda_matmul": torch.backends.cuda.matmul.allow_tf32, "cudnn": torch.backends.cudnn.allow_tf32}


# ---- the helper ----------------------------------------------------------------------------
def test_prov01_keys_and_values_on_this_machine():
    # PROV-01 (dec. 5): exactly the four keys; the torch version; on this build's CUDA version
    # (None on the Mac and the CPU image) and no GPU name for a CPU run
    p = mod("align.model").torch_provenance("cpu")
    assert set(p) == KEYS
    assert p["torch_version"] == torch.__version__
    assert p["cuda_version"] == torch.version.cuda
    assert p["gpu_name"] is None
    assert p["tf32"] == _flags()


@pytest.mark.parametrize(("dev", "name"), [("cuda", GPUS[0]), ("cuda:0", GPUS[0]), ("cuda:1", GPUS[1])])
def test_prov02_cuda_run_records_cuda_version_and_the_gpu_used(fake_cuda_build, dev, name):
    # PROV-02 (dec. 5): the CUDA version and the name of the GPU the run used ("cuda" = current device)
    p = mod("align.model").torch_provenance(dev)
    assert p["cuda_version"] == "12.8"
    assert p["gpu_name"] == name
    assert fake_cuda_build, "the GPU name must come from torch.cuda.get_device_name"


@pytest.mark.parametrize("dev", ["cpu", "mps"])
def test_prov03_non_cuda_run_on_a_cuda_build_has_no_gpu_name(fake_cuda_build, dev):
    # PROV-03 (dec. 5): the build's CUDA version is recorded; the GPU name only when the run used CUDA
    p = mod("align.model").torch_provenance(dev)
    assert p["cuda_version"] == "12.8"
    assert p["gpu_name"] is None


def test_prov04_tf32_is_read_when_called_and_json_ready(tf32_mixed):
    # PROV-04 (dec. 5, "the TF32 setting"): the flags as they are, as plain bools; the dict is JSON-ready
    p = mod("align.model").torch_provenance("cpu")
    assert p["tf32"] == tf32_mixed
    assert all(type(v) is bool for v in p["tf32"].values())
    assert json.loads(json.dumps(p)) == p


# ---- the run manifest ----------------------------------------------------------------------
class _DevFake(EdgeFake):
    """The fake edge model, on a chosen device."""

    dev = "cpu"

    def load_edge(self):
        m = super().load_edge()
        m.device = self.dev
        return m


def _run_manifest(tmp_path, monkeypatch, dev: str) -> dict:
    _DevFake.dev = dev
    fake = _DevFake(tmp_path, monkeypatch)
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS)
    out = fake.run(man, "out")
    return json.loads(out.files["manifest"].read_text(encoding="utf-8"))


@pytest.mark.parametrize(("dev", "name"), [("cuda", GPUS[0]), ("cuda:1", GPUS[1])])
def test_prov05_run_manifest_records_the_cuda_provenance(tmp_path, monkeypatch, fake_cuda_build, dev, name):
    # PROV-05 (dec. 5; dec. 9 step 3): beside `device`, the torch version, the CUDA version, the GPU
    # name and the TF32 setting; `device` and `dtype` as before
    m = _run_manifest(tmp_path, monkeypatch, dev)
    assert m["device"] == dev
    assert m["dtype"] == "float32"
    assert m["torch_version"] == torch.__version__
    assert m["cuda_version"] == "12.8"
    assert m["gpu_name"] == name
    assert m["tf32"] == _flags()


@pytest.mark.parametrize("dev", ["cpu", "mps"])
def test_prov06_run_manifest_on_a_non_cuda_run(tmp_path, monkeypatch, dev):
    # PROV-06 (dec. 5): on this machine's build, a CPU or MPS run records the build's CUDA version
    # (null on the Mac and in the CPU image) and a null GPU name; the keys are always present
    m = _run_manifest(tmp_path, monkeypatch, dev)
    assert KEYS <= set(m)
    assert m["device"] == dev
    assert m["torch_version"] == torch.__version__
    assert m["cuda_version"] == torch.version.cuda
    assert m["gpu_name"] is None
    assert m["tf32"] == _flags()
