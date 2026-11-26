# Phase B report: `evaluation-analyst/group-ci-build` (0004 decision 3)

- Reviewer: qa-reviewer
- Date: 2026-11-26
- Branch under review: `evaluation-analyst/group-ci-build` at 707feb9. It has 2 commits (06f1832, 707feb9) on top of main 5eb866d, which is also the merge base.
- qa branch: `qa-reviewer/phase-b-group-ci-build`. It adds `tests/test_eval_group_ci_lead_decisions.py` (RGRP-19 … 23) and updates `docs/quality/catalog.md`.
- Specs:
  - 0004 decision 3, §3 rules (a)–(c), §5.1 and §5.2;
  - 0002 cl. 8 and cl. 14;
  - 0001 §8 and §9;
  - the 0004 interface section of the catalog;
  - the lead decisions on the builder's five declared deviations (2026-11-26).
- Round: 1 for this build. No failure repeats an earlier round, because there are no failures.

## Verdict: **pass with notes**

There are no blocking findings. All 610 items pass on the merged code, except one item that the test environment skips. Every claim the builder made was reproduced. Every hard safety check passes.

## Method
1. **Builder's worktree.** I ran the suite in the builder's worktree with `uv --directory <builder-worktree> run --frozen pytest`, with and without `MASKED_ASR_RUN_MODEL=1`. `MASKED_ASR_DATA_DIR` and `MASKED_ASR_MODELS_DIR` pointed at the main checkout's `data/` and `models/`.
   - The worktree is at 707feb9 and is clean: the re-summary that the code wrote recorded `git_dirty: false`.
2. **Merged temporary checkout.** In the qa scratchpad I extracted 707feb9 with `git archive` and copied in the qa branch's `tests/`. The two branches touch disjoint paths (`src/…/eval/` and `tests/`, `docs/quality/`), so this tree is exactly what a merge would give. Nothing was committed there, and no git worktree was created.
3. **`summarize` unchanged.** I ran `metrics.summarize` on the recorded TVSpeech scores (470 results) with the base code (5eb866d) and with the branch code. I compared these inputs: the full table at 1,000 resamples, every single-format sub-table, the first 50 rows, and the empty-input error. The two JSON dumps are byte-identical.
4. **Re-summary.** I re-ran `resummarize` read-only on `data/runs/20261125-tvspeech-full-b69f3be` into the scratchpad, and compared the result with the builder's `data/results/20261126-tvspeech-full-b69f3be-group-ci-707feb9/resummary.json`.
5. **Run folder untouched.** I took the sha256 and mtime of every file in the run folder and of `data/interim/manifests/tvspeech.jsonl`, before and after all of the above.
6. **Mutation check of the new tests.** On a scratch copy of 707feb9 I reversed lead decisions 2 and 4, then restored the copy and checked it matched the builder's sources.

## Scope of the diff

| Check | Result |
|---|---|
| `git diff 5eb866d..707feb9 --stat` | 6 files, +482 / −21, all under `src/masked_asr_alignment/eval/`: `__init__.py`, `bootstrap.py`, `groups.py` (new), `metrics.py`, `resummarize.py` (new), `run.py` |
| `git diff 5eb866d..707feb9 -- tests/` | **empty** (no builder change to tests) |
| Attribution lines | none in either commit message (no `Co-Authored-By`, no "Generated with"), and none in the diff |
| Merge base | 5eb866d, as stated |

## Test results

| Run | Items | Pass | Fail | Skip | Note |
|---|---|---|---|---|---|
| Builder worktree, main suite, model off | 601 | 582 | 0 | 19 | matches the builder's claim |
| Builder worktree, main suite, `MASKED_ASR_RUN_MODEL=1` | 601 | 601 | 0 | 0 | matches the builder's claim |
| **Merged checkout (qa branch tests + 707feb9), model off** | **610** | **590** | **0** | **20** | 19 model skips, plus RUND-09 (see below) |
| **Merged checkout, `MASKED_ASR_RUN_MODEL=1`** | **610** | **609** | **0** | **1** | RUND-09 (see below) |

