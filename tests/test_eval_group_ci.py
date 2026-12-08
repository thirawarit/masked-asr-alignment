"""Group-level CIs in the report table, 0004 decision 3, §3 rules (b)-(c) and §5 (owner: evaluation-analyst).

0004 decision 3 (amends 0001 §8): the clip-level bootstrap stays the main CI.
Every rate and mean that has a CI also gets a second one from a cluster
bootstrap over source groups, with the same 1,000 resamples and seed 20261121.
Rule (b): the number of groups is reported next to each group CI.

0004 §5.1 (user: "Undefined below 10 (Recommended)"):
- a group CI is undefined (None) when its row has fewer than 10 groups;
- a decoder group CI needs at least 10 decoder-decided spans (0002 cl. 14) **and**
  at least 10 groups containing such spans;
- the group counts are always reported.
0002 cl. 14 also applies: resamples with no value are skipped and counted.

Which count gates the mean Δ group CI: the lead's text says "its row" (`n_groups`).
Groups that hold only decoder-decided spans would make `n_groups_ctc` smaller.
These tests use tables where `n_groups >= 10` exactly when `n_groups_ctc >= 10`,
so they hold under either reading.

Proposed interface (docs/quality/catalog.md; a proposal for research-lead):
    masked_asr_alignment.eval.metrics.MIN_GROUPS_FOR_CI = 10
    masked_asr_alignment.eval.metrics.group_cis(
        results, groups: Mapping[str, str], eps, eps_dec,
        n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED) -> dict[str, dict]
- the same keys as `summarize` (each format present, plus "overall"), each row
  resampled over that row's own spans, as `summarize` does for the clip CI;
- per row, for every `<name>_ci` that `summarize` reports: `<name>_group_ci`,
  `<name>_group_ci_skipped` and `<name>_group_ci_defined` (True exactly when the
  group CI is not None);
- the group counts, always given: `n_groups` (groups with a kept span: the
  clusters resampled), `n_groups_ctc` and `n_groups_decoder` (groups with a
  kept CTC- or decoder-decided span);
- `summarize` is unchanged and holds no group key; the clip CI is the main CI.
"""

from __future__ import annotations

import dataclasses
import inspect

import numpy as np
import pytest

from _helpers import mod
from test_eval_metrics import CI_PAIRS, EPS, EPS_DEC, R, ci_table, report_table

N = 200
CI_NAMES = ("win_rate_cardinal", "mean_delta", "mean_decoder_delta")


def m():
    return mod("eval.metrics")


def gcis(table, groups, seed=0, n=N):
    return m().group_cis(table, groups, EPS, EPS_DEC, n_resamples=n, seed=seed)


def clip_summary(table, seed=0, n=N):
    return m().summarize(table, EPS, EPS_DEC, n_resamples=n, seed=seed)


def own_groups(table, prefix=""):
    """Every clip is its own group."""
    return {r.clip_id: prefix + r.clip_id for r in table}


def copies(table, k):
    """`k` copies of a table, clip ids suffixed, so every copy is new clips."""
    return [dataclasses.replace(r, clip_id=f"{r.clip_id}x{i}") for i in range(k) for r in table]


def report4():
    """report_table x 4. Kept clips: price c1-c3 (x4 = 12, all with a CTC span), time
    c6 (CTC) and c7 (decoder only) (x4 = 8 groups); overall 20 groups, 16 with a CTC
    span; 8 decoder-decided spans (< 10)."""
    return copies(report_table(), 4)


def evm46_table():
    """EVM-46: 20 clips with a CTC span; clip k0 also has 10 decoder-decided spans."""
    t = [R(f"k{i}", "a", -1.0, -0.9) for i in range(20)]
    t += [R("k0", f"b{j}", -1.0, -1.0, leak=True, dec_d=12.0, dec_c=10.0) for j in range(10)]
    return t


def ctc_only(n, start=100):
    """`n` extra clips with one CTC-decided span each (Δ spread 0.05-0.15)."""
    return [R(f"k{start + i}", "a", -1.0, -1.0 + CI_PAIRS[i % 5][0]) for i in range(n)]


TABLES = {"report4": report4, "ci10": lambda: ci_table(10), "evm46": evm46_table}


def _gate(row, name):
    """The group count that gates `name` (§5.1)."""
    return row["n_groups_decoder"] if name == "mean_decoder_delta" else row["n_groups"]


