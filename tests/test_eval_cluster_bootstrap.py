"""Cluster bootstrap over source groups, 0004 decision 3 and §3 rule (b) (owner: evaluation-analyst).

0004 decision 3: every rate and mean that has a CI also gets a second one from a
cluster bootstrap over source groups, with the same 1,000 resamples and seed
20261121. Rule (b): every group is its own cluster, single-clip groups included;
the cluster bootstrap handles uneven sizes.

Proposed interface (docs/quality/catalog.md; a proposal for research-lead):
    masked_asr_alignment.eval.bootstrap.cluster_bootstrap_replicates(
        results, statistic, groups: Mapping[str, str],      # clip_id -> group key
        n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED) -> np.ndarray
    cluster_bootstrap_ci(results, statistic, groups, n_resamples=N_BOOTSTRAP,
        seed=BOOTSTRAP_SEED, level=CI_LEVEL) -> tuple[float, float]

Contract the tests pin:
- each resample draws as many groups as `results` has, with replacement, and
  keeps every span of every clip of each drawn group;
- groups are taken in order of first appearance in `results` (as the clip
  bootstrap takes clips), so with one clip per group the replicates are
  *identical* to `bootstrap_replicates` with the same seed and n_resamples
  (the exact relation tested here);
- clips in `groups` but not in `results` are ignored;
- a None statistic is a NaN replicate (0002 cl. 14), as in the clip bootstrap.
"""

from __future__ import annotations

import inspect

import numpy as np
import pytest

from _helpers import mod


def b():
    return mod("eval.bootstrap")


def R(clip, span, d, c, leak=False):
    return mod("eval.metrics").SpanResult(
        dataset="tvspeech", clip_id=clip, span_id=span, format="plain",
        span_score_digit=d, span_score_cardinal=c, per_char_digit=d, per_char_cardinal=c,
        sentence_loss_digit=10.0, sentence_loss_cardinal=10.0,
        digit_leak=leak, scorer="decoder" if leak else "ctc",
        dec_ce_digit=10.0, dec_ce_cardinal=10.0, dec_sentence_ce_digit=50.0, dec_sentence_ce_cardinal=50.0,
    )


def cardinal_share(rows) -> float:
    return sum(r.span_score_cardinal > r.span_score_digit for r in rows) / len(rows)


def varied_table():
    """30 clips with 1-3 spans each (the BOOT-* table)."""
    rng = np.random.default_rng(123)
    rows = []
    for i in range(30):
        for j in range(int(rng.integers(1, 4))):
            rows.append(R(f"c{i}", f"s{i}_{j}", float(rng.normal(-1.0, 0.2)), float(rng.normal(-1.0, 0.2))))
    return rows


def video_groups(rows, size=3):
    """Clips c0..c29 in videos of `size` consecutive clips: v0 = c0-c2, ..."""
    return {r.clip_id: f"v{int(r.clip_id[1:]) // size}" for r in rows}


# ---- defaults: 1,000 resamples, seed 20261121 ------------------------------------------------
def test_defaults_are_1000_resamples_and_the_fixed_seed():
    # CBOOT-01 (0004 decision 3): the same 1,000 resamples and seed 20261121 as the clip CI
    c = mod("constants")
    for fn in (b().cluster_bootstrap_replicates, b().cluster_bootstrap_ci):
        params = inspect.signature(fn).parameters
        assert params["n_resamples"].default == c.N_BOOTSTRAP == 1000
        assert params["seed"].default == c.BOOTSTRAP_SEED == 20261121
    t = varied_table()
    reps = b().cluster_bootstrap_replicates(t, cardinal_share, video_groups(t))
    assert reps.shape == (1000,)
    np.testing.assert_array_equal(
        reps, b().cluster_bootstrap_replicates(t, cardinal_share, video_groups(t), n_resamples=1000, seed=20261121))


def test_same_seed_same_ci_and_other_seeds_differ():
    # CBOOT-02 (0004 decision 3; §9): reproducible from the seed
    t, grp = varied_table(), video_groups(varied_table())
    a = b().cluster_bootstrap_replicates(t, cardinal_share, grp, n_resamples=300, seed=11)
    np.testing.assert_array_equal(a, b().cluster_bootstrap_replicates(t, cardinal_share, grp, n_resamples=300, seed=11))
    assert not np.array_equal(a, b().cluster_bootstrap_replicates(t, cardinal_share, grp, n_resamples=300, seed=12))
    assert b().cluster_bootstrap_ci(t, cardinal_share, grp) == b().cluster_bootstrap_ci(t, cardinal_share, grp)


