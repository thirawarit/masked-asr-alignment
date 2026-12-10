"""Spec numbers in one place, 0001 §2, §5-§9 (owner: alignment-engineer).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.constants
        MAX_CLIP_SECONDS = 30.0
        PRIOR_GAP_POINTS = 10.0    # prior check (0002 change 6), for old model A runs
        N_BOOTSTRAP = 1000
        CI_LEVEL = 0.95
        BOOTSTRAP_SEED: int
    The edge constants are checked in test_edge_constants.py.
"""

from __future__ import annotations

import pytest

from _helpers import mod


def k():
    return mod("constants")


def test_frame_and_clip_limits():
    # CON-02 (§2, §5.1)
    c = k()
    assert c.MAX_CLIP_SECONDS == pytest.approx(30.0)


def test_prior_gap_points():
    # CON-08 (0002 change 6): "more than 10 points below"
    assert k().PRIOR_GAP_POINTS == pytest.approx(10.0)


def test_bootstrap_settings():
    # CON-05 (§8)
    c = k()
    assert c.N_BOOTSTRAP == 1000
    assert c.CI_LEVEL == pytest.approx(0.95)
    assert isinstance(c.BOOTSTRAP_SEED, int)


def test_bootstrap_seed_value():
    # CON-09 (lead answer 1): BOOTSTRAP_SEED = 20261121
    assert k().BOOTSTRAP_SEED == 20261121


def test_defaults_follow_the_constants():
    # CON-06: function defaults are the spec constants, not private copies
    import inspect

    c = k()
    boot = inspect.signature(mod("eval.bootstrap").bootstrap_replicates).parameters
    assert boot["n_resamples"].default == c.N_BOOTSTRAP
    assert boot["seed"].default == c.BOOTSTRAP_SEED
    drop = inspect.signature(mod("data.clips").drop_long_clips).parameters
    assert drop["max_seconds"].default == c.MAX_CLIP_SECONDS
    prior = inspect.signature(mod("eval.metrics").prior_check).parameters
    assert prior["max_gap_points"].default == c.PRIOR_GAP_POINTS