# ---- keys: every clip CI gets a group CI ---------------------------------------------------
def test_every_clip_ci_has_a_group_ci_with_its_flag_and_the_group_counts():
    # GCI-01 (0004 decision 3, rule (b), §5.1): for every `<name>_ci` that summarize
    # reports in a row, group_cis has `<name>_group_ci`, `_skipped` and `_defined`, plus
    # the three group counts
    t = report4()
    clip, grp = clip_summary(t), gcis(t, own_groups(t))
    assert set(grp) == set(clip) == {"price", "time", "overall"}
    for row in clip:
        names = [k[: -len("_ci")] for k in clip[row] if k.endswith("_ci")]
        assert set(names) >= set(CI_NAMES)
        for name in names:
            for suffix in ("_group_ci", "_group_ci_skipped", "_group_ci_defined"):
                assert f"{name}{suffix}" in grp[row], (row, name, suffix)
        for k in ("n_groups", "n_groups_ctc", "n_groups_decoder"):
            assert isinstance(grp[row][k], int), (row, k)


def test_the_clip_level_summary_is_unchanged_and_holds_no_group_key():
    # GCI-02 (0004 decision 3, §5.2): the clip bootstrap stays the main CI. summarize
    # keeps its signature (no groups argument needed) and output; computing group CIs
    # does not change it
    params = inspect.signature(m().summarize).parameters
    assert all(p.default is not inspect.Parameter.empty for name, p in params.items()
               if name not in ("results", "eps", "eps_dec"))
    t = report4()
    before = clip_summary(t, seed=7)
    assert not any("group" in k for row in before.values() for k in row)
    gcis(t, own_groups(t), seed=7)
    assert clip_summary(t, seed=7) == before


def test_min_groups_constant():
    # GCI-15 (0004 §5.1): the cut-off is 10, the same number as cl. 14
    assert m().MIN_GROUPS_FOR_CI == 10 == m().MIN_DECODER_SPANS_FOR_CI


# ---- the exact relation: one clip per group ---------------------------------------------------
@pytest.mark.parametrize("table", sorted(TABLES))
@pytest.mark.parametrize("prefix", ["", "video-"])
def test_one_clip_per_group_gives_the_clip_ci_where_defined(table, prefix):
    # GCI-03 (0004 decision 3, §5.1; CBOOT-07 at report level): with every group a single
    # clip, n_groups == n_main_clips; where the row has >= 10 groups (decoder: >= 10
    # decoder groups and a defined clip CI) each group CI and its skip count equal the
    # clip ones; elsewhere the group CI is None, `_defined` False and skipped 0
    t = TABLES[table]()
    clip, grp = clip_summary(t), gcis(t, own_groups(t, prefix))
    n_defined = 0
    for row in clip:
        g = grp[row]
        assert g["n_groups"] == clip[row]["n_main_clips"]
        assert (g["n_groups"] >= 10) == (g["n_groups_ctc"] >= 10), "table must not depend on the reading"
        for name in CI_NAMES:
            ok = _gate(g, name) >= 10 and clip[row][f"{name}_ci"] is not None
            if ok:
                n_defined += 1
                assert g[f"{name}_group_ci"] == clip[row][f"{name}_ci"], (row, name)
                assert g[f"{name}_group_ci_skipped"] == clip[row][f"{name}_ci_skipped"], (row, name)
            else:
                assert g[f"{name}_group_ci"] is None, (row, name)
                assert g[f"{name}_group_ci_skipped"] == 0, (row, name)
            assert g[f"{name}_group_ci_defined"] is ok, (row, name)
    assert n_defined > 0


def test_a_group_ci_is_none_whenever_the_clip_ci_is_none():
    # GCI-04: a statistic with nothing to measure in a row has no CI at either level.
    # report4 has 8 decoder-decided spans, so mean ΔDEC is undefined everywhere
    t = report4()
    clip, grp = clip_summary(t), gcis(t, own_groups(t))
    for row in clip:
        for name in CI_NAMES:
            if clip[row][f"{name}_ci"] is None:
                assert grp[row][f"{name}_group_ci"] is None, (row, name)
    assert grp["overall"]["mean_decoder_delta_group_ci"] is None
    assert grp["overall"]["mean_decoder_delta_group_ci_defined"] is False


