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


def test_torchaudio_forced_align_reference_path():
    # SELF-03
    lp = peaked_log_probs(["a", "a", "b", "-", "c", "d", "d", "-", "e", "-"])
    path, _ = F.forced_align(lp.unsqueeze(0), torch.tensor([ids("abcde")], dtype=torch.int32), blank=BLANK)
    assert path[0].tolist() == ids("aab") + [BLANK] + ids("cdd") + [BLANK] + ids("e") + [BLANK]
