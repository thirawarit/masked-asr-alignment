"""Group-level CIs in the report table, 0004 decision 3 and §3 rules (b)-(c) (owner: evaluation-analyst).

0004 decision 3 (amends 0001 §8): the clip-level bootstrap stays the main CI.
Every rate and mean that has a CI also gets a second one from a cluster
bootstrap over source groups, with the same 1,000 resamples and seed 20261121.
Rule (b): the number of groups is reported next to each group CI.
0002 cl. 14 applies to the group CI too: resamples with no decoder-decided span
are skipped and counted, and with fewer than 10 decoder-decided **spans** in a
format the mean ΔDEC group CI is undefined. (Cl. 14 counts spans, not groups;
whether a minimum number of groups is needed is open question 1. No test
asserts a group minimum.)

Proposed interface (docs/quality/catalog.md; a proposal for research-lead):
    masked_asr_alignment.eval.metrics.group_cis(
        results, groups: Mapping[str, str], eps, eps_dec,
        n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED) -> dict[str, dict]
- the same keys as `summarize` (each format present, plus "overall"), each row
  resampled over that row's own spans, as `summarize` does for the clip CI;
- per row, for every `<name>_ci` that `summarize` reports:
  `<name>_group_ci` (None exactly when `<name>_ci` is None) and
  `<name>_group_ci_skipped`; plus `mean_decoder_delta_group_ci_defined`;
- the group counts: `n_groups` (groups with a kept span: the clusters
  resampled), `n_groups_ctc` and `n_groups_decoder` (groups with a kept CTC- or
  decoder-decided span: the groups behind the mean Δ and mean ΔDEC);
- `summarize` is unchanged and holds no group key; the clip CI is the main CI.
"""

from __future__ import annotations

import inspect

import pytest

from _helpers import mod
from test_eval_metrics import EPS, EPS_DEC, R, ci_table, report_table

N = 200
CI_NAMES = ("win_rate_cardinal", "mean_delta", "mean_decoder_delta")


def m():
    return mod("eval.metrics")


def gcis(table, groups, seed=0, n=N):
    return m().group_cis(table, groups, EPS, EPS_DEC, n_resamples=n, seed=seed)


def clip_summary(table, seed=0, n=N):
    return m().summarize(table, EPS, EPS_DEC, n_resamples=n, seed=seed)


def one_clip_per_group(table, prefix=""):
    return {r.clip_id: prefix + r.clip_id for r in table}


def evm46_table():
    """EVM-46: 20 clips with a CTC span; clip k0 also has 10 decoder-decided spans."""
    t = [R(f"k{i}", "a", -1.0, -0.9) for i in range(20)]
    t += [R("k0", f"b{j}", -1.0, -1.0, leak=True, dec_d=12.0, dec_c=10.0) for j in range(10)]
    return t


TABLES = {"report": report_table, "ci10": lambda: ci_table(10), "evm46": evm46_table}


# ---- keys: every clip CI gets a group CI ---------------------------------------------------
def test_every_clip_ci_has_a_group_ci_with_the_group_count():
    # GCI-01 (0004 decision 3, rule (b)): for every `<name>_ci` that summarize reports in
    # a row, group_cis has `<name>_group_ci` and `<name>_group_ci_skipped`, plus the counts
    t = report_table()
    clip, grp = clip_summary(t), gcis(t, one_clip_per_group(t))
    assert set(grp) == set(clip) == {"price", "time", "overall"}
    for row in clip:
        names = [k[: -len("_ci")] for k in clip[row] if k.endswith("_ci")]
        assert set(names) >= set(CI_NAMES)
        for name in names:
            assert f"{name}_group_ci" in grp[row], (row, name)
            assert f"{name}_group_ci_skipped" in grp[row], (row, name)
        for k in ("n_groups", "n_groups_ctc", "n_groups_decoder", "mean_decoder_delta_group_ci_defined"):
            assert k in grp[row], (row, k)


