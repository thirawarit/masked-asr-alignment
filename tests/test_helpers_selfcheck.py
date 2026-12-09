"""Self-checks of the test oracles in _helpers.py (no package code involved).

If these fail, the expected values in the other tests are wrong, not the build.
"""

from __future__ import annotations

import pytest
import torch
import torchaudio.functional as F

from _helpers import BLANK, brute_force_ctc_nll, ids, log_probs_from_probs, peaked_log_probs


def test_peaked_log_probs_are_normalized():
    # SELF-01
    lp = peaked_log_probs(["a", "-", "e"])
    assert torch.allclose(lp.exp().sum(dim=1), torch.ones(3), atol=1e-6)
    assert lp.dtype == torch.float32


def test_brute_force_ctc_matches_torch_ctc_loss_sum():
    # SELF-02
    lp = log_probs_from_probs([[0.6, 0.3, 0.1], [0.5, 0.2, 0.3], [0.2, 0.2, 0.6], [0.7, 0.1, 0.2]])
    target = [1, 2]
    ref = torch.nn.functional.ctc_loss(
        lp.unsqueeze(1).double(), torch.tensor([target]), torch.tensor([4]), torch.tensor([2]),
        blank=BLANK, reduction="sum",
    ).item()
    assert brute_force_ctc_nll(lp, target) == pytest.approx(ref, abs=1e-9)


@pytest.mark.parametrize(("value", "enabled"), [(None, False), ("0", False), ("", False), ("1", True)])
def test_model_tests_are_gated_by_env(monkeypatch, value, enabled):
    # SELF-04 (0002 clarification 11): model tests run only with MASKED_ASR_RUN_MODEL=1
    import conftest

    if value is None:
        monkeypatch.delenv("MASKED_ASR_RUN_MODEL", raising=False)
    else:
        monkeypatch.setenv("MASKED_ASR_RUN_MODEL", value)
    assert conftest.model_tests_enabled() is enabled


def _fake_devices(monkeypatch, cuda: bool, mps: bool, n_cuda: int) -> None:
    monkeypatch.setattr(torch.cuda, "is_available", lambda: cuda)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: n_cuda)
    monkeypatch.setattr(torch.backends.mps, "is_available", lambda: mps)


@pytest.mark.parametrize(
    ("value", "cuda", "mps", "n_cuda", "skips"),
    [
        (None, False, False, 0, False),
        ("", False, False, 0, False),
        ("cpu", False, False, 0, False),
        ("mps", False, True, 0, False),
        ("mps", True, False, 1, True),
        ("cuda", True, False, 1, False),
        ("cuda", False, True, 0, True),
        ("cuda:0", False, False, 0, True),
        ("cuda:1", True, False, 2, False),
        ("cuda:1", True, False, 1, True),
        ("gpu", False, False, 0, False),  # invalid: not skipped, so device() fails loudly
        # Phase B of 0009: values device() rejects with ValueError are not skipped either, even where a
        # looser rule would read them as a missing device (index 1 of 1 GPU, or CUDA absent)
        ("cuda:01", True, False, 1, False),     # leading zero
        ("cuda:๑", True, False, 1, False),  # Thai digit one
        ("cuda\n", False, True, 0, False),      # trailing newline
    ],
)
def test_model_device_gate(monkeypatch, value, cuda, mps, n_cuda, skips):
    # SELF-05 (0009 decision 9): a requested device this machine lacks skips the `model` tests,
    # with a reason that names MASKED_ASR_DEVICE and the value
    import conftest

    _fake_devices(monkeypatch, cuda, mps, n_cuda)
    if value is None:
        monkeypatch.delenv("MASKED_ASR_DEVICE", raising=False)
    else:
        monkeypatch.setenv("MASKED_ASR_DEVICE", value)
    reason = conftest.model_device_skip_reason()
    assert (reason is not None) is skips
    if skips:
        assert f"MASKED_ASR_DEVICE={value}" in reason


def test_model_device_gate_marks_only_model_items(monkeypatch, tmp_path):
    # SELF-06 (0009 decision 9): with MASKED_ASR_RUN_MODEL=1 and MASKED_ASR_DEVICE=cuda on a machine
    # without CUDA, collection skips each `model` item with the device reason and leaves the others
    import conftest

    _fake_devices(monkeypatch, cuda=False, mps=True, n_cuda=0)
    monkeypatch.setenv("MASKED_ASR_RUN_MODEL", "1")
    monkeypatch.setenv("MASKED_ASR_DEVICE", "cuda")
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))

    class Item:
        def __init__(self, *kw):
            self.keywords, self.marks = set(kw), []

        def add_marker(self, m):
            self.marks.append(m)

    model_item, plain = Item("model"), Item()
    conftest.pytest_collection_modifyitems(None, [model_item, plain])
    assert [m.name for m in model_item.marks] == ["skip"]
    assert "MASKED_ASR_DEVICE=cuda" in model_item.marks[0].kwargs["reason"]
    assert plain.marks == []


def test_torchaudio_forced_align_reference_path():
    # SELF-03
    lp = peaked_log_probs(["a", "a", "b", "-", "c", "d", "d", "-", "e", "-"])
    path, _ = F.forced_align(lp.unsqueeze(0), torch.tensor([ids("abcde")], dtype=torch.int32), blank=BLANK)
    assert path[0].tolist() == ids("aab") + [BLANK] + ids("cdd") + [BLANK] + ids("e") + [BLANK]
