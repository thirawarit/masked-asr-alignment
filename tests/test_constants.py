"""Spec numbers in one place, 0000 decision 1 and 0001 §2, §5-§9 (owner: alignment-engineer).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.constants
        ENCODER_ID, ENCODER_REVISION, HEAD_ID, HEAD_REVISION: str
        VOCAB_SIZE = 80
        FRAME_SECONDS = 0.02
        MAX_CLIP_SECONDS = 30.0
        EPS: float                 # tie threshold, nats per frame (starts at 0.02, §6)
        LEAK_THRESHOLD = 0.5
        EPS_DEC: float             # decoder tie threshold, nats per span (starts at 0.5, 0002)
        PRIOR_GAP_POINTS = 10.0    # prior check (0002 change 6)
        N_BOOTSTRAP = 1000
        CI_LEVEL = 0.95
        BOOTSTRAP_SEED: int
"""

from __future__ import annotations

import pytest

from _helpers import mod


def k():
    return mod("constants")


def test_pinned_model_revisions():
    # CON-01 (0000 decision 1)
    c = k()
    assert c.ENCODER_ID == "typhoon-ai/typhoon-whisper-medium"
    assert c.ENCODER_REVISION == "945a87c38a2a6390e43dbca1d09c060fd4c00bc2"
    assert c.HEAD_ID == "typhoon-ai/typhoon-whisper-medium-ctc"
    assert c.HEAD_REVISION == "da0a5a6988bc2f5fad6435632efba487e79e986c"


def test_frame_and_clip_limits():
    # CON-02 (§2, §5.1)
    c = k()
    assert c.VOCAB_SIZE == 80
    assert c.FRAME_SECONDS == pytest.approx(0.02)
    assert c.MAX_CLIP_SECONDS == pytest.approx(30.0)


def test_leak_threshold():
    # CON-03 (§7)
    assert k().LEAK_THRESHOLD == pytest.approx(0.5)


def test_eps_is_a_small_positive_number():
    # CON-04 (§6). The exact value is fixed on TTS + TVSpeech before any FLEURS
    # run; until then only its range is checked (exact-value check is planned).
    eps = k().EPS
    assert isinstance(eps, float)
    assert 0.0 < eps < 1.0


def test_eps_dec_is_a_positive_number():
    # CON-07 (0002 change 5): ε_dec starts at 0.5 nats per span and is fixed on
    # TTS + TVSpeech before FLEURS; until then only its range is checked.
    eps_dec = k().EPS_DEC
    assert isinstance(eps_dec, float)
    assert eps_dec > 0.0


def test_tie_and_leak_thresholds_are_the_fixed_0004_values():
    # CON-10 (was PLAN-01; 0004 decision 2: "ε = 0.02 nats per frame and ε_dec = 0.5 nats
    # per span are now fixed ... not changed after any FLEURS run", user answer "Fix as
    # is (Recommended)"; 0004 decision 1: "Leak threshold stays at 0.5 for FLEURS", user
    # answer "Keep 0.5 (Recommended)"). Exact values, not ranges: any change is a spec change
    c = k()
    assert isinstance(c.EPS, float) and c.EPS == 0.02
    assert isinstance(c.EPS_DEC, float) and c.EPS_DEC == 0.5
    assert isinstance(c.LEAK_THRESHOLD, float) and c.LEAK_THRESHOLD == 0.5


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
    leak_default = inspect.signature(mod("scoring.span_score").digit_leak).parameters["threshold"].default
    assert leak_default == c.LEAK_THRESHOLD
    boot = inspect.signature(mod("eval.bootstrap").bootstrap_replicates).parameters
    assert boot["n_resamples"].default == c.N_BOOTSTRAP
    assert boot["seed"].default == c.BOOTSTRAP_SEED
    drop = inspect.signature(mod("data.clips").drop_long_clips).parameters
    assert drop["max_seconds"].default == c.MAX_CLIP_SECONDS
    prior = inspect.signature(mod("eval.metrics").prior_check).parameters
    assert prior["max_gap_points"].default == c.PRIOR_GAP_POINTS