def test_the_clip_level_summary_is_unchanged_and_holds_no_group_key():
    # GCI-02 (0004 decision 3): the clip bootstrap stays the main CI. summarize keeps its
    # signature (no groups argument needed) and output; computing group CIs does not
    # change it
    params = inspect.signature(m().summarize).parameters
    assert all(p.default is not inspect.Parameter.empty for name, p in params.items()
               if name not in ("results", "eps", "eps_dec"))
    t = report_table()
    before = clip_summary(t, seed=7)
    assert not any("group" in k for row in before.values() for k in row)
    gcis(t, one_clip_per_group(t), seed=7)
    assert clip_summary(t, seed=7) == before


# ---- the exact relation: one clip per group ---------------------------------------------------
@pytest.mark.parametrize("table", sorted(TABLES))
@pytest.mark.parametrize("prefix", ["", "video-"])
def test_one_clip_per_group_gives_the_clip_ci(table, prefix):
    # GCI-03 (0004 decision 3; CBOOT-07 at report level): with every group a single clip,
    # each group CI and its skip count equal the clip CI and its skip count, per format
    # and overall, and n_groups equals n_main_clips
    t = TABLES[table]()
    clip, grp = clip_summary(t), gcis(t, one_clip_per_group(t, prefix))
    for row in clip:
        for name in CI_NAMES:
            assert grp[row][f"{name}_group_ci"] == clip[row][f"{name}_ci"], (row, name)
            assert grp[row][f"{name}_group_ci_skipped"] == clip[row][f"{name}_ci_skipped"], (row, name)
        assert grp[row]["mean_decoder_delta_group_ci_defined"] == clip[row]["mean_decoder_delta_ci_defined"]
        assert grp[row]["n_groups"] == clip[row]["n_main_clips"]


def test_group_ci_is_none_exactly_when_the_clip_ci_is_none():
    # GCI-04: a statistic with nothing to measure in a row has no CI at either level
    # (report_table: 2 decoder-decided spans, so mean ΔDEC is undefined everywhere)
    t = report_table()
    groups = {r.clip_id: "g" + str(int(r.clip_id[1:]) % 3) for r in t}
    clip, grp = clip_summary(t), gcis(t, groups)
    for row in clip:
        for name in CI_NAMES:
            assert (grp[row][f"{name}_group_ci"] is None) == (clip[row][f"{name}_ci"] is None), (row, name)
    assert grp["overall"]["mean_decoder_delta_group_ci"] is None


# ---- group counts next to each CI (rule (b)) -----------------------------------------------------
def count_table():
    """Hand-computed group counts.

    clip video span format scorer   kept?
    a1   V1    s0   price  ctc      yes
    a1   V1    s1   time   ctc      yes
    a2   V1    s0   price  decoder  yes
    b1   V2    s0   price  ctc      yes
    c1   V3    s0   price  ctc      no (latin_adjacent)
    d1   V4    s0   time   ctc      no (single_digit)
    price:   n_groups 2 (V1, V2), ctc 2 (V1 via a1, V2), decoder 1 (V1 via a2)
    time:    n_groups 1 (V1),     ctc 1,                 decoder 0
    overall: n_groups 2,          ctc 2,                 decoder 1   (V3, V4 have no kept span)
    """
    t = [
        R("a1", "s0", -1.0, -0.9), R("a1", "s1", -1.0, -0.9, fmt="time"),
        R("a2", "s0", -1.0, -1.0, leak=True, dec_d=12.0, dec_c=10.0),
        R("b1", "s0", -0.9, -1.0),
        R("c1", "s0", -1.0, -0.9, latin=True),
        R("d1", "s0", -1.0, -0.9, fmt="time", single=True),
    ]
    return t, {"a1": "V1", "a2": "V1", "b1": "V2", "c1": "V3", "d1": "V4"}