- **RUND-09** (`test_run_manifest_git_commit_is_the_code_commit`) skips in the merged tree for one reason: a `git archive` extract is not a git checkout. I ran it against the builder's package in its git worktree, together with the new qa tests, and all 10 items passed. On a real merge, the counts are therefore 591 pass / 19 skip with the model off and 610 pass with it on.
- **Per file, for 0004.** Every item passes, including the `data` items (GRP-10, GRP-11, RGRP-14):

  | File | IDs | Items |
  |---|---|---|
  | `test_eval_groups.py` | GRP-01 … 12 | 30 |
  | `test_eval_cluster_bootstrap.py` | CBOOT-01 … 12 | 13 |
  | `test_eval_group_ci.py` | GCI-01 … 19 | 31 |
  | `test_eval_run_groups.py` | RGRP-01 … 18 | 18 |
  | `test_eval_group_ci_lead_decisions.py` | RGRP-19 … 23 | 9 |
  | **Total** | | **101** |

- **Earlier suites.** All items outside 0004 pass, so there are no regressions.

## The builder's claims, verified

| Claim | Result |
|---|---|
| 601 pass with the model; 582 pass / 19 skip without | **Confirmed** (table above) |
| RGRP-14 gives [0.754, 0.960] with 16 groups | **Confirmed.** Overall win-rate group CI [0.75372, 0.95958], `n_groups` 16, defined. The clip CI is [0.81669, 0.90157], equal to the recorded one. `n_main` is 463. |
| Only `src/masked_asr_alignment/eval/` is touched | **Confirmed** |
| Read-only re-summary written to `data/results/20261126-tvspeech-full-b69f3be-group-ci-707feb9/resummary.json` | **Confirmed.** My re-run gives a document equal to that file in every key, including `git_commit` 707feb9, `git_dirty` false, `manifest_sha256` 49fedfd8… (equal to the recorded run manifest) and `run_git_commit` b69f3be. Every recomputed clip-level value equals the recorded `summary.json` (apart from the `n_single_digit` fields, which are not recomputed there). |

## Spec review

### Gating (§5.1, §5.2): correct
`metrics.py:609-617`:
- The win rate is gated on `n_groups`.
- Mean Δ is gated on `n_groups_ctc`.
- Mean ΔDEC is gated on `len(dec_rows) >= MIN_DECODER_SPANS_FOR_CI` **and** `n_groups_decoder >= MIN_GROUPS_FOR_CI`.

All three counts are taken over kept spans, so a group holding only latin_adjacent or single-digit spans is not counted (GCI-05, GCI-12). The counts are always reported. An undefined CI gives `None`, skipped 0 and `_defined` False. On the recorded TVSpeech run, per row:

| Row | n_groups / ctc / decoder | Win-rate group CI | Mean Δ group CI | Mean ΔDEC group CI |
|---|---|---|---|---|
| price | 4 / 3 / 1 | undefined | undefined | undefined |
| time | 3 / 2 / 2 | undefined | undefined | undefined |
| date | 10 / 6 / 9 | [0.281, 0.842] | undefined (6 CTC groups) | undefined (9 decoder groups, although there are 41 decoder spans) |
| plain | 16 / 13 / 16 | [0.881, 0.974] | [3.250, 4.739] | [13.545, 23.771] |
| overall | 16 / 14 / 16 | [0.754, 0.960] | [2.712, 4.502] | [9.723, 21.773] |

### Cluster bootstrap: correct
- `bootstrap.py:55-84`: groups are taken in first-appearance order, and the bootstrap uses the same `_resample_indices` draws as the clip bootstrap. So singletons reproduce the clip bootstrap exactly (CBOOT-07, CBOOT-08).
- Single-clip groups stay their own clusters (CBOOT-05).
- A clip with no group raises.
- The defaults are 1,000 resamples and seed 20261121.

