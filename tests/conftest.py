"""Shared pytest configuration for the 0001 scoring-method test suite.

- Registers the markers `model`, `data`, `synthetic` (no pyproject edit needed).
- Skips marked tests when the git-ignored files they need are absent.
- Skips `model` tests unless MASKED_ASR_RUN_MODEL=1, even when models/ is
  present (0002 clarification 11: they load ~3 GB, peak ~5 GB).
- Skips `model` tests, with a reason naming MASKED_ASR_DEVICE, when that
  variable asks for a device this machine does not have (0009 decision 9).
- Blocks outbound network connections in every test (tests must be offline).

Owned by qa-reviewer. Builders must not edit anything under tests/.
"""

from __future__ import annotations

import os
import re
import socket
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent

HEAD_DIRNAME = "typhoon-whisper-medium-ctc"
ENCODER_DIRNAME = "typhoon-whisper-medium"


def _find_upwards(relative: str) -> Path | None:
    """Return the first ancestor of the repo root that contains `relative`.

    Agent worktrees live inside the main checkout (.claude/worktrees/<id>), and
    models/ and data/ live only in the main checkout, so we search upwards.
    """
    for base in (REPO_ROOT, *REPO_ROOT.parents):
        candidate = base / relative
        if candidate.exists():
            return candidate
    return None


def model_a_dir() -> Path | None:
    """The models folder holding model A (its CTC head), or None. MASKED_ASR_MODELS_DIR wins."""
    env = os.environ.get("MASKED_ASR_MODELS_DIR")
    if env:
        p = Path(env)
        return p if p.is_dir() else None
    found = _find_upwards(f"models/{HEAD_DIRNAME}/ctc_vocab.json")
    return found.parent.parent if found else None


def models_dir() -> Path | None:
    """Any models folder: model A's, else the one holding typhoon-asr-edge (0010 cl. 6b).

    It does not need model A's files: with only models/typhoon-asr-edge/ present it
    returns that folder's parent. Which `model` items run is decided per item in
    `pytest_collection_modifyitems` (edge items need edge_dir(), the others model_a_dir()).
    """
    a = model_a_dir()
    if a is not None:
        return a
    e = edge_dir()
    return e.parent if e is not None else None


def model_tests_enabled() -> bool:
    """0002 clarification 11: model tests run only with MASKED_ASR_RUN_MODEL=1."""
    return os.environ.get("MASKED_ASR_RUN_MODEL") == "1"


DEVICE_ENV = "MASKED_ASR_DEVICE"
# The same rule as align.model.device(), used with fullmatch: ASCII digits only (`\d` would take Thai or
# Arabic-Indic digits), no leading zero (torch rejects "cuda:01"), and no trailing newline (`$` allows one).
# A value this rejects is not skipped, so device() fails on it with its ValueError (Phase B of 0009).
_DEVICE_VALUE = re.compile(r"cuda(?::(0|[1-9][0-9]*))?|mps|cpu")


def model_device_skip_reason() -> str | None:
    """0009 decision 9: why the `model` tests cannot run on the requested device, or None.

    A valid MASKED_ASR_DEVICE naming a device this machine does not have skips
    the `model` tests with this reason. An invalid value does not skip: the
    tests then fail on `align.model.device()`'s ValueError, which is louder.
    """
    want = os.environ.get(DEVICE_ENV, "")
    m = _DEVICE_VALUE.fullmatch(want)
    if not want or m is None:
        return None
    import torch

    if want.startswith("cuda"):
        if not torch.cuda.is_available():
            return (f"{DEVICE_ENV}={want} requested, but CUDA is not available here "
                    f"(torch {torch.__version__}, torch.version.cuda={torch.version.cuda}; "
                    f"on an NVIDIA machine install with `uv sync --frozen --project cuda` and run with "
                    f"`uv run --frozen --project cuda …`)")
        n, idx = torch.cuda.device_count(), int(m.group(1) or 0)
        if idx >= n:
            return f"{DEVICE_ENV}={want} requested, but this machine has {n} CUDA device(s)"
    elif want == "mps" and not torch.backends.mps.is_available():
        return f"{DEVICE_ENV}=mps requested, but MPS is not available here"
    return None