@pytest.mark.parametrize(
    ("row", "expected"), [("price", (2, 2, 1)), ("time", (1, 1, 0)), ("overall", (2, 2, 1))]
)
def test_group_counts_per_format(row, expected):
    # GCI-05 (0004 §3 rule (b)): the number of groups next to each group CI
    t, groups = count_table()
    r = gcis(t, groups)[row]
    assert (r["n_groups"], r["n_groups_ctc"], r["n_groups_decoder"]) == expected


# ---- the group CI resamples groups -----------------------------------------------------------------
def test_one_group_gives_a_zero_width_ci_at_the_point_value():
    # GCI-06 (hand-computed): ci_table(10) with every clip in one video. Every resample
    # is the whole table, so each group CI is (value, value). ci_table has CTC Δ 0.05-0.15
    # (> ε: cardinal) and ΔDEC 1-3 (> ε_dec: cardinal), so the combined cardinal win
    # rate is 1.0, mean Δ 0.10 and mean ΔDEC 2.0. (A one-group CI has zero width, which
    # says nothing about video-to-video spread: see open question 1.)
    t = ci_table(10)
    r = gcis(t, {x.clip_id: "only" for x in t})["price"]
    assert r["n_groups"] == 1
    assert r["win_rate_cardinal_group_ci"] == pytest.approx((1.0, 1.0))
    assert r["mean_delta_group_ci"] == pytest.approx((0.10, 0.10))
    assert r["mean_decoder_delta_group_ci"] == pytest.approx((2.0, 2.0))
    assert r["win_rate_cardinal_group_ci_skipped"] == r["mean_delta_group_ci_skipped"] == 0


def clustered_table():
    """6 videos x 5 clips, one CTC span per clip; videos 0-3 all cardinal, 4-5 all digit."""
    t, groups = [], {}
    for v in range(6):
        for k in range(5):
            cid = f"v{v}c{k}"
            t.append(R(cid, "s", -1.0, -0.9) if v < 4 else R(cid, "s", -0.9, -1.0))
            groups[cid] = f"v{v}"
    return t, groups


def test_clustered_outcomes_widen_the_group_ci():
    # GCI-07 (0004 evidence: 16 videos widen [0.817, 0.902] to [0.754, 0.960]): when
    # outcomes are shared within a video, the group CI is wider than the clip CI and
    # both hold the point estimate 2/3
    t, groups = clustered_table()
    clip, grp = clip_summary(t, n=1000)["price"], gcis(t, groups, n=1000)["price"]
    lo_c, hi_c = clip["win_rate_cardinal_ci"]
    lo_g, hi_g = grp["win_rate_cardinal_group_ci"]
    assert clip["win_rate_cardinal"] == pytest.approx(2 / 3)
    assert lo_g <= lo_c <= 2 / 3 <= hi_c <= hi_g
    assert (hi_g - lo_g) > 1.5 * (hi_c - lo_c)
    assert grp["n_groups"] == 6


def test_group_ci_is_reproducible_and_uses_the_fixed_defaults():
    # GCI-08 (0004 decision 3): same seed, same output; defaults are 1,000 and 20261121
    c = mod("constants")
    params = inspect.signature(m().group_cis).parameters
    assert params["n_resamples"].default == c.N_BOOTSTRAP == 1000
    assert params["seed"].default == c.BOOTSTRAP_SEED == 20261121
    t, groups = varied_grouped_table()
    assert gcis(t, groups, seed=3) == gcis(t, groups, seed=3)
    a, b = gcis(t, groups, seed=3)["price"], gcis(t, groups, seed=4)["price"]
    assert a["mean_delta_group_ci"] != b["mean_delta_group_ci"]
    assert m().group_cis(t, groups, EPS, EPS_DEC) == gcis(t, groups, n=1000, seed=20261121)


def varied_grouped_table():
    """30 clips with continuous CTC Δ (seeded), in 10 videos of 3 clips."""
    import numpy as np

    rng = np.random.default_rng(321)
    t = [R(f"c{i}", "s", -1.0, -1.0 + float(rng.normal(0.05, 0.1))) for i in range(30)]
    return t, {f"c{i}": f"v{i // 3}" for i in range(30)}