### Group keys: correct
- TVSpeech: `groups.py:47-53` checks the id against the pattern, then splits with `rsplit("_", 2)[0]`.
- FLEURS: the `fleurs_sentence_id`, with `ValueError` when it is `None` or `""`.
- No key, and no group CI, for any other dataset (the `tts_kanya` run gives `None`/`None`).
- No manifest field is added (GRP-08, RGRP-06). See N3 for the meaning of `\d`.

### Run files: correct
- `summary.json` gets `grouping_key` and a separate `group_ci` section. The `summary` table is unchanged (RGRP-05, and the byte-identical `summarize` dump above).
- `RunOutcome.group_ci` is set.
- The run manifest's constants include `MIN_GROUPS_FOR_CI = 10`.

### `resummarize` is read-only on the run folder: confirmed
- **Reads.** It reads only `summary.json`, `run_manifest.json`, `scores.jsonl` and the manifest.
- **Writes.** It writes only `out` and its `out.tmp` sibling, followed by an atomic replace.
- **No model.** It loads no model (RGRP-07 replaces every model, audio and decoder function with a failing stub).
- **Refusals.** It refuses:
  - another dataset;
  - a manifest that lacks a scored clip;
  - a changed manifest sha256;
  - a run with no recorded sha256 (lead decision 2);
  - an existing `out` without `overwrite`.
- **Files unchanged.** After every run in this review, all four files of `data/runs/20261125-tvspeech-full-b69f3be/` and the TVSpeech manifest have the same sha256 and the same mtime as before (Nov 25 23:16:36). See N1 for an `out` path inside the run folder.

### Hard safety checks

| Check | Result | Evidence |
|---|---|---|
| No `trust_remote_code` | OK | `git grep` over `src/` at 707feb9 is empty; LIM tests pass |
| No downloads or network calls | OK | `git grep` for `snapshot_download`, `hf_hub_download` and `load_dataset(` is empty. The diff adds no network, HTTP or socket code. The only subprocess is the existing `git rev-parse` / `git status` in `run._git_state`. The offline socket guard is active in every test. |
| Nothing under `data/runs` modified | OK | sha256 and mtime unchanged (above). The builder wrote its re-summary under `data/results/`. |
| No pickle | OK | unchanged; LIM tests pass |

## The lead decisions on the declared deviations

1. **Extra provenance keys (accepted).** Pinned by RGRP-19:
   - the proposed keys and the seven provenance keys are all present;
   - `manifest_sha256` is the file's sha256 and equals `run_manifest.json`'s record;
   - `run_git_commit` is `summary.json`'s `git_commit`;
   - both cut-offs are 10.
2. **No recorded manifest sha256 is refused (accepted).** Pinned by RGRP-20 (×4): the `sha256` key removed, `sha256` null, the dataset entry removed, and `data_manifests` removed. Each gives `ValueError`, with no `out` or `out.tmp` written and the run folder unchanged. A mutant that skips the check fails all 4.
3. **"The group CI is None whenever the clip CI is" (review requested).** It is built by giving `_group_boot` (`metrics.py:574-583`) the same pre-check as `_boot` (`metrics.py:428-437`). Both run on the same kept rows, and the cl. 14 span count is in both gates.
   - So the property holds structurally, except in one edge case: every clip resample has no value (`percentile_ci` → `None`) while some group resample has one.
   - **Judgement: this does not matter in practice.** A defined group CI needs at least 10 groups holding the relevant spans, and therefore at least 10 clips holding them. A clip resample of n clips misses all k ≥ 10 such clips with probability at most (1 − k/n)^n ≤ e⁻¹⁰. All 1,000 resamples missing them has probability at most e⁻¹⁰⁰⁰⁰.
   - Also, with a fixed seed the outcome is deterministic per table, and GCI-04 checks the property on the test tables.
   - No test or code change is needed. (N4 records this for the lead.)