def data_dir() -> Path | None:
    env = os.environ.get("MASKED_ASR_DATA_DIR")
    if env:
        p = Path(env)
        return p if p.is_dir() else None
    found = _find_upwards("data/raw")
    return found.parent if found else None


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "model: needs the local model files under models/; skipped unless MASKED_ASR_RUN_MODEL=1",
    )
    config.addinivalue_line(
        "markers", "data: needs the local datasets under data/raw/ (skipped if absent)"
    )
    config.addinivalue_line(
        "markers",
        "synthetic: needs the local TTS fixtures under data/synthetic/ (skipped if absent)",
    )


def is_edge_item(item) -> bool:  # type: ignore[no-untyped-def]
    """0010: an edge `model` item is one that takes the `edge_path` fixture."""
    return "edge_path" in getattr(item, "fixturenames", ())


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    mdir = models_dir()
    mdir_a = model_a_dir()
    edir = edge_dir()
    ddir = data_dir()
    have_synth = ddir is not None and (ddir / "synthetic").is_dir()
    run_model = model_tests_enabled()
    skip_model_off = pytest.mark.skip(reason="model tests are off (set MASKED_ASR_RUN_MODEL=1)")
    skip_model = pytest.mark.skip(reason=f"models/{HEAD_DIRNAME} not found (set MASKED_ASR_MODELS_DIR)")
    skip_edge = pytest.mark.skip(reason=f"models/{EDGE_DIRNAME}/model.safetensors not found "
                                        "(set MASKED_ASR_MODELS_DIR)")
    skip_data = pytest.mark.skip(reason="data/raw/ not found (set MASKED_ASR_DATA_DIR)")
    skip_synth = pytest.mark.skip(reason="data/synthetic/ not found")
    dev_reason = model_device_skip_reason() if run_model and mdir is not None else None
    for item in items:
        edge = is_edge_item(item)
        if "model" in item.keywords and not run_model:
            item.add_marker(skip_model_off)
        elif "model" in item.keywords and edge and edir is None:
            item.add_marker(skip_edge)
        elif "model" in item.keywords and not edge and mdir_a is None:
            item.add_marker(skip_model)
        elif "model" in item.keywords and dev_reason is not None:
            item.add_marker(pytest.mark.skip(reason=dev_reason))
        if "data" in item.keywords and ddir is None:
            item.add_marker(skip_data)
        if "synthetic" in item.keywords and not have_synth:
            item.add_marker(skip_synth)


# --------------------------------------------------------------------------
# Offline guard: any attempt to open an internet socket fails the test.
# --------------------------------------------------------------------------
class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> None:
    real_connect = socket.socket.connect

    def guarded_connect(self: socket.socket, address, *args, **kwargs):  # type: ignore[no-untyped-def]
        if self.family in (socket.AF_INET, socket.AF_INET6):
            raise NetworkBlocked(f"network access attempted in a test: {address!r}")
        return real_connect(self, address, *args, **kwargs)

    def guarded_create_connection(address, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise NetworkBlocked(f"network access attempted in a test: {address!r}")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")


@pytest.fixture
def models_path() -> Path:
    """Model A's models folder (the model A `model` tests)."""
    p = model_a_dir()
    if p is None:
        pytest.skip("models/ not found")
    return p


@pytest.fixture
def data_path() -> Path:
    p = data_dir()
    if p is None:
        pytest.skip("data/ not found")
    return p


# --------------------------------------------------------------------------
# 0010: typhoon-asr-edge files (models/typhoon-asr-edge/, git-ignored).
# Edge tests that read them are marked `model` (decision 16: the
# MASKED_ASR_RUN_MODEL=1 gate stays) and also take `edge_path`, which skips
# when the converted weights are absent. They never open the .nemo archive.
# --------------------------------------------------------------------------
EDGE_DIRNAME = "typhoon-asr-edge"


def edge_dir() -> Path | None:
    env = os.environ.get("MASKED_ASR_MODELS_DIR")
    if env:
        p = Path(env) / EDGE_DIRNAME
        return p if (p / "model.safetensors").is_file() else None
    found = _find_upwards(f"models/{EDGE_DIRNAME}/model.safetensors")
    return found.parent if found else None


@pytest.fixture
def edge_path(monkeypatch: pytest.MonkeyPatch) -> Path:
    """models/typhoon-asr-edge/; MASKED_ASR_MODELS_DIR is set to its parent for the loaders."""
    p = edge_dir()
    if p is None:
        pytest.skip("models/typhoon-asr-edge/model.safetensors not found")
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(p.parent))
    return p