# ---- whole groups, with replacement ------------------------------------------------------------
def _counts(rows):
    """Encode (#A rows, #B rows, #C rows) as one float; each is at most 2 here."""
    n = {k: sum(r.clip_id == k for r in rows) for k in "ABC"}
    return n["A"] + 10 * n["B"] + 100 * n["C"]


def test_a_group_is_drawn_whole_with_replacement():
    # CBOOT-03 (0004 decision 3): clips A and B are one video, C another. A and B
    # always come together and as often as each other; each resample draws exactly 2
    # groups (A-or-C count adds to 2); every multiplicity 0, 1, 2 occurs
    rows = [R("A", "a", -1.0, -0.5), R("B", "b", -1.0, -0.5), R("C", "c", -0.5, -1.0)]
    reps = b().cluster_bootstrap_replicates(rows, _counts, {"A": "v1", "B": "v1", "C": "v2"},
                                            n_resamples=500, seed=0)
    na, nb, nc = reps % 10, (reps // 10) % 10, reps // 100
    np.testing.assert_array_equal(na, nb)
    np.testing.assert_array_equal(na + nc, np.full(500, 2.0))
    assert set(na.tolist()) == {0.0, 1.0, 2.0}


def test_resampling_whole_groups_limits_the_values():
    # CBOOT-04: video v1 = clips A, B, C (3 cardinal wins), video v2 = clip D (1 digit win).
    # Two groups drawn: {v1,v1} -> 1, {v1,v2} -> 3/4, {v2,v2} -> 0, and nothing else
    # (a clip bootstrap of the same table also gives 1/4, 1/2, 2/3, ...)
    rows = [R("A", "a", -1.0, -0.5), R("B", "b", -1.0, -0.5), R("C", "c", -1.0, -0.5), R("D", "d", -0.5, -1.0)]
    grp = {"A": "v1", "B": "v1", "C": "v1", "D": "v2"}
    reps = b().cluster_bootstrap_replicates(rows, cardinal_share, grp, n_resamples=1000, seed=0)
    assert {round(float(v), 9) for v in reps} == {0.0, 0.75, 1.0}


def test_uneven_groups_and_single_clip_groups_stay_their_own_clusters():
    # CBOOT-05 (0004 §3 rule (b)): sizes 5, 1, 1 -> 3 clusters, 3 draws per resample.
    # The resampled row count is a sum of 3 sizes from {5, 1, 1}: {3, 7, 11, 15}.
    # Merging the two single-clip videos would give {4, 7, 10}; dropping them, {5}.
    rows = [R(f"a{i}", "s", -1.0, -0.5) for i in range(5)] + [R("b0", "s", -1.0, -0.5), R("c0", "s", -1.0, -0.5)]
    grp = {f"a{i}": "big" for i in range(5)} | {"b0": "solo1", "c0": "solo2"}
    reps = b().cluster_bootstrap_replicates(rows, lambda t: float(len(t)), grp, n_resamples=1000, seed=0)
    assert set(reps.tolist()) == {3.0, 7.0, 11.0, 15.0}


def test_all_spans_of_a_clip_move_with_its_group():
    # CBOOT-06: a clip with 3 spans in a 2-clip video; the other clip has 1 span.
    # In every resample the 3-span clip contributes 3x as many rows as its partner.
    rows = [R("A", f"a{j}", -1.0, -0.5) for j in range(3)] + [R("B", "b", -1.0, -0.5), R("C", "c", -1.0, -0.5)]
    grp = {"A": "v1", "B": "v1", "C": "v2"}

    def ratio(t):
        na, nb = sum(r.clip_id == "A" for r in t), sum(r.clip_id == "B" for r in t)
        return None if nb == 0 else na / nb

    reps = b().cluster_bootstrap_replicates(rows, ratio, grp, n_resamples=300, seed=1)
    valid = reps[~np.isnan(reps)]
    assert valid.size > 0 and set(valid.tolist()) == {3.0}


# ---- the exact relation to the clip bootstrap ---------------------------------------------------
@pytest.mark.parametrize("relabel", [False, True])
def test_one_clip_per_group_is_exactly_the_clip_bootstrap(relabel):
    # CBOOT-07 (0004 decision 3; relation asked by the lead): with every group a single
    # clip, the replicates equal bootstrap_replicates value for value (same seed, same
    # n_resamples). With relabel, the group names sort in another order than the clips
    # appear; groups are taken in order of first appearance, so nothing changes.
    t = varied_table()
    clips = list(dict.fromkeys(r.clip_id for r in t))
    grp = {c: (f"z{len(clips) - i:03d}" if relabel else c) for i, c in enumerate(clips)}
    for n, seed in ((1000, 20261121), (200, 5)):
        np.testing.assert_array_equal(
            b().cluster_bootstrap_replicates(t, cardinal_share, grp, n_resamples=n, seed=seed),
            b().bootstrap_replicates(t, cardinal_share, n_resamples=n, seed=seed))
    assert b().cluster_bootstrap_ci(t, cardinal_share, grp) == b().bootstrap_ci(t, cardinal_share)


def test_one_clip_per_group_matches_the_skipped_resamples_too():
    # CBOOT-08 (0002 cl. 14 with 0004): a statistic that is None when clip B is not drawn
    # gives NaN at the same positions as the clip bootstrap
    rows = [R("A", "a", -1.0, -0.5), R("B", "b", -1.0, -0.5), R("C", "c", -0.5, -1.0)]

    def b_share(t):
        sel = [r for r in t if r.clip_id == "B"]
        return None if not sel else cardinal_share(sel)

    got = b().cluster_bootstrap_replicates(rows, b_share, {"A": "A", "B": "B", "C": "C"}, n_resamples=400, seed=2)
    want = b().bootstrap_replicates(rows, b_share, n_resamples=400, seed=2)
    np.testing.assert_array_equal(np.isnan(got), np.isnan(want))
    np.testing.assert_array_equal(got[~np.isnan(got)], want[~np.isnan(want)])
    assert b().count_skipped(got) == b().count_skipped(want) > 0


def test_groups_outside_the_results_are_ignored():
    # CBOOT-09: the run passes the whole manifest's mapping; clips and groups that are
    # not in `results` (another format, an unscored clip) do not change anything
    t = varied_table()
    grp = video_groups(t)
    extra = grp | {"unscored_1": "v99", "unscored_2": "v0"}
    np.testing.assert_array_equal(
        b().cluster_bootstrap_replicates(t, cardinal_share, grp, n_resamples=300, seed=4),
        b().cluster_bootstrap_replicates(t, cardinal_share, extra, n_resamples=300, seed=4))


# ---- skipped resamples (0002 cl. 14) and errors -------------------------------------------------
def test_none_is_skipped_and_counted_and_the_ci_uses_the_rest():
    # CBOOT-10 (0002 cl. 14 applied to the group CI): a resample with nothing to measure
    # is NaN and counted; the CI skips it; it raises only when no resample has a value
    rows = [R("A", "a", -1.0, -0.5), R("B", "b", -1.0, -0.5), R("C", "c", -1.0, -0.5)]
    grp = {"A": "v1", "B": "v1", "C": "v2"}

    def only_c(t):
        sel = [r for r in t if r.clip_id == "C"]
        return None if not sel else cardinal_share(sel)

    reps = b().cluster_bootstrap_replicates(rows, only_c, grp, n_resamples=400, seed=0)
    n_nan = b().count_skipped(reps)
    assert 40 < n_nan < 160  # P(v2 not drawn in 2 draws) = 1/4
    assert b().cluster_bootstrap_ci(rows, only_c, grp, n_resamples=400, seed=0) == pytest.approx((1.0, 1.0))
    with pytest.raises(ValueError):
        b().cluster_bootstrap_ci(rows, lambda t: None, grp, n_resamples=50, seed=0)


def test_bad_inputs_are_refused():
    # CBOOT-11: a scored clip with no group, an empty table, and n_resamples <= 0
    rows = [R("A", "a", -1.0, -0.5), R("B", "b", -1.0, -0.5)]
    with pytest.raises(ValueError):
        b().cluster_bootstrap_replicates(rows, cardinal_share, {"A": "v1"}, n_resamples=10, seed=0)
    with pytest.raises(ValueError):
        b().cluster_bootstrap_replicates([], cardinal_share, {}, n_resamples=10, seed=0)
    with pytest.raises(ValueError):
        b().cluster_bootstrap_replicates(rows, cardinal_share, {"A": "v1", "B": "v1"}, n_resamples=0, seed=0)


def test_exported():
    # CBOOT-12: public names
    assert {"cluster_bootstrap_replicates", "cluster_bootstrap_ci"} <= set(b().__all__)