def test_defined_flag_matches_the_ci():
    # GCI-16 (§5.1): `<name>_group_ci_defined` is True exactly when the group CI is given
    for make in TABLES.values():
        t = make()
        for row in gcis(t, own_groups(t)).values():
            for name in CI_NAMES:
                assert row[f"{name}_group_ci_defined"] is (row[f"{name}_group_ci"] is not None)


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
def test_group_counts_per_format_are_always_shown(row, expected):
    # GCI-05 (0004 §3 rule (b), §5.1): the counts are reported even though every group CI
    # in these rows is undefined (fewer than 10 groups)
    t, groups = count_table()
    r = gcis(t, groups)[row]
    assert (r["n_groups"], r["n_groups_ctc"], r["n_groups_decoder"]) == expected
    for name in CI_NAMES:
        assert r[f"{name}_group_ci"] is None and r[f"{name}_group_ci_defined"] is False


# ---- the cut-off: fewer than 10 groups is undefined (§5.1) --------------------------------------
def grouped_ctc_table(n_groups):
    """`n_groups` videos x 2 clips, one CTC span each, Δ seeded and continuous."""
    rng = np.random.default_rng(99)
    t, groups = [], {}
    for v in range(n_groups):
        for k in range(2):
            cid = f"v{v}c{k}"
            t.append(R(cid, "s", -1.0, -1.0 + float(rng.normal(0.05, 0.1))))
            groups[cid] = f"v{v}"
    return t, groups


@pytest.mark.parametrize(("n_groups", "defined"), [(1, False), (9, False), (10, True), (11, True)])
def test_win_rate_and_mean_delta_group_cis_need_10_groups(n_groups, defined):
    # GCI-17 (0004 §5.1): 9 groups -> undefined, 10 groups -> defined; the count is shown;
    # the clip CI (2 x n_groups clips) is given either way
    t, groups = grouped_ctc_table(n_groups)
    r = gcis(t, groups)["price"]
    clip = clip_summary(t)["price"]
    assert r["n_groups"] == r["n_groups_ctc"] == n_groups
    for name in ("win_rate_cardinal", "mean_delta"):
        assert r[f"{name}_group_ci_defined"] is defined, name
        assert (r[f"{name}_group_ci"] is not None) is defined, name
        assert clip[f"{name}_ci"] is not None


# ---- the group CI resamples groups -----------------------------------------------------------------
def identical_groups_table(n_groups=10):
    """`n_groups` videos, each holding the 5 ci_table pairs (5 clips with a CTC and a
    decoder-decided span). Every video is the same, so every resample is too."""
    t, groups = [], {}
    for v in range(n_groups):
        for k, (dlt, ddec) in enumerate(CI_PAIRS):
            cid = f"v{v}c{k}"
            t.append(R(cid, "a", -1.0, -1.0 + dlt))
            t.append(R(cid, "b", -1.0, -1.0, leak=True, dec_d=10.0 + ddec, dec_c=10.0))
            groups[cid] = f"v{v}"
    return t, groups


def test_identical_groups_give_a_zero_width_ci_at_the_point_value():
    # GCI-06 (hand-computed): 10 identical videos. Every resample has the same spans, so
    # each group CI is (value, value). CTC Δ 0.05-0.15 (> ε: cardinal) and ΔDEC 1-3
    # (> ε_dec: cardinal): win rate 1.0, mean Δ 0.10, mean ΔDEC 2.0
    t, groups = identical_groups_table()
    r = gcis(t, groups)["price"]
    assert (r["n_groups"], r["n_groups_ctc"], r["n_groups_decoder"]) == (10, 10, 10)
    assert r["win_rate_cardinal_group_ci"] == pytest.approx((1.0, 1.0))
    assert r["mean_delta_group_ci"] == pytest.approx((0.10, 0.10))
    assert r["mean_decoder_delta_group_ci"] == pytest.approx((2.0, 2.0))
    assert r["win_rate_cardinal_group_ci_skipped"] == r["mean_delta_group_ci_skipped"] == 0
    assert r["mean_decoder_delta_group_ci_skipped"] == 0


def test_one_group_is_undefined_but_counted():
    # GCI-18 (0004 §5.1): the whole table in one video. Before §5 this gave a zero-width
    # CI; now every group CI is undefined, n_groups 1 is shown, the clip CIs stand
    t = ci_table(10)
    r = gcis(t, {x.clip_id: "only" for x in t})["price"]
    assert (r["n_groups"], r["n_groups_ctc"], r["n_groups_decoder"]) == (1, 1, 1)
    for name in CI_NAMES:
        assert r[f"{name}_group_ci"] is None and r[f"{name}_group_ci_defined"] is False
    clip = clip_summary(t)["price"]
    assert all(clip[f"{name}_ci"] is not None for name in CI_NAMES)


