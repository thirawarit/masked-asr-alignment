"""0009 decisions 2 and 3: device selection, the CUDA sync, exact fp32 (owner: alignment-engineer).

No GPU is needed: CUDA and MPS are faked with monkeypatch. The fakes replace
`torch.cuda.is_available`, `torch.cuda.device_count`, `torch.backends.mps.is_available`
and `torch.mps.is_available`; the builder must query availability through these.

Proposed interface (qa, Phase A of 0009):
    masked_asr_alignment.align.model.DEVICE_ENV = "MASKED_ASR_DEVICE"
    masked_asr_alignment.align.model.device() -> str
        1. $MASKED_ASR_DEVICE, if set and not empty. Accepted values, matched
           exactly (case-sensitive, no stripping): "cuda", "cuda:N" (N a decimal
           integer >= 0), "mps", "cpu". Returned as given.
           - any other value: ValueError naming MASKED_ASR_DEVICE and the value;
           - a valid value whose device is not available: RuntimeError naming
             MASKED_ASR_DEVICE ("cuda"/"cuda:N" without CUDA, "cuda:N" with
             N >= torch.cuda.device_count(), "mps" without MPS). Never a fallback.
        2. else "cuda" if torch.cuda.is_available();
        3. else "mps" if torch.backends.mps.is_available();
        4. else "cpu".
        An empty MASKED_ASR_DEVICE counts as unset (as MASKED_ASR_MODELS_DIR does).
    align.edge.load_edge() resolves the device before it reads any model file, so a
        wrong or unavailable device stops the run before anything is loaded.
    masked_asr_alignment.align.model.configure_fp32_numerics() -> None
        Sets torch.backends.cuda.matmul.allow_tf32 = False and
        torch.backends.cudnn.allow_tf32 = False (0009 decision 3), through these
        legacy flags only: torch 2.15 raises on reading them once the newer
        `fp32_precision` API has been mixed in. Needs no GPU; idempotent. The
        model loader (`load_edge` in align/edge.py) calls it.
    align.emissions.edge_log_probs synchronizes on CUDA as it does on MPS
        (torch.cuda.synchronize or torch.accelerator.synchronize) and still
        returns the log-probs on the CPU.

DEV-01 … DEV-08, TF32-01 … TF32-04.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from _helpers import mod

SRC = Path(__file__).resolve().parents[1] / "src" / "masked_asr_alignment"
ENV = "MASKED_ASR_DEVICE"


def model():
    return mod("align.model")


@pytest.fixture
def fake_devices(monkeypatch):
    """Set what CUDA and MPS report: fake_devices(cuda=bool, mps=bool, n_cuda=int)."""

    def apply(cuda: bool = False, mps: bool = False, n_cuda: int | None = None) -> None:
        n = (1 if cuda else 0) if n_cuda is None else n_cuda
        monkeypatch.setattr(torch.cuda, "is_available", lambda: cuda)
        monkeypatch.setattr(torch.cuda, "device_count", lambda: n)
        monkeypatch.setattr(torch.backends.mps, "is_available", lambda: mps)
        monkeypatch.setattr(torch.mps, "is_available", lambda: mps, raising=False)

    monkeypatch.delenv(ENV, raising=False)
    return apply


# ---- DEV: the order env -> cuda -> mps -> cpu ---------------------------------------------
def test_dev00_env_name_is_public():
    # DEV-00 (dec. 2): the variable's name is exported, so docs and tests share it
    assert model().DEVICE_ENV == ENV


@pytest.mark.parametrize(
    ("cuda", "mps", "want"),
    [(True, True, "cuda"), (True, False, "cuda"), (False, True, "mps"), (False, False, "cpu")],
)
def test_dev01_auto_order_is_cuda_then_mps_then_cpu(fake_devices, cuda, mps, want):
    # DEV-01 (dec. 2): without MASKED_ASR_DEVICE, cuda if available, else mps, else cpu
    fake_devices(cuda=cuda, mps=mps)
    assert model().device() == want


def test_dev02_empty_env_counts_as_unset(fake_devices, monkeypatch):
    # DEV-02 (dec. 2; qa proposal, as MASKED_ASR_MODELS_DIR): MASKED_ASR_DEVICE= falls back to the auto order
    fake_devices(cuda=False, mps=True)
    monkeypatch.setenv(ENV, "")
    assert model().device() == "mps"


@pytest.mark.parametrize(
    ("value", "cuda", "mps", "n_cuda", "want"),
    [
        ("cpu", True, True, 2, "cpu"),        # the env wins over an available GPU
        ("mps", True, True, 2, "mps"),        # ... and over CUDA
        ("cuda", True, True, 1, "cuda"),
        ("cuda:0", True, False, 1, "cuda:0"),
        ("cuda:1", True, False, 2, "cuda:1"),
        ("cuda:7", True, False, 8, "cuda:7"),
    ],
)
def test_dev03_env_selects_the_device(fake_devices, monkeypatch, value, cuda, mps, n_cuda, want):
    # DEV-03 (dec. 2): MASKED_ASR_DEVICE = cuda, cuda:N, mps or cpu is used as given
    fake_devices(cuda=cuda, mps=mps, n_cuda=n_cuda)
    monkeypatch.setenv(ENV, value)
    assert model().device() == want


@pytest.mark.parametrize(
    ("value", "cuda", "mps", "n_cuda"),
    [
        ("cuda", False, True, 0),     # no CUDA: must not fall back to the available MPS
        ("cuda", False, False, 0),    # ... nor to the CPU
        ("cuda:0", False, True, 0),
        ("cuda:1", True, False, 1),   # only device 0 exists
        ("cuda:2", True, False, 2),
        ("mps", True, False, 1),      # no MPS: must not fall back to CUDA
        ("mps", False, False, 0),
    ],
)
def test_dev04_requested_but_unavailable_device_raises(fake_devices, monkeypatch, value, cuda, mps, n_cuda):
    # DEV-04 (dec. 2): "the run stops with an error. It never falls back silently."
    fake_devices(cuda=cuda, mps=mps, n_cuda=n_cuda)
    monkeypatch.setenv(ENV, value)
    with pytest.raises(RuntimeError, match=ENV):
        model().device()


INVALID = ["gpu", "auto", "tpu", "xla", "meta", "CUDA", "Cuda", " cuda", "cuda ", "cuda:", "cuda:x",
           "cuda:-1", "cuda:0,1", "cuda:1:0", "cuda0", "cpu:0", "mps:0",
           # Phase B of 0009: torch.device rejects these too; ASCII digits only, no leading zero, no newline
           "cuda:01", "cuda:00", "cuda:๑", "cuda:١", "cuda\n", "cpu\n"]


@pytest.mark.parametrize("value", INVALID)
def test_dev05_invalid_value_raises_value_error(fake_devices, monkeypatch, value):
    # DEV-05 (dec. 2): only cuda, cuda:N, mps, cpu; anything else is a ValueError (every device available,
    # so the error can only come from the value)
    fake_devices(cuda=True, mps=True, n_cuda=8)
    monkeypatch.setenv(ENV, value)
    with pytest.raises(ValueError, match=ENV):
        model().device()


def test_dev06_unavailable_device_stops_the_load_before_any_model_file(fake_devices, monkeypatch, tmp_path):
    # DEV-06 (dec. 2; qa proposal: fail fast): with MASKED_ASR_DEVICE=cuda and no CUDA, load_edge()
    # raises the device error, not the file check of the (empty) models folder, which comes later
    fake_devices(cuda=False, mps=True)
    monkeypatch.setenv(ENV, "cuda")
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    with pytest.raises(RuntimeError, match=ENV):
        mod("align.edge").load_edge()


def test_dev07_invalid_value_stops_the_load_before_any_model_file(fake_devices, monkeypatch, tmp_path):
    # DEV-07 (dec. 2; qa proposal: fail fast): the same for an invalid value
    fake_devices(cuda=True, mps=True)
    monkeypatch.setenv(ENV, "gpu")
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    with pytest.raises(ValueError, match=ENV):
        mod("align.edge").load_edge()


# ---- DEV-08: emissions synchronize on CUDA as on MPS ------------------------------------
def _fake_emissions(monkeypatch, dev: str):
    """edge_log_probs with a fake edge model on `dev`; returns the list of synchronize calls."""
    em = mod("align.emissions")
    v = 2049

    class _Feats:  # stands in for the features tensor; `.to(dev)` must not need a real GPU
        def unsqueeze(self, _):
            return self

        def to(self, *_a, **_k):
            return self

    class _Module:
        def features(self, audio):
            return _Feats()

        def __call__(self, x):
            return torch.zeros(1, mod("align.window").edge_n_frames(16000), v)

    fake_model = SimpleNamespace(module=_Module(), device=dev)
    monkeypatch.setattr(mod("align.edge"), "load_edge", lambda: fake_model)
    calls: list[str] = []
    monkeypatch.setattr(torch.cuda, "synchronize", lambda *a, **k: calls.append("cuda"))
    monkeypatch.setattr(torch.mps, "synchronize", lambda *a, **k: calls.append("mps"))
    if hasattr(torch, "accelerator"):
        monkeypatch.setattr(torch.accelerator, "synchronize", lambda *a, **k: calls.append("accelerator"),
                            raising=False)
    lp = em.edge_log_probs(np.zeros(16000, dtype=np.float32), 16000)
    return lp, calls


@pytest.mark.parametrize(("dev", "sync"), [("cuda", {"cuda", "accelerator"}), ("cuda:1", {"cuda", "accelerator"}),
                                           ("mps", {"mps", "accelerator"})])
def test_dev08_emissions_synchronize_on_the_gpu_and_return_cpu_fp32(monkeypatch, dev, sync):
    # DEV-08 (dec. 2: "Where emissions.py:37 synchronizes for MPS, CUDA does the same"): a GPU device
    # is synchronized before the copy; the log-probs come back on the CPU in fp32 (forced alignment
    # runs on the CPU)
    lp, calls = _fake_emissions(monkeypatch, dev)
    assert set(calls) & sync, f"no synchronize call for {dev}: {calls}"
    assert lp.device.type == "cpu"
    assert lp.dtype == torch.float32
    assert tuple(lp.shape) == (13, 2049)


# ---- TF32: exact fp32 (decision 3) ------------------------------------------------------
@pytest.fixture
def tf32_on():
    """Both TF32 flags True (legacy API), restored afterwards."""
    b = torch.backends
    saved = (b.cuda.matmul.allow_tf32, b.cudnn.allow_tf32)
    b.cuda.matmul.allow_tf32 = True
    b.cudnn.allow_tf32 = True
    yield
    b.cuda.matmul.allow_tf32, b.cudnn.allow_tf32 = saved


def test_tf32_01_configure_turns_both_flags_off(tf32_on):
    # TF32-01 (dec. 3): after the setup, allow_tf32 is False for cuBLAS matmul and for cuDNN;
    # the fp32 matmul precision is "highest". No GPU is needed.
    assert torch.backends.cuda.matmul.allow_tf32 and torch.backends.cudnn.allow_tf32
    model().configure_fp32_numerics()
    assert torch.backends.cuda.matmul.allow_tf32 is False
    assert torch.backends.cudnn.allow_tf32 is False
    assert torch.get_float32_matmul_precision() == "highest"


def test_tf32_02_configure_is_idempotent(tf32_on):
    # TF32-02 (dec. 3): calling it again changes nothing and does not raise (no mixed TF32 APIs)
    model().configure_fp32_numerics()
    model().configure_fp32_numerics()
    assert (torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32) == (False, False)


def test_tf32_03_the_model_loader_calls_configure():
    # TF32-03 (dec. 3: "set when the model loads"): `load_edge` in align/edge.py calls
    # configure_fp32_numerics (static: the real load needs the weights)
    tree = ast.parse((SRC / "align" / "edge.py").read_text(encoding="utf-8"))
    callers = set()
    for fn in ast.walk(tree):
        if isinstance(fn, ast.FunctionDef):
            for node in ast.walk(fn):
                if isinstance(node, ast.Call):
                    f = node.func
                    name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
                    if name == "configure_fp32_numerics":
                        callers.add(fn.name)
    assert callers & {"load_edge"}, f"configure_fp32_numerics is called from {sorted(callers)}"


REDUCED_PRECISION = [
    (r"\bbfloat16\b", "bf16"),
    (r"\bfloat16\b", "fp16"),
    (r"\bhalf\s*\(", ".half()"),
    (r"\bautocast\b", "autocast"),
    (r"\btorch\.amp\b", "torch.amp"),
    (r"set_float32_matmul_precision\s*\(\s*['\"](high|medium)['\"]", "matmul precision below highest"),
    (r"allow_tf32\s*=\s*True", "TF32 on"),
    (r"allow_bf16_reduced_precision_reduction\s*=\s*True", "bf16 reductions"),
    (r"allow_fp16_reduced_precision_reduction\s*=\s*True", "fp16 reductions"),
    (r"fp32_precision\s*=\s*['\"]tf32['\"]", "TF32 on (new API)"),
]


@pytest.mark.parametrize(("pattern", "what"), REDUCED_PRECISION, ids=[w for _, w in REDUCED_PRECISION])
def test_tf32_04_no_reduced_precision_in_src(pattern, what):
    # TF32-04 (dec. 3: "No bf16 or fp16"; 0000 decision 1, fp32): nothing under src/ casts to a
    # reduced precision or turns TF32 on
    hits = [f"{py.relative_to(SRC.parent.parent)}:{i}"
            for py in sorted(SRC.rglob("*.py"))
            for i, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1)
            if re.search(pattern, line) and not line.lstrip().startswith("#")]
    assert not hits, f"{what}: {hits}"