4. **Group keys from the whole manifest (accepted).** Pinned by RGRP-21 (×2) and RGRP-22, with RGRP-23 as a control. A bad TVSpeech id, or a FLEURS clip without a sentence id, that is not selected still stops the run. This holds with `clip_ids=[good id]` and with `limit=1`. The `ValueError` comes before `load_model_a` is called, and no run folder is created.
   - The controls show that the same selection runs on a clean manifest.
   - A mutant that derives the keys after the selection fails all 3 items.
5. **Date win-rate group CI at exactly 10 groups.** It is defined, at [0.281, 0.842], with `n_groups` 10, as §5.1 defines it. In the same row, mean Δ (6 CTC groups) and mean ΔDEC (9 decoder groups, although there are 41 decoder spans) are undefined. This is a reporting note only (N5).

## Findings

### Blocking
None.

### Non-blocking

**N1: `out` inside the run folder is not refused.**
- Where: `resummarize.py:73`, `resummarize.py:132-136`.
- `resummarize` writes wherever `out` points, including `run_dir/…`. In that case the run folder would change, against "changes nothing in `run_dir`" (0004 consequences, step 4). The builder's own output went to `data/results/`, so no harm was done.
- Suggestion: raise `ValueError` when `out.resolve()` is inside `run_dir.resolve()`. If the lead wants this, qa will add a test (Q1).

**N2: settings are taken from `summary.json` only.**
- Where: `resummarize.py:79-80`.
- eps, eps_dec, n_resamples and seed are read from `summary.json`, and not cross-checked against `run_manifest.json` (`eps`, `eps_dec`, `n_resamples`, `bootstrap_seed`). For the recorded run the two agree (0.02, 0.5, 1000, 20261121).
- Low risk. A mismatch check would match the sha256 refusal in spirit.

**N3: `\d` in the TVSpeech id pattern matches any Unicode digit.**
- Where: `groups.py:36`.
- `tvspeech_video_id("vid_๑๒_๓")` and `tvspeech_video_id("vid_١٢_٣")` both return `"vid"` instead of raising.
- The regex is the one quoted in §5.2, and all 570 real ids are ASCII (GRP-10), so nothing is affected today. If the offsets are meant to be ASCII milliseconds, `re.ASCII` would make that exact (Q2).

**N4: deviation 3.** Reviewed above. The one case where the clip CI and the group CI could differ in definedness has probability at most e⁻¹⁰⁰⁰⁰ once a group CI passes its gate. No action.

**N5: reporting notes for the TVSpeech re-report.**
- The date row's win-rate group CI is defined at the cut-off (10 groups). It is wide, [0.281, 0.842], against the clip CI [0.295, 0.565], and its group count should be printed next to it (§3 rule (b), §5.1).
- Price and time have no group CIs (4 and 3 groups).
- Date's mean ΔDEC group CI is undefined: it has 41 decoder spans, but only 9 decoder groups.

**N6: `resummarize` imports a private helper from `eval.run`.**
- Where: `resummarize.py:68`, `from masked_asr_alignment.eval.run import _git_state`.
- This is a cross-module import of a private helper. `eval.run` imports no model at module level, so it works and stays model-free. A shared provenance helper would be cleaner. Cosmetic.

## Tests added on the qa branch
`tests/test_eval_group_ci_lead_decisions.py`, 9 items, all `active`:

| ID | Items | Lead decision |
|---|---|---|
| RGRP-19 | 1 | 1 |
| RGRP-20 | 4 | 2 |
| RGRP-21 | 2 | 4 |
| RGRP-22 | 1 | 4 |
| RGRP-23 | 1 | 4 (control) |

No existing test was changed or loosened. The catalog now lists 610 items in 28 files.

## Open questions for research-lead
1. **N1.** Should `resummarize` refuse an `out` path inside `run_dir`? If yes, qa adds a test.
2. **N3.** Should the TVSpeech id offsets be ASCII digits only (`re.ASCII`)? A yes is a one-line builder change, plus a GRP-12 case with Thai digits.
3. **N2.** Should `resummarize` refuse a run whose `summary.json` and `run_manifest.json` disagree on eps, eps_dec, n_resamples or seed?