# ---- 0002 cl. 14 applies to the group CI --------------------------------------------------------
def paired_groups(table):
    """Clips k0, k1 -> g0; k2, k3 -> g1; ... (two clips per group)."""
    return {r.clip_id: f"g{int(r.clip_id[1:]) // 2}" for r in table}


@pytest.mark.parametrize("n_decoder", [1, 5, 9])
def test_mean_decoder_delta_group_ci_is_undefined_below_10_decoder_spans(n_decoder):
    # GCI-09 (0002 cl. 14): fewer than 10 decoder-decided spans -> the mean ΔDEC group CI
    # is None and `_defined` False, as for the clip CI; the CTC group CI is still given
    t = ci_table(n_decoder)
    r = gcis(t, paired_groups(t))["price"]
    assert r["mean_decoder_delta_group_ci"] is None
    assert r["mean_decoder_delta_group_ci_defined"] is False
    assert r["mean_delta_group_ci"] is not None


def test_mean_decoder_delta_group_ci_is_defined_at_10_decoder_spans():
    # GCI-10 (0002 cl. 14): 10 decoder-decided spans in 5 groups is enough. The rule
    # counts spans; no group minimum is applied (open question 1)
    t = ci_table(10)
    r = gcis(t, paired_groups(t))["price"]
    assert r["n_groups_decoder"] == 5
    assert r["mean_decoder_delta_group_ci_defined"] is True
    lo, hi = r["mean_decoder_delta_group_ci"]
    assert 1.0 - 1e-9 <= lo <= hi <= 3.0 + 1e-9
    assert r["mean_decoder_delta_group_ci_skipped"] == 0


def test_ten_decoder_spans_in_one_group_are_defined_and_the_misses_are_skipped():
    # GCI-11 (0002 cl. 14): 20 clips in 10 groups; the 10 decoder-decided spans are all in
    # clip k0 (group g0). Defined (10 spans), though from one group; a resample without
    # g0 has no ΔDEC and is skipped and counted; the CI comes from the rest (2.0, 2.0)
    t = evm46_table()
    r = gcis(t, paired_groups(t))["price"]
    assert r["n_groups"] == 10 and r["n_groups_decoder"] == 1
    assert r["mean_decoder_delta_group_ci_defined"] is True
    assert 0 < r["mean_decoder_delta_group_ci_skipped"] < N
    assert r["mean_decoder_delta_group_ci"] == pytest.approx((2.0, 2.0))
    assert r["mean_delta_group_ci_skipped"] == 0


def test_a_latin_adjacent_decoder_span_does_not_count_toward_the_10():
    # GCI-12 (0002 cl. 2, 14): 9 kept decoder-decided spans plus a latin_adjacent one
    t = ci_table(9) + [R("k9", "b", -1.0, -1.0, leak=True, latin=True, dec_d=12.0, dec_c=10.0)]
    r = gcis(t, paired_groups(t))["price"]
    assert r["mean_decoder_delta_group_ci"] is None
    assert r["mean_decoder_delta_group_ci_defined"] is False


# ---- errors --------------------------------------------------------------------------------------
def test_group_cis_refuses_missing_groups_mixed_datasets_and_empty_input():
    # GCI-13 (0001 §8: never pooled): a scored clip without a group, two datasets, no rows
    t = report_table()
    groups = one_clip_per_group(t)
    groups.pop("c3")
    with pytest.raises(ValueError):
        gcis(t, groups)
    mixed = t + [R("t1", "s1", -1.0, -0.8, dataset="tvspeech", label="cardinal")]
    with pytest.raises(ValueError):
        gcis(mixed, one_clip_per_group(mixed))
    with pytest.raises(ValueError):
        gcis([], {})


def test_exported():
    # GCI-14: public name
    assert "group_cis" in m().__all__
