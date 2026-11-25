"""Bootstrap confidence intervals over clips, 0001 §8-§9 (0002 clarification 14).

The resampling unit is the clip: each resample draws as many clips as the table
has, with replacement, and keeps every span of each drawn clip. The seed is
fixed (`constants.BOOTSTRAP_SEED`) and the number of resamples defaults to
`constants.N_BOOTSTRAP`, so a CI is reproducible from the run manifest.

A statistic may return None when a resample has nothing to measure (for
example, no decoder-decided span). That replicate is NaN in
`bootstrap_replicates`; `bootstrap_ci` skips it, and callers count the skips
with `count_skipped` (0002 cl. 14).
"""

from __future__ import annotations

from typing import Callable, Sequence, TypeVar

import numpy as np

from masked_asr_alignment.constants import BOOTSTRAP_SEED, CI_LEVEL, N_BOOTSTRAP

__all__ = ["bootstrap_replicates", "bootstrap_ci", "count_skipped", "percentile_ci"]

T = TypeVar("T")


def _clip_groups(results: Sequence[T]) -> list[list[T]]:
    """Rows grouped by `clip_id`, clips in order of first appearance."""
    groups: dict[str, list[T]] = {}
    for r in results:
        groups.setdefault(r.clip_id, []).append(r)  # type: ignore[attr-defined]
    return list(groups.values())


def _resample_indices(n_clips: int, n_resamples: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.integers(0, n_clips, size=(n_resamples, n_clips))


def bootstrap_replicates(
    results: Sequence[T],
    statistic: Callable[[Sequence[T]], float | None],
    n_resamples: int = N_BOOTSTRAP,
    seed: int = BOOTSTRAP_SEED,
) -> np.ndarray:
    """The statistic on `n_resamples` clip resamples; shape (n_resamples,), float64.

    A replicate whose statistic is None is NaN. Raises ValueError for an empty
    table or a non-positive `n_resamples`.
    """
    if n_resamples <= 0:
        raise ValueError(f"n_resamples must be positive, got {n_resamples}")
    groups = _clip_groups(results)
    if not groups:
        raise ValueError("no results to resample")
    idx = _resample_indices(len(groups), n_resamples, seed)
    out = np.empty(n_resamples, dtype=np.float64)
    for k in range(n_resamples):
        rows = [r for i in idx[k] for r in groups[i]]
        v = statistic(rows)
        out[k] = np.nan if v is None else float(v)
    return out


def count_skipped(replicates: np.ndarray) -> int:
    """Replicates with no value (the statistic returned None)."""
    return int(np.isnan(replicates).sum())


def percentile_ci(replicates: np.ndarray, level: float = CI_LEVEL) -> tuple[float, float] | None:
    """Percentile interval over the non-NaN replicates; None if there are none."""
    if not 0.0 < level < 1.0:
        raise ValueError(f"level must be in (0, 1), got {level}")
    valid = replicates[~np.isnan(replicates)]
    if valid.size == 0:
        return None
    alpha = (1.0 - level) / 2.0
    lo, hi = np.quantile(valid, [alpha, 1.0 - alpha])
    return float(lo), float(hi)


def bootstrap_ci(
    results: Sequence[T],
    statistic: Callable[[Sequence[T]], float | None],
    n_resamples: int = N_BOOTSTRAP,
    seed: int = BOOTSTRAP_SEED,
    level: float = CI_LEVEL,
) -> tuple[float, float]:
    """Percentile bootstrap CI over clips, skipping resamples with no value.

    Raises ValueError if no resample has a value.
    """
    ci = percentile_ci(bootstrap_replicates(results, statistic, n_resamples, seed), level)
    if ci is None:
        raise ValueError("the statistic has no value in any resample")
    return ci
