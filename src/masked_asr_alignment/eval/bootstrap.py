"""Bootstrap confidence intervals over clips, 0001 §8-§9 (0002 clarification 14).

The resampling unit is the clip: each resample draws as many clips as the table
has, with replacement, and keeps every span of each drawn clip. The seed is
fixed (`constants.BOOTSTRAP_SEED`) and the number of resamples defaults to
`constants.N_BOOTSTRAP`, so a CI is reproducible from the run manifest.

A statistic may return None when a resample has nothing to measure (for
example, no decoder-decided span). That replicate is NaN in
`bootstrap_replicates`; `bootstrap_ci` skips it, and callers count the skips
with `count_skipped` (0002 cl. 14).

Cluster bootstrap (0004 decision 3, §3 rule (b), §5.2): the resampling unit is
a source group (a TVSpeech video, a FLEURS sentence id). Each resample draws as
many groups as the table has, with replacement, and keeps every span of every
clip of each drawn group. Groups are taken in order of first appearance in the
table, as clips are, and the same random draws are used; so with one clip per
group the replicates equal `bootstrap_replicates` exactly. Single-clip groups
stay their own clusters.
"""

from __future__ import annotations

from typing import Callable, Mapping, Sequence, TypeVar

import numpy as np

from masked_asr_alignment.constants import BOOTSTRAP_SEED, CI_LEVEL, N_BOOTSTRAP

__all__ = [
    "bootstrap_replicates",
    "bootstrap_ci",
    "count_skipped",
    "percentile_ci",
    "cluster_bootstrap_replicates",
    "cluster_bootstrap_ci",
]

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


def _source_groups(results: Sequence[T], groups: Mapping[str, str]) -> list[list[T]]:
    """Rows grouped by source group, groups in order of first appearance in `results`.

    Clips in `groups` but not in `results` are ignored. ValueError if a clip in
    `results` has no group.
    """
    out: dict[str, list[T]] = {}
    missing: list[str] = []
    for r in results:
        cid = r.clip_id  # type: ignore[attr-defined]
        if cid not in groups:
            if cid not in missing:
                missing.append(cid)
            continue
        out.setdefault(str(groups[cid]), []).append(r)
    if missing:
        raise ValueError(f"{len(missing)} scored clips have no source group, e.g. {missing[0]!r}")
    return list(out.values())


def _replicates(
    units: list[list[T]], statistic: Callable[[Sequence[T]], float | None], n_resamples: int, seed: int
) -> np.ndarray:
    idx = _resample_indices(len(units), n_resamples, seed)
    out = np.empty(n_resamples, dtype=np.float64)
    for k in range(n_resamples):
        rows = [r for i in idx[k] for r in units[i]]
        v = statistic(rows)
        out[k] = np.nan if v is None else float(v)
    return out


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
    return _replicates(groups, statistic, n_resamples, seed)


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


def cluster_bootstrap_replicates(
    results: Sequence[T],
    statistic: Callable[[Sequence[T]], float | None],
    groups: Mapping[str, str],
    n_resamples: int = N_BOOTSTRAP,
    seed: int = BOOTSTRAP_SEED,
) -> np.ndarray:
    """The statistic on `n_resamples` resamples of source groups; shape (n_resamples,), float64.

    `groups` maps clip_id to its group key (`eval.groups.group_keys`). A
    replicate whose statistic is None is NaN. Raises ValueError for an empty
    table, a non-positive `n_resamples`, or a clip in `results` with no group.
    """
    if n_resamples <= 0:
        raise ValueError(f"n_resamples must be positive, got {n_resamples}")
    if not results:
        raise ValueError("no results to resample")
    return _replicates(_source_groups(results, groups), statistic, n_resamples, seed)


def cluster_bootstrap_ci(
    results: Sequence[T],
    statistic: Callable[[Sequence[T]], float | None],
    groups: Mapping[str, str],
    n_resamples: int = N_BOOTSTRAP,
    seed: int = BOOTSTRAP_SEED,
    level: float = CI_LEVEL,
) -> tuple[float, float]:
    """Percentile cluster-bootstrap CI over source groups, skipping resamples with no value.

    Raises ValueError if no resample has a value.
    """
    ci = percentile_ci(cluster_bootstrap_replicates(results, statistic, groups, n_resamples, seed), level)
    if ci is None:
        raise ValueError("the statistic has no value in any resample")
    return ci