def clustered_table():
    """10 videos x 5 clips, one CTC span per clip; videos 0-6 all cardinal, 7-9 all digit."""
    t, groups = [], {}
    for v in range(10):
        for k in range(5):
            cid = f"v{v}c{k}"
            t.append(R(cid, "s", -1.0, -0.9) if v < 7 else R(cid, "s", -0.9, -1.0))
            groups[cid] = f"v{v}"
    return t, groups


def test_clustered_outcomes_widen_the_group_ci():
    # GCI-07 (0004 evidence: 16 videos widen [0.817, 0.902] to [0.754, 0.960]): when
    # outcomes are shared within a video, the group CI holds the clip CI, is clearly
    # wider, and both hold the point estimate 0.7
    t, groups = clustered_table()
    clip, grp = clip_summary(t, n=1000)["price"], gcis(t, groups, n=1000)["price"]
    lo_c, hi_c = clip["win_rate_cardinal_ci"]
    lo_g, hi_g = grp["win_rate_cardinal_group_ci"]
    assert clip["win_rate_cardinal"] == pytest.approx(0.7)
    assert lo_g <= lo_c <= 0.7 <= hi_c <= hi_g
    assert (hi_g - lo_g) > 1.5 * (hi_c - lo_c)
    assert grp["n_groups"] == 10


def varied_grouped_table():
    """30 clips with continuous CTC Δ (seeded), in 10 videos of 3 clips."""
    rng = np.random.default_rng(321)
    t = [R(f"c{i}", "s", -1.0, -1.0 + float(rng.normal(0.05, 0.1))) for i in range(30)]
    return t, {f"c{i}": f"v{i // 3}" for i in range(30)}


def test_group_ci_is_reproducible_and_uses_the_fixed_defaults():
    # GCI-08 (0004 decision 3): same seed, same output; another seed differs; defaults
    # are 1,000 and 20261121
    c = mod("constants")
    params = inspect.signature(m().group_cis).parameters
    assert params["n_resamples"].default == c.N_BOOTSTRAP == 1000
    assert params["seed"].default == c.BOOTSTRAP_SEED == 20261121
    t, groups = varied_grouped_table()
    assert gcis(t, groups, seed=3) == gcis(t, groups, seed=3)
    a, b = gcis(t, groups, seed=3)["price"], gcis(t, groups, seed=4)["price"]
    assert a["mean_delta_group_ci"] is not None
    assert a["mean_delta_group_ci"] != b["mean_delta_group_ci"]
    assert m().group_cis(t, groups, EPS, EPS_DEC) == gcis(t, groups, n=1000, seed=20261121)


# ---- the decoder group CI: >= 10 decoder-decided spans and >= 10 groups with them --------------
@pytest.mark.parametrize("n_decoder", [1, 5, 9])
def test_mean_decoder_delta_group_ci_is_undefined_below_10_decoder_spans(n_decoder):
    # GCI-09 (0002 cl. 14): fewer than 10 decoder-decided spans -> undefined, though every
    # one sits in its own group; padded to 12 groups, so the CTC group CI is given
    t = ci_table(n_decoder) + ctc_only(12 - n_decoder)
    r = gcis(t, own_groups(t))["price"]
    assert r["n_groups"] == 12 and r["n_groups_decoder"] == n_decoder
    assert r["mean_decoder_delta_group_ci"] is None
    assert r["mean_decoder_delta_group_ci_defined"] is False
    assert r["mean_delta_group_ci_defined"] is True


def test_mean_decoder_delta_group_ci_is_defined_with_10_spans_in_10_groups():
    # GCI-10 (cl. 14, §5.1): 10 decoder-decided spans, each in its own group -> defined,
    # inside [1, 3], none skipped
    t = ci_table(10)
    r = gcis(t, own_groups(t))["price"]
    assert r["n_groups_decoder"] == 10
    assert r["mean_decoder_delta_group_ci_defined"] is True
    lo, hi = r["mean_decoder_delta_group_ci"]
    assert 1.0 - 1e-9 <= lo <= hi <= 3.0 + 1e-9
    assert r["mean_decoder_delta_group_ci_skipped"] == 0


