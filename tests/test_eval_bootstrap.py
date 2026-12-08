"""Bootstrap confidence intervals over clips, 0001 §8 and §9 (owner: evaluation-analyst).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.eval.bootstrap.bootstrap_replicates(
        results: Sequence[SpanResult], statistic: Callable[[Sequence[SpanResult]], float],
        n_resamples: int = 1000, seed: int = <fixed default>
    ) -> numpy.ndarray        # shape (n_resamples,); resamples whole clips with replacement
    bootstrap_ci(results, statistic, n_resamples=1000, seed=<fixed default>, level=0.95)
        -> tuple[float, float]
"""

from __future__ import annotations

import numpy as np
import pytest

from _helpers import mod


def b():
    return mod("eval.bootstrap")


def R(clip, span, d, c):
    return mod("eval.metrics").SpanResult(
        dataset="fleurs", clip_id=clip, span_id=span, format="price",
        span_score_digit=d, span_score_cardinal=c, per_char_digit=d, per_char_cardinal=c,
        sentence_loss_digit=10.0, sentence_loss_cardinal=10.0,
        digit_leak=False, latin_adjacent=False, label=None,
    )


def cardinal_share(rows) -> float:
    return sum(r.span_score_cardinal > r.span_score_digit for r in rows) / len(rows)


def varied_table():
    rng = np.random.default_rng(123)
    rows = []
    for i in range(30):
        for j in range(int(rng.integers(1, 4))):
            d = float(rng.normal(-1.0, 0.2))
            c = float(rng.normal(-1.0, 0.2))
            rows.append(R(f"c{i}", f"s{i}_{j}", d, c))
    return rows


def test_default_is_1000_resamples():
    # BOOT-01
    reps = b().bootstrap_replicates(varied_table(), cardinal_share)
    assert len(reps) == 1000


def test_same_seed_same_replicates():
    # BOOT-02
    t = varied_table()
    a = b().bootstrap_replicates(t, cardinal_share, n_resamples=300, seed=11)
    c = b().bootstrap_replicates(t, cardinal_share, n_resamples=300, seed=11)
    np.testing.assert_array_equal(a, c)


def test_default_seed_is_fixed():
    # BOOT-03: two calls without a seed give the same CI (fixed seed, §8-§9)
    t = varied_table()
    assert b().bootstrap_ci(t, cardinal_share) == b().bootstrap_ci(t, cardinal_share)


def test_different_seeds_differ():
    # BOOT-04
    t = varied_table()
    a = b().bootstrap_replicates(t, cardinal_share, n_resamples=300, seed=1)
    c = b().bootstrap_replicates(t, cardinal_share, n_resamples=300, seed=2)
    assert not np.array_equal(a, c)


def test_resampling_unit_is_the_clip():
    # BOOT-05: clip A has 3 cardinal wins, clip B has 1 digit win. Resampling
    # whole clips can only give 0, 3/4 or 1; resampling spans would give 1/4, 1/2 too.
    rows = [R("A", "a1", -1.0, -0.5), R("A", "a2", -1.0, -0.5), R("A", "a3", -1.0, -0.5),
            R("B", "b1", -0.5, -1.0)]
    reps = b().bootstrap_replicates(rows, cardinal_share, n_resamples=1000, seed=0)
    values = {round(float(v), 9) for v in reps}
    assert values <= {0.0, 0.75, 1.0}
    assert values == {0.0, 0.75, 1.0}


def test_ci_is_ordered_and_within_replicates():
    # BOOT-06
    t = varied_table()
    reps = b().bootstrap_replicates(t, cardinal_share, n_resamples=1000, seed=5)
    lo, hi = b().bootstrap_ci(t, cardinal_share, n_resamples=1000, seed=5)
    assert lo <= hi
    assert reps.min() <= lo and hi <= reps.max()


def test_ci_single_clip_is_degenerate():
    # BOOT-07: one clip -> every resample is the same table
    rows = [R("A", "a1", -1.0, -0.5), R("A", "a2", -0.5, -1.0)]
    lo, hi = b().bootstrap_ci(rows, cardinal_share, n_resamples=200, seed=0)
    assert lo == pytest.approx(0.5) and hi == pytest.approx(0.5)


def test_wider_level_gives_wider_interval():
    # BOOT-08: default level is 95 %; a 50 % interval is not wider
    t = varied_table()
    lo95, hi95 = b().bootstrap_ci(t, cardinal_share, n_resamples=1000, seed=3)
    lo50, hi50 = b().bootstrap_ci(t, cardinal_share, n_resamples=1000, seed=3, level=0.5)
    assert lo95 <= lo50 <= hi50 <= hi95


# ---- 0002 cl. 14: resamples without a value are skipped and counted ----------------------
def share_or_none(rows):
    """None when the resample holds no clip B span (a statistic with nothing to measure)."""
    b_rows = [r for r in rows if r.clip_id == "B"]
    return None if not b_rows else cardinal_share(b_rows)


def test_replicates_with_no_value_are_nan_and_counted():
    # BOOT-09 (cl. 14): None -> NaN in the replicates; count_skipped counts them.
    # With 2 clips, a resample misses B with probability 1/4.
    rows = [R("A", "a1", -1.0, -0.5), R("B", "b1", -1.0, -0.5)]
    reps = b().bootstrap_replicates(rows, share_or_none, n_resamples=400, seed=0)
    n_nan = int(np.isnan(reps).sum())
    assert 40 < n_nan < 160
    assert b().count_skipped(reps) == n_nan
    assert set(reps[~np.isnan(reps)].tolist()) == {1.0}


def test_percentile_ci_skips_nan_and_is_none_when_empty():
    # BOOT-10 (cl. 14): the CI uses only the replicates with a value
    reps = np.array([np.nan, 1.0, 2.0, 3.0, np.nan])
    lo, hi = b().percentile_ci(reps, 0.5)
    assert lo == pytest.approx(1.5) and hi == pytest.approx(2.5)
    assert b().percentile_ci(np.array([np.nan, np.nan])) is None


def test_bootstrap_ci_skips_resamples_without_a_value():
    # BOOT-11 (cl. 14): bootstrap_ci still gives an interval; it raises only
    # when no resample has a value
    rows = [R("A", "a1", -1.0, -0.5), R("B", "b1", -1.0, -0.5)]
    assert b().bootstrap_ci(rows, share_or_none, n_resamples=200, seed=0) == pytest.approx((1.0, 1.0))
    with pytest.raises(ValueError):
        b().bootstrap_ci(rows, lambda t: None, n_resamples=50, seed=0)