def test_ten_decoder_spans_in_fewer_than_10_groups_are_undefined():
    # GCI-19 (§5.1, both conditions): ci_table(10) in 5 pairs of clips (10 decoder spans,
    # 5 decoder groups) plus 10 CTC-only clips in their own groups. The row has 15 groups,
    # so the win-rate and mean Δ group CIs are given; the decoder group CI is not
    t = ci_table(10)
    groups = {r.clip_id: f"g{int(r.clip_id[1:]) // 2}" for r in t}
    extra = ctc_only(10)
    t += extra
    groups |= own_groups(extra)
    r = gcis(t, groups)["price"]
    assert (r["n_groups"], r["n_groups_ctc"], r["n_groups_decoder"]) == (15, 15, 5)
    assert clip_summary(t)["price"]["mean_decoder_delta_ci_defined"] is True  # clip level: 10 spans
    assert r["mean_decoder_delta_group_ci"] is None
    assert r["mean_decoder_delta_group_ci_defined"] is False
    assert r["win_rate_cardinal_group_ci_defined"] is True
    assert r["mean_delta_group_ci_defined"] is True


def test_ten_decoder_spans_in_one_group_are_undefined_and_nothing_is_skipped():
    # GCI-11 (cl. 14, §5.1): 20 clips in 10 groups; the 10 decoder-decided spans are all in
    # clip k0 (group g0). The clip CI is defined (EVM-46), the group CI is not (1 decoder
    # group); the win-rate and mean Δ group CIs are given (10 groups), skipping nothing
    t = evm46_table()
    groups = {r.clip_id: f"g{int(r.clip_id[1:]) // 2}" for r in t}
    r = gcis(t, groups)["price"]
    assert (r["n_groups"], r["n_groups_decoder"]) == (10, 1)
    assert r["mean_decoder_delta_group_ci"] is None
    assert r["mean_decoder_delta_group_ci_defined"] is False
    assert r["mean_decoder_delta_group_ci_skipped"] == 0
    assert r["mean_delta_group_ci_defined"] is True and r["mean_delta_group_ci_skipped"] == 0


def test_a_latin_adjacent_decoder_span_counts_toward_neither_10():
    # GCI-12 (0002 cl. 2, 14; §5.1): (a) 9 kept decoder spans plus a latin_adjacent one ->
    # below 10 spans; (b) 10 kept decoder spans in 9 groups plus a latin_adjacent decoder
    # span in a 10th group -> 9 decoder groups. Both undefined; 12 groups in the row
    a = ci_table(9) + [R("k9", "b", -1.0, -1.0, leak=True, latin=True, dec_d=12.0, dec_c=10.0)]
    a += [R("k9", "a", -1.0, -0.9)] + ctc_only(2)
    b = ci_table(9) + [R("k0", "b2", -1.0, -1.0, leak=True, dec_d=12.0, dec_c=10.0)]
    b += [R("k9", "a", -1.0, -0.9), R("k9", "b", -1.0, -1.0, leak=True, latin=True, dec_d=12.0, dec_c=10.0)]
    b += ctc_only(2)
    for t, n_dec_groups in ((a, 9), (b, 9)):
        r = gcis(t, own_groups(t))["price"]
        assert r["n_groups"] == 12 and r["n_groups_decoder"] == n_dec_groups
        assert r["mean_decoder_delta_group_ci"] is None
        assert r["mean_decoder_delta_group_ci_defined"] is False
    assert clip_summary(b)["price"]["mean_decoder_delta_ci_defined"] is True  # 10 kept spans


# ---- errors --------------------------------------------------------------------------------------
def test_group_cis_refuses_missing_groups_mixed_datasets_and_empty_input():
    # GCI-13 (0001 §8: never pooled): a scored clip without a group, two datasets, no rows
    t = report_table()
    groups = own_groups(t)
    groups.pop("c3")
    with pytest.raises(ValueError):
        gcis(t, groups)
    mixed = t + [R("t1", "s1", -1.0, -0.8, dataset="tvspeech", label="cardinal")]
    with pytest.raises(ValueError):
        gcis(mixed, own_groups(mixed))
    with pytest.raises(ValueError):
        gcis([], {})


def test_exported():
    # GCI-14: public names
    assert {"group_cis", "MIN_GROUPS_FOR_CI"} <= set(m().__all__)
