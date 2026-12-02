# TVSpeech full run, 2026-11-25 (final for TVSpeech)

- Status: **Final for TVSpeech** (v4, 2026-12-02).
  - v4 adds §10, "Listening check": the user's notes on listening items 14–19 (the six spans of §6.1 B), quoted verbatim, the user's clarification of 2026-12-02 on items 15–19, and a short factual tally. It adds the filled listening list to Provenance and pointers to §10 in §4, §6.1 B and §9. **No figure changed**: no rate, Δ, CI or count in §§1–8 moved.
  - v3 (2026-11-27) adds the 0005 §4 and §6.5 report markers: the `## Provenance` run blocks with full hashes, `## Dropped clips`, the `Prior check:` line (§5) and the exact caveat sentences (`## Caveats`). It names the gate-consistent run `20261126-tvspeech-full-10b351a` next to the original run, and adds the 0005 §3.2 `variant_best` counts (§3). **No figure changed.**
  - v2 (2026-11-26) replaced the draft of 2026-11-25 (branch `evaluation-analyst/tvspeech-run-2` @ 8c96153). It added the group-level CIs, the group counts, the cut-off note, the training-overlap caveat and the fixed settings (0004). **No audio was re-run and no score changed**: every clip-level figure is the same as in the draft.
- Author: evaluation-analyst
- Scope: Stage 5 step 1, a **full TVSpeech run only**. FLEURS was not run in this step. It was run afterwards and is reported in `docs/reports/2026-11-26-fleurs-run.md` (§9).
- Spec: 0001 (Accepted), as amended by 0002 (Accepted; decisions A–G), clarified by 0003 (Accepted), amended by 0004 (Accepted; decisions 1–4, §3, §4, §5) and by 0005 (Accepted; §3, §4, §6).
- Labels: `[INTERPRETATION]` marks a reading beyond the numbers; `[ASSUMPTION]` marks anything inferred.

## Provenance

This report names two runs.
- **Every figure in this report comes from the original run**, `20261125-tvspeech-full-b69f3be`.
- The **gate-consistent run** `20261126-tvspeech-full-10b351a` re-ran the full manifest at commit 10b351a, with the same settings, for the FLEURS gate (FLEURS report §5). Its `scores.jsonl` and `exclusions.jsonl` are byte-identical to the original run's (same sha256 below), so every figure here holds for both runs.
- Both run folders are git-ignored. They were only read for this report.
- v4 also reads one file that is not a run: the user's filled listening list, the source of §10 ("Listening list" below).

### Original run (the figures in this report)
- Run id: `20261125-tvspeech-full-b69f3be`
- Commit: `b69f3be692a65be53de070b046a0ca24ea0ad694`
- Settings: eps=0.02, eps_dec=0.5, leak_threshold=0.5, n_resamples=1000, seed=20261121
- Folder: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/runs/20261125-tvspeech-full-b69f3be/` (`git_dirty: false`)
- sha256 scores.jsonl: 28412ff1bb756a48359d18e6cb700e5b493c3a98c107ce7a67bbff740705175b
- sha256 exclusions.jsonl: 724c5e5619dcf7bf8fcfda2b0fa5d1551be74da846cf2de608ba79bc3405ec82
- sha256 summary.json: c3e3f98607d133019a2ed0fd0aaf737a92b9baf6490850d92ce435e8ac2261be
- sha256 run_manifest.json: d05d0a2a9a7d6482c99325821baf03e6a2afe4b0727f32bda1a6cfb8c8a28bcd

### Gate-consistent run (byte-identical scores, at the FLEURS run's commit)
- Run id: `20261126-tvspeech-full-10b351a`
- Commit: `10b351abee7eee3e0fc2e2276fe7f3284a9bca56`
- Settings: eps=0.02, eps_dec=0.5, leak_threshold=0.5, n_resamples=1000, seed=20261121
- Folder: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/runs/20261126-tvspeech-full-10b351a/` (`git_dirty: false`)
- sha256 scores.jsonl: 28412ff1bb756a48359d18e6cb700e5b493c3a98c107ce7a67bbff740705175b
- sha256 exclusions.jsonl: 724c5e5619dcf7bf8fcfda2b0fa5d1551be74da846cf2de608ba79bc3405ec82
- sha256 summary.json: 9376c610a0e8082d9390152b09f0583f15ed9945179edacf452e9ad9ab22bce6
- sha256 run_manifest.json: 6197ad7056c0843a2b1a20a0495bdde43e1b44d7d224109c297473b715dd9116
- How it compares with the original run (FLEURS report §5, `compare_vs_b69f3be.json`):
  - `summary.json` differs only in provenance (`git_commit` and `timing`; `git_dirty` is false in both) and in the new `grouping_key` / `group_ci` sections. Its `group_ci` equals the re-summary below in every value.
  - `run_manifest.json` differs only in `git_commit`, `created_unix` and `constants.MIN_GROUPS_FOR_CI`.

### Derived files (git-ignored, read-only on the run folders)

| Item | Value |
|---|---|
| Manifest | `data/interim/manifests/tvspeech.jsonl`, sha256 `49fedfd8ee26e21f81feb51e5d84279c472b374019e41ff81204eceefa2228cd`, equal to the one both run manifests record |
| Re-summary of the original run (group CIs) | `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/results/20261126-tvspeech-full-b69f3be-group-ci-707feb9/resummary.json`, sha256 `531e06b3858a7ab2ff9e1b0d76c57f4102d4b0da73a10c5d58a8951389daa86c` |
| Re-summary commit | `707feb9231f2ed7535ff5b2c7d6c6860d505b316` (`git_dirty: false`), the head of `evaluation-analyst/group-ci-build`, merged to main in 4cfa5d6. `git diff 707feb9 5c6ea1c` changes no file under `src/`, so the merged code at 5c6ea1c gives the same re-summary. qa Phase B reproduced it key for key. |
| Re-summary inputs | the original run's `scores.jsonl`, `summary.json`, `run_manifest.json` and the manifest above. No model was loaded; the run folder was not changed. |
| Silver-accuracy group CIs (§4) | computed read-only from `scores.jsonl` at commit 5c6ea1c with the merged `eval.bootstrap.cluster_bootstrap_replicates` and `eval.groups.tvspeech_video_id`. Script and output are in `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-a3df599b090ecd1d9/data/results/20261126-tvspeech-full-b69f3be-silver-group-ci-5c6ea1c/`: `silver_group_ci.py` sha256 `6762da06cc0567d5046bccb16fe56f39c1bc306433c41ce53748da31257a394c`, `silver_group_ci.json` sha256 `bdaa31fcbda31c11b912d4e379edb560715ab771022e74469a361eb72a4b29ea`. Its clip-level CIs equal the draft's in every cell. |
| Draft analysis (§§4–7) | `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/results/20261125-tvspeech-full-b69f3be/` (`analysis.json`, `analyze_run.py`) |
| `variant_best` counts (§3, v3) | computed read-only with `masked_asr_alignment.eval.variants.summarize_variant_best` (branch `evaluation-analyst/variants-and-report-format`) from the `scores.jsonl` above, with the run's eps and eps_dec. The recorded `summary.json` files predate 0005 and have no `variant_best` section. Nothing under `data/runs/` was written. |

### Listening list (the source of §10; not a run, read only)
- File: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/docs/reports/2026-11-26-listening-list.md`, the main checkout's working copy, as filled in by the user. The user reported it on 2026-12-02: "I just updated @docs/reports/2026-11-26-listening-list.md with my answers."
- The user's edits were **not committed** when v4 was written. The version committed on main (at 27b5dfa) still has every Heard field blank. v4 quotes the working copy, which was only read, not edited.
- **Content anchor: git blob id `e47799105ec1b6234fa612821cd5139a12280402`** (`git hash-object` on the working copy after the user saved the Status-line edit on 2026-12-02; size 52,198 bytes). The merge helper commits this file on main, unchanged, before this branch is merged (the user agreed: "Sure."). The committed file then has this blob id.
- The earlier version, blob `8bbfb45abe6c3e5158d3566d2e9a94c130a28465` (52,188 bytes), is the one §10 was first written from. It differs from the anchor only in line 3, the Status line, which the user changed to "filled in by the user, 2026-12-02". Restoring that one line in the anchor's content gives blob 8bbfb45 exactly (checked). Every Heard and Notes line §10 quotes is the same in both versions.
- Compared with the version committed at 27b5dfa, the anchor differs in the Status line, the 19 **Heard:** lines and the 6 **Notes:** lines (26 lines; `git diff --no-index`).
- Its sha256 is deliberately **not printed here**: the lead chose the blob id as the anchor (2026-12-02). The report-format check RPT-16 accepts a printed sha256 only for files under the data root's `runs/`, `results/` or `interim/manifests/`, and it stays unchanged.

## Dropped clips

None. All 570 clips of the TVSpeech test manifest are 30 s or shorter, so none was dropped (0001 decision 4). `dropped_clip_ids` is empty in the run manifest of both runs named in Provenance.

## Caveats

These are the fixed sentences of 0005 §4. §8 gives the details.
- TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated.
- TVSpeech and FLEURS results are never pooled.
- Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech cannot be ruled out.

## 1. Setup

| Item | Value |
|---|---|
| Run id | `20261125-tvspeech-full-b69f3be` |
| Run directory (git-ignored) | `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/runs/20261125-tvspeech-full-b69f3be/` (`scores.jsonl`, `exclusions.jsonl`, `summary.json`, `run_manifest.json`) |
| Derived results (git-ignored) | `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/results/20261125-tvspeech-full-b69f3be/` (`analysis.json`, `analyze_run.py`, `tvspeech-run.log`) |
| Command | `uv run --frozen python -m masked_asr_alignment.eval.run --manifest <main>/data/interim/manifests/tvspeech.jsonl --out <main>/data/runs/20261125-tvspeech-full-b69f3be`, with `MASKED_ASR_DATA_DIR=<main>/data`, `MASKED_ASR_MODELS_DIR=<main>/models`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` |
| Code | git commit `b69f3be692a65be53de070b046a0ca24ea0ad694`, `git_dirty: false` (run from the clean worktree of branch `evaluation-analyst/tvspeech-run-2`, which is at b69f3be) |
| Model A | `typhoon-ai/typhoon-whisper-medium` @ `945a87c38a2a6390e43dbca1d09c060fd4c00bc2` (model.safetensors sha256 `8c67f6fa…d95c`); `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a6988bc2f5fad6435632efba487e79e986c` (head.safetensors sha256 `54abecd9…7c12`). The sha256 values are copied from the local download records, not recomputed. fp32 on MPS. |
| Data | TVSpeech test, `typhoon-ai/TVSpeech` @ `b5cca17eb2933e96badabb96531545ed1f1bc318`. Licence "CC-BY", version unknown (0001 §2). Manifest `data/interim/manifests/tvspeech.jsonl`, sha256 `49fedfd8ee26e21f81feb51e5d84279c472b374019e41ff81204eceefa2228cd`. 570 clips in the manifest, all 570 selected, none dropped. |
| Settings (**fixed**, 0004 decisions 1 and 2) | ε = **0.02** nats/frame; ε_dec = **0.5** nats/span; leak threshold **0.5**; prior-gap limit 10 points. These are the values the run used. ε and ε_dec are now fixed and are not changed after any FLEURS run (decision 2); the leak threshold stays at 0.5 for FLEURS (decision 1). |
| CIs | 95 % percentile bootstrap, 1,000 resamples, seed **20261121**. **Main CI:** resamples clips (0001 §8). **Second CI (group):** cluster bootstrap over source videos, key `clip_id.rsplit("_", 2)[0]` (0004 decision 3, §3), same resamples and seed. A group CI is **undefined when its row has fewer than 10 groups** (0004 §5.1); the gate counts the groups holding the spans the statistic uses: win rates `n_groups`, mean Δ `n_groups_ctc`, mean ΔDEC `n_groups_decoder` (0004 §5.2). The group count is always shown. |
| Runtime | 275.6 s wall time for the whole command (`/usr/bin/time`, including uv start-up); driver total 267.9 s, of which model load 16.0 s; 198 aligned clips, mean 1.26 s, median 1.01 s, max 6.13 s per clip |
| Peak memory | Maximum resident set size 1.34 GB (`/usr/bin/time -l`). This counts CPU-side memory only. **MPS (GPU) allocations were not measured** in this run. The build measured about 4.4–5.1 GB peak for the same pipeline. |
| Clip errors | 0. The log has no WARNING or ERROR lines from the driver. |
| Reproduction | Recomputing `metrics.summarize` from `scores.jsonl` gives exactly the figures in `summary.json` (0 mismatches). The re-summary's clip-level `summary` table equals `summary.json` in every key except `n_single_digit` (0 in the re-summary, which does not recompute exclusions; 316 overall in `summary.json`, from `exclusions.jsonl`) and its `n_single_digit_source` note. qa Phase B found the same. |

## 2. Spans, exclusions and flags

Clips: 570 in the manifest. 273 have no number span; 99 have only spans that are never scored (single-digit spans or approximations); **198 clips are scored**. 196 clips contribute to the main win rate.

| | price | time | phone | date | plain | overall |
|---|---|---|---|---|---|---|
| Spans found (scored + single-digit) | 12 | 8 | 0 | 74 | 692 | 786 |
| Single-digit, never scored (0002 cl. 4) | 0 | 3 | 0 | 5 | 308 | 316 |
| **Scored spans** (clips) | 12 (7) | 5 (4) | 0 | 69 (50) | 384 (172) | 470 (198) |
| `latin_adjacent`, out of the main rate | 0 | 0 | — | 0 | 7 | 7 |
| **Main spans** (clips) | 12 (7) | 5 (4) | 0 | 69 (50) | 377 (170) | 463 (196) |
| Source videos (groups) holding main spans: all / CTC-decided / decoder-decided | 4 / 3 / 1 | 3 / 2 / 2 | 0 | **10** / 6 / 9 | 16 / 13 / 16 | 16 / 14 / 16 |
| `digit_leak` (decoder decides) among scored | 1 | 3 | — | 41 | 140 | 185 |
| Decoder-decided among main | 1 | 3 | — | 41 | 136 | 181 |
| CTC-decided among main | 11 | 2 | — | 28 | 241 | 282 |
| `bpe_cross` (decoder uses the sentence CE) | 0 | 0 | — | 3 | 15 | 18 |
| `tv_arabic_digits` spans (0003 dec. 3) | 1 | 0 | — | 3 | 14 | 18 (in 15 clips) |
| `multi_span` | 10 | 4 | — | 60 | 341 | 415 |
| Ties (main) | 0 | 0 | — | 1 (decoder) | 1 (CTC) | 2 |

Other counts, all overall: 17 approximations (0003 dec. 4, format "n/a"); 0 `vocab_skip`; 0 `decoder_too_long`; 0 variants over the token limit; 0 `candidate_error`; 0 `clip_error`.

`bpe_cross` share (0002 cl. 9, 13): 18 / 470 = 3.8 % of all scored spans; 9 / 185 = 4.9 % of `digit_leak` spans (overall). By format: date 3 / 69 = 4.3 % and 0 / 41; plain 15 / 384 = 3.9 % and 9 / 140 = 6.4 %.

Silver labels on main spans, digit-spoken / cardinal-spoken: price 0 / 12, time 0 / 5, date 36 / 33, plain 23 / 354, overall 59 / 404. This matches the post-decision counts in 0003.

**Phone: no data.** Price and time have only cardinal-spoken spans, so they cannot test whether the method detects a digit reading.

## 3. Win rates and mean differences (main spans; ties count half)

Each figure has two 95 % CIs (seed 20261121, 1,000 resamples). **Clip CI** resamples clips; it is the main CI (0001 §8). **Group CI** resamples source videos (0004 decision 3); the number in parentheses is the group count `g`, and the CI is undefined when g < 10 (0004 §5.1). The digit win rate is 1 − the cardinal rate, and both of its CIs are the mirror of the cardinal CIs.

| Format | n main (clips) | Cardinal win rate | Clip CI | Group CI (g) | Digit win rate | Clip CI | Group CI (g) | Cardinal rate, CTC-decided (n) | Cardinal rate, decoder-decided (n) |
|---|---|---|---|---|---|---|---|---|---|
| price | 12 (7) | 1.000 | [1.000, 1.000] | undefined (4) | 0.000 | [0.000, 0.000] | undefined (4) | 1.000 (11) | 1.000 (1) |
| time | 5 (4) | 1.000 | [1.000, 1.000] | undefined (3) | 0.000 | [0.000, 0.000] | undefined (3) | 1.000 (2) | 1.000 (3) |
| phone | 0 | no data | | | no data | | | — | — |
| date | 69 (50) | 0.428 | [0.295, 0.565] | [0.281, 0.842] (**10**, at the cut-off) | 0.572 | [0.435, 0.705] | [0.158, 0.719] (**10**) | 0.393 (28) | 0.451 (41) |
| plain | 377 (170) | 0.932 | [0.899, 0.963] | [0.881, 0.974] (16) | 0.068 | [0.037, 0.101] | [0.026, 0.119] (16) | 0.923 (241) | 0.949 (136) |
| **overall** | 463 (196) | **0.860** | **[0.817, 0.902]** | **[0.754, 0.960] (16)** | **0.140** | **[0.098, 0.183]** | **[0.040, 0.246] (16)** | 0.874 (282) | 0.837 (181) |

**Cut-off note (0004 §5.1).** The date win-rate group CI rests on **exactly 10 videos**, the smallest count at which a group CI is defined. One video fewer and it would be undefined. It is also wide, [0.281, 0.842] against the clip CI [0.295, 0.565]: its upper end reaches 0.842. `[INTERPRETATION]` With 10 videos the date figure cannot tell whether TVSpeech dates lean digit or cardinal in general; the clip CI, which treats 50 clips as independent, overstates how well this is known.

No group CI has a skipped resample (`*_group_ci_skipped` 0 in every row).

Mean differences, each over its own scorer's spans (0002 cl. 8). Positive means cardinal wins. The two are never added together. For mean Δ the group count is the number of videos with CTC-decided spans (`n_groups_ctc`); for mean ΔDEC, videos with decoder-decided spans (`n_groups_decoder`), and 0002 cl. 14 (at least 10 decoder-decided spans) also applies (0004 §5.1, §5.2).

| Format | Mean Δ (CTC, nats/frame) | Clip CI | Group CI (g) | Median Δ | n CTC | Mean ΔDEC (nats/span) | Clip CI | Group CI (g) | Median ΔDEC | n decoder |
|---|---|---|---|---|---|---|---|---|---|---|
| price | 4.431 | [3.597, 5.254] | undefined (3) | 4.909 | 11 | 35.43 | undefined (n < 10, 0002 cl. 14) | undefined (1; n < 10) | 35.43 | 1 |
| time | 1.677 | [1.040, 2.313] (61 resamples with no CTC span skipped) | undefined (2) | 1.677 | 2 | 17.53 | undefined (n < 10) | undefined (2; n < 10) | 17.31 | 3 |
| phone | no data | | | | 0 | no data | | | | 0 |
| date | 0.230 | [−0.182, 0.819] | undefined (6) | −0.170 | 28 | 3.105 | [−1.871, 8.708] | **undefined (9)**, although n = 41 | −5.030 | 41 |
| plain | 3.820 | [3.215, 4.360] | [3.250, 4.739] (13) | 2.712 | 241 | 19.82 | [15.45, 23.78] | [13.55, 23.77] (16) | 16.26 | 136 |
| **overall** | **3.472** | **[2.874, 3.989]** | **[2.712, 4.502] (14)** | 2.318 | 282 | **16.08** | **[12.01, 20.04]** | **[9.72, 21.77] (16)** | 15.34 | 181 |

Where both CIs are defined, the group CI is wider than the clip CI at both ends except plain mean Δ (lower end 3.250 vs 3.215) and plain mean ΔDEC (upper end 23.77 vs 23.78). No defined CI changes sign: overall and plain stay above 0 for both scorers; date has no defined group CI for either mean.

Separately reported `latin_adjacent` spans (plain, n = 7): cardinal win rate 0.714. Their silver accuracy is not part of §5.

Format variants (0001 §4, secondary table). Only 2 variant records exist, both `cardinal_nalika` for spoken "สิบเอ็ดโมง" (time, silver label cardinal with โมง):

| Clip / span | Scorer | Span score: transcript (โมง) / นาฬิกา variant / digit | Decoder span CE: โมง / นาฬิกา / digit |
|---|---|---|---|
| pE1Dza6ezMU_847408_870240 / s1 | decoder | −0.600 / −4.929 / −4.420 | 0.01 / 9.11 / 17.23 |
| pE1Dza6ezMU_870240_898752 / s0 | CTC | −0.094 / −1.369 / −1.134 | 0.00 / 9.95 / 22.39 |

In both, the transcribed โมง reading beats the นาฬิกา variant under both scorers.

**`variant_best` flag (0005 §3.2; added in v3).** A span is flagged when at least one variant beats the better of the two main readings by more than ε (CTC) or ε_dec (decoder), under the deciding scorer's measure (0005 §3.1, §6). Computed read-only from the recorded `scores.jsonl` (Provenance), which is the same file in both runs. The flag changes no figure above.
- Under rule 1, both `cardinal_nalika` comparisons go to the main cardinal: one is decoder-decided (summed span CE), one CTC-decided (span score).
- No variant lacks a decoder score, so none is skipped (0005 §6.2).

| Format | Main spans | `variant_best` (share) | `latin_adjacent` spans | `variant_best` among them (share) | Variants skipped, no decoder score |
|---|---|---|---|---|---|
| price | 12 | 0 (0.000) | 0 | — | 0 |
| time | 5 | 0 (0.000) | 0 | — | 0 |
| phone | 0 | no data | 0 | — | — |
| date | 69 | 0 (0.000) | 0 | — | 0 |
| plain | 377 | 0 (0.000) | 7 | 0 (0.000) | 0 |
| **overall** | 463 | **0 (0.000)** | 7 | **0 (0.000)** | 0 |

No span is flagged, so this flag lists no clip.

## 4. Silver accuracy (0001 §8; 0002 change 6)

Main spans only. Ties are excluded and counted. "Combined" is the accepted rule: each span is decided by its own scorer. "CTC alone" and "decoder alone" let that scorer decide **every** main span. Each cell gives the clip CI (main) and the group CI over videos with its group count g (0004 decision 3), both with seed 20261121 and 1,000 resamples; a group CI is undefined when g < 10 (0004 §5.1). For silver accuracy, g counts the videos holding at least one span the cell counts (labelled, main, not a tie) `[ASSUMPTION]`: 0004 §5.2 names the count only for win rates and means, so I used the analogous rule. Where a row has no error, both bootstrap CIs collapse to [100, 100], so the exact Clopper–Pearson (CP) 95 % lower bound is given as well. CP treats spans as independent, so with clustering it is optimistic `[INTERPRETATION]`.

| Row | Combined | CTC alone | Decoder alone |
|---|---|---|---|
| **Overall, all labels** | 455 / 461 = **98.7 %**; clip [97.7, 99.6]; group **[96.7, 100] (16)**; 2 ties | 441 / 462 = **95.5 %**; clip [93.0, 97.4]; group **[91.6, 97.4] (16)**; 1 tie | 462 / 462 = **100 %**, an **upper bound** (§8); both CIs [100, 100] (g 16); CP ≥ 99.2 %; 1 tie |
| Overall, digit-spoken | 58 / 58 = 100 %; CP ≥ 93.8 %; group undefined (9); 1 tie | 59 / 59 = 100 %; CP ≥ 93.9 %; group undefined (9) | 58 / 58 = 100 %; CP ≥ 93.8 %; group undefined (9); 1 tie |
| Overall, cardinal-spoken | 397 / 403 = 98.5 %; clip [97.4, 99.5]; group [96.0, 100] (15); 1 tie | 382 / 403 = 94.8 %; clip [92.0, 97.0]; group [90.3, 97.2] (15); 1 tie | 404 / 404 = 100 %; both CIs [100, 100] (g 15); CP ≥ 99.1 % |
| date, all labels | 64 / 68 = 94.1 %; clip [87.5, 98.6]; group [83.0, 100] (**10**, at the cut-off); 1 tie | 60 / 69 = 87.0 %; clip [77.2, 94.8]; group [75.9, 93.8] (**10**) | 68 / 68 = 100 %; both CIs [100, 100] (g **10**); 1 tie |
| date, digit-spoken | 35 / 35; group undefined (5); 1 tie | 36 / 36; group undefined (6) | 35 / 35; group undefined (5); 1 tie |
| date, cardinal-spoken | 29 / 33 = 87.9 %; clip [75.0, 97.3]; group undefined (9) | 24 / 33 = 72.7 %; clip [53.3, 88.6]; group undefined (9) | 33 / 33; group undefined (9) |
| plain, all labels | 374 / 376 = 99.5 %; clip [98.7, 100]; group [99.1, 100] (16); 1 tie | 364 / 376 = 96.8 %; clip [94.5, 98.6]; group [93.4, 98.3] (16); 1 tie | 377 / 377 = 100 %; both CIs [100, 100] (g 16) |
| plain, digit-spoken | 23 / 23; group undefined (7) | 23 / 23; group undefined (7) | 23 / 23; group undefined (7) |
| plain, cardinal-spoken | 351 / 353 = 99.4 %; clip [98.6, 100]; group [99.0, 100] (15); 1 tie | 341 / 353 = 96.6 %; clip [94.2, 98.5]; group [93.0, 98.2] (15); 1 tie | 354 / 354; both CIs [100, 100] (g 15) |
| price (cardinal-spoken only) | 12 / 12; group undefined (4) | 12 / 12; group undefined (4) | 12 / 12; group undefined (4) |
| time (cardinal-spoken only) | 5 / 5; group undefined (3) | 5 / 5; group undefined (3) | 5 / 5; group undefined (3) |

**Group counts that matter here.** Every digit-spoken row is below the cut-off: the 58–59 digit-spoken main spans come from **9 videos** (date 5–6, plain 7), so no group CI exists for digit-spoken accuracy at any level. The date "all labels" row sits exactly at the cut-off (10 videos), like the date win rate in §3. In the two plain combined rows (all labels, cardinal-spoken) the group CI is narrower than the clip CI at the lower end (99.1 vs 98.7; 99.0 vs 98.6). Their 2 errors sit in the two largest plain videos (NDR985mXdBY, 95 main plain spans; NpKmGZ0nZWg, 69), so a resample that draws either video also draws many correct spans `[INTERPRETATION]`.

By deciding scorer (combined rule): CTC-decided 275 / 281 right (digit-spoken 29 / 29, cardinal-spoken 246 / 252, 1 tie); decoder-decided 180 / 180 right (digit-spoken 29 / 29 with 1 tie, cardinal-spoken 151 / 151).

All six combined errors are **CTC-decided, cardinal-spoken spans that CTC reads as digit**, with small margins (|Δ| 0.03–0.20 nats/frame) and leak posteriors of 0.11–0.40 (see §7). The decoder gets all six right. Four of the six are Buddhist-era years in dates, all from one source video (`pE1Dza6ezMU`); two are plain numbers (77 and 7,224).

The user's listening notes on these six spans are quoted in §10 (added in v4). They change no figure in this section.

## 5. Prior check (0002 change 6)

| Group | Decoder accuracy, digit-spoken | Decoder accuracy, cardinal-spoken | Gap (points) | Flag |
|---|---|---|---|---|
| **overall** | 58 / 58 = 100 % | 404 / 404 = 100 % | **0.00** | **false** |
| date | 35 / 35 | 33 / 33 | 0.00 | false |
| plain | 23 / 23 | 354 / 354 | 0.00 | false |
| price | — (0 spans) | 12 / 12 | undefined | undefined |
| time | — (0 spans) | 5 / 5 | undefined | undefined |

Prior check: gap 0.00 points (overall, decoder accuracy digit-spoken minus cardinal-spoken; limit 10), passed, in both runs named in Provenance (`flag: false`).

**Verdict: passed. Gap 0.00 ≤ 10 points; `flag: false`, `stop: false`; the driver exited with code 0.** One decoder tie is excluded: 5c6hg2Vn43M_1604000_1619616 / s0, a digit-spoken year (ปีหนึ่งเก้าหกศูนย์), ΔDEC −0.121.

`[INTERPRETATION]` With 0 errors in 58 digit-spoken spans, the data are consistent with a true digit-spoken accuracy as low as about 94 % (Clopper–Pearson), so a true gap of up to about 6 points cannot be ruled out. That is still below the 10-point limit. The 58 spans come from only 9 videos (30 from NpKmGZ0nZWg), so no group CI is defined for this side (§4), and the CP bound, which treats spans as independent, is optimistic. Both sides of the gap are decoder-alone accuracies, which on TVSpeech are upper bounds (§8), so a passed check here says little about the decoder's prior on other data.

Sensitivity: the prior-subtracted score (0002 change 2, span CE minus the span CE on 1 s of silence; computed from the recorded values, with no re-run). Note that it uses the span CE even for the 18 `bpe_cross` spans:

| Group | Digit-spoken | Cardinal-spoken | Gap (points) |
|---|---|---|---|
| overall | 46 / 56 = 82.1 % (3 ties) | 359 / 399 = 90.0 % (5 ties) | 7.8 |
| date | 30 / 35 = 85.7 % (1 tie) | 30 / 32 = 93.8 % (1 tie) | 8.0 |
| plain | 16 / 21 = 76.2 % (2 ties) | 316 / 350 = 90.3 % (4 ties) | 14.1 |

The decoder's preference on silent input, CE_silent(digit) − CE_silent(cardinal), where positive leans cardinal: overall mean +10.0 nats (76 % of spans lean cardinal); plain +11.6 (84 %); price +35.7 (100 %); time +9.1 (80 %); **date −3.1 (29 % lean cardinal, so on dates the silent prior leans digit)**.

`[INTERPRETATION]` On TVSpeech dates the silent-input prior leans digit, not cardinal as in the smoke test (2.8–6.9 nats toward cardinal after ปี/วันที่). The decoder's correct cardinal date readings are therefore not explained by a cardinal prior. On plain spans the prior leans cardinal, but the decoder still gets all 23 digit-spoken plain spans right. The prior-subtracted score is less accurate than the raw decoder score, so subtracting the silent CE removes useful signal as well as prior. This sensitivity score does not trigger the stop rule, which is defined on the raw decoder score.

## 6. Cross-checks

| Format | Span vs sentence agreement (deciding scorer, 0002 cl. 7, 12) | CTC–decoder agreement on clean spans (cl. 10) | Decoder-decided vs CTC sentence (information, cl. 7) | Per-character flip share (CTC) | Per-token flip share (decoder; bpe_cross excluded) |
|---|---|---|---|---|---|
| price | 12 / 12 | 11 / 11 | 1 / 1 | 0 / 11 | 0 / 1 |
| time | 5 / 5 | 2 / 2 | 3 / 3 | 0 / 2 | 0 / 3 |
| date | 68 / 68 = 1.000 | 24 / 28 = 0.857 | 35 / 40 = 0.875 | 4 / 28 = 0.143 | 0 / 40 |
| plain | 375 / 376 = 0.997 | 238 / 240 = 0.992 | 126 / 136 = 0.926 | 2 / 240 = 0.008 | 1 / 127 = 0.008 (9 bpe_cross excluded) |
| **overall** | **460 / 461 = 0.998** | **275 / 281 = 0.979** | 165 / 180 = 0.917 | **6 / 281 = 0.021** | **1 / 171 = 0.006** (9 excluded) |

Span-boundary check: 0001 §5.3 scores both candidates on the same common window W, so the boundaries cannot differ between candidates inside W. The spec sets no other boundary threshold, so no clip is flagged for this.

### 6.1 Clips for manual listening

Every disagreement is listed. All labels are from the TVSpeech transcript (silver).

**A. Span winner vs sentence winner (1).**

| Clip | Span | Format | Span text | Silver | Span winner (CTC, Δ) | CTC sentence winner |
|---|---|---|---|---|---|---|
| NpKmGZ0nZWg_780384_806464 | s2 | plain | เจ็ดสิบเจ็ด | cardinal | digit (−0.032) | cardinal |

**B. CTC vs decoder on clean spans (6). These are also the six combined silver errors and the six per-character flips.** In every case CTC picks digit, the decoder picks cardinal, and the silver label is cardinal.

| Clip | Span | Format | Span text | Δ (CTC) | ΔDEC | leak p | CTC sentence |
|---|---|---|---|---|---|---|---|
| NpKmGZ0nZWg_780384_806464 | s2 | plain | เจ็ดสิบเจ็ด | −0.032 | +8.97 | 0.253 | cardinal |
| NDR985mXdBY_2189552_2219168 | s3 | plain | เจ็ดพันสองร้อยยี่สิบสี่ | −0.064 | +21.59 | 0.279 | digit |
| pE1Dza6ezMU_1010912_1033376 | s1 | date | ปีสองพันห้าร้อยห้าสิบห้า | −0.197 | +11.72 | 0.404 | digit |
| pE1Dza6ezMU_1644640_1672256 | s0 | date | พฤษภาสองพันห้าร้อยสามสิบห้า | −0.052 | +16.16 | 0.110 | digit |
| pE1Dza6ezMU_1786976_1814048 | s0 | date | ปีสองพันห้าร้อยสามสิบเจ็ด | −0.143 | +18.86 | 0.284 | digit |
| pE1Dza6ezMU_1837744_1864160 | s1 | date | พฤษภาสองพันห้าร้อยสามสิบห้า | −0.049 | +18.51 | 0.210 | digit |

These six are listening items 14–19; the user's notes are in §10.

**C. Decoder-decided winner vs CTC sentence winner (information only, 15).** In every case the decoder picks cardinal (correct by silver label) and the CTC sentence loss picks digit.

| Clip | Span | Format | Span text | ΔDEC | leak p |
|---|---|---|---|---|---|
| NR0mnK1gqf0_2373728_2402768 | s0 | plain | เจ็ดสิบห้า | +11.46 | 0.858 |
| NR0mnK1gqf0_2373728_2402768 | s1 | plain | เจ็ดสิบห้า | +11.56 | 0.568 |
| 4OjNzVsrxBI_226144_255392 | s0 | plain | หกสิบเจ็ด | +11.63 | 0.658 |
| NpKmGZ0nZWg_721520_751136 | s1 | date | ปีสองพันห้าร้อยยี่สิบห้า | +18.40 | 0.886 |
| NpKmGZ0nZWg_721520_751136 | s2 | date | ปีสองพันห้าร้อยยี่สิบหก | +28.12 | 0.854 |
| NpKmGZ0nZWg_1102112_1131424 | s8 | plain | สี่สิบห้า | +7.69 | 0.770 |
| NDR985mXdBY_28656_56896 | s0 | date | เมษายนสองพันห้าร้อยหกสิบเจ็ด | +20.41 | 0.843 |
| NDR985mXdBY_2431200_2460448 | s4 | plain | ยี่สิบห้า | +13.38 | 0.932 |
| oA-wn9qgZgI_38176_67424 | s0 | date | ปีสองพันห้าร้อยแปดสิบสาม | +23.97 | 0.741 |
| oA-wn9qgZgI_386992_416544 | s2 | plain | สองพันห้าร้อยสี่สิบสาม | +20.24 | 0.685 |
| oA-wn9qgZgI_386992_416544 | s3 | plain | สองพันห้าร้อยสี่สิบแปด | +23.92 | 0.779 |
| oA-wn9qgZgI_2311152_2340032 | s0 | plain | ยี่สิบสี่ | +11.81 | 0.949 |
| 4ckwvRKN2F8_1010144_1030112 | s2 | plain | เก้าสิบหก ปี | +10.71 | 0.802 |
| fBBH87Lb8OI_25264_54880 | s1 | date | สองพันห้าร้อยหกสิบห้า | +15.32 | 0.972 |
| 5nc1cE0oRQM_6752_36064 | s0 | plain | แปดร้อยสามสิบห้า (bpe_cross) | +25.45 | 0.992 |

**D. Decoder per-token flip (1).** 4OjNzVsrxBI_749664_778912 / s8, plain, สิบล้าน, silver cardinal: the span sum and the sentence CE pick cardinal (ΔDEC +31.5), but the mean per token picks digit. This is the clip with the known wrong span from 0003. That span is s10 (สี่สิบล้าน → 40,000,000), which is scored, labelled cardinal and won by cardinal, as 0003 expected. s8 is a different span in the same clip.

**E. Ties (2).**

| Clip | Span | Format | Span text | Silver | Scorer | Δ | ΔDEC |
|---|---|---|---|---|---|---|---|
| 5c6hg2Vn43M_1604000_1619616 | s0 | date | ปีหนึ่งเก้าหกศูนย์ | digit | decoder | −1.223 | −0.121 |
| pE1Dza6ezMU_663728_682400 | s0 | plain | ห้าสิบแปด | cardinal | CTC | +0.013 | +14.78 |

**F. `latin_adjacent` spans (7, reported separately):** 5c6hg2Vn43M_917552_930256 s0; 5c6hg2Vn43M_2251744_2272656 s0; NR0mnK1gqf0_402240_431584 s1; NR0mnK1gqf0_2373728_2402768 s2; NpKmGZ0nZWg_2406768_2426320 s0; _uoazRjhG_I_16384_45792 s1; 4ckwvRKN2F8_309408_338656 s0.

## 7. Calibration evidence (0001 §6, 0002 change 5) and the fixed settings (0004)

**Settings now fixed before FLEURS** (0004, Accepted; the user's answers "Keep 0.5 (Recommended)" and "Fix as is (Recommended)"):
- **ε = 0.02 nats/frame and ε_dec = 0.5 nats/span are fixed** (0004 decision 2). This closes the calibration step of 0001 §6 and 0002 change 5. They are not changed after any FLEURS run.
- **Leak threshold stays at 0.5 for FLEURS** (0004 decision 1). 0002 change 1 is unchanged: the decoder decides `digit_leak` spans, CTC decides clean spans, and the per-scorer win rates stay in the report as checks.
- These are the values this run used, so no TVSpeech figure changes.

The evidence below is the draft's, unchanged. It is what 0004 based those decisions on.

Every figure here is recomputed from the recorded scores in `scores.jsonl`, with no re-run. One setting moves at a time while the other two stay at their accepted values. A leak-threshold change reassigns the deciding scorer using the recorded `digit_leak_p`. "Changed" counts main spans whose outcome (cardinal, digit or tie) differs from the accepted settings. The prior check uses the decoder on every span, so ε and the leak threshold cannot move it.

**ε (CTC, nats/frame), with ε_dec 0.5 and threshold 0.5**

| ε | Ties | Changed | Became tie | Left tie | Winner flipped | Silver (combined) | Cardinal win rate |
|---|---|---|---|---|---|---|---|
| 0 / 0.005 / 0.01 | 1 | 1 | 0 | 1 | 0 | 456 / 462 | 0.861 |
| **0.02 (fixed)** | 2 | 0 | — | — | — | 455 / 461 | 0.860 |
| 0.03 | 2 | 0 | 0 | 0 | 0 | 455 / 461 | 0.860 |
| 0.05 | 5 | 3 | 3 | 0 | 0 | 454 / 458 | 0.861 |
| 0.1 | 8 | 6 | 6 | 0 | 0 | 453 / 455 | 0.862 |

Among the 282 CTC-decided spans, |Δ| is below 0.02 for 1, below 0.05 for 4 and below 0.1 for 7. The 5th percentile of |Δ| is 0.24. Raising ε turns CTC errors into ties (|Δ| of the six errors: 0.032, 0.049, 0.052, 0.064, 0.143, 0.197), but it also removes correct spans: at ε = 0.1, 4 errors and 2 correct spans become ties.

**ε_dec (decoder, nats/span), with ε 0.02 and threshold 0.5**

| ε_dec | Ties | Changed | Silver (combined) | Prior gap |
|---|---|---|---|---|
| 0 | 1 | 1 (the date tie becomes digit, which is correct) | 456 / 462 | 0.00 |
| 0.25 / **0.5 (fixed)** / 1.0 / 2.0 | 2 | 0 | 455 / 461 | 0.00 |

Over all 463 main spans, only 1 span has |ΔDEC| < 2.0 nats. The 5th percentile of |ΔDEC| is 6.98 nats and the median is 16.8.

**Leak threshold, with ε 0.02 and ε_dec 0.5**

| Threshold | Decoder-decided (of 463) | Changed | Winner flipped | Silver (combined) | Cardinal win rate |
|---|---|---|---|---|---|
| 0.2 | 273 | 5 | 5 (all to correct) | 460 / 461 | 0.870 |
| 0.3 | 237 | 1 | 1 (to correct) | 456 / 461 | 0.862 |
| 0.4 | 211 | 1 | 1 (to correct) | 456 / 461 | 0.862 |
| **0.5 (fixed)** | 181 | 0 | — | 455 / 461 | 0.860 |
| 0.6 | 149 | 1 | 1 (to wrong) | 454 / 461 | 0.857 |
| 0.7 | 116 | 3 | 3 | 452 / 461 | 0.853 |
| 0.8 | 74 | 7 | 6, plus 1 leaves tie | 450 / 462 | 0.846 |
| 0.9 | 35 | 12 | 11, plus 1 leaves tie | 445 / 462 | 0.835 |

The distribution of the leak posterior over the 470 scored spans is **not bimodal on TVSpeech**: 173 spans below 0.15, **253 between 0.15 and 0.88**, and 44 at 0.88 or above (bins in `analysis.json`). The smoke test saw ≤ 0.15 on clean spans and ≥ 0.88 on affected spans; that gap does not hold here. The leak flag is not a proxy for the reading: digit-spoken spans have a median posterior of 0.53 (30 / 59 flagged), cardinal-spoken 0.31 (151 / 404 flagged).

**What the evidence showed** (the draft's recommendation, now settled by 0004 as above):
- **ε.** Between 0 and 0.03 no winner flips and at most 1 span changes tie status. A larger ε hides some CTC errors as ties but also drops correct spans, so it does not fix the errors.
- **ε_dec.** The decoder margins sit far from the threshold, so no value from 0.25 to 2.0 changes any span.
- **Leak threshold: a method decision, not a calibration.** `[INTERPRETATION]` On TVSpeech the threshold does not separate two groups of spans. In effect it sets how many spans the decoder decides, and silver accuracy rises as the decoder decides more (decoder alone 462 / 462; CTC alone 441 / 462). Lowering the threshold to 0.2 fixes 5 of the 6 errors, but that choice would be tuned on the same silver set that judges it, which is why 0004 decision 1 keeps 0.5. The decoder-alone figure is also an upper bound, not an estimate (§8), so it is not by itself evidence that the decoder should decide more spans.

## 8. Limitations

- **Training overlap: the decoder's 462/462 is an upper bound, not an estimate** (0004 §4; wording from `docs/research/asr-models.md` §7.3 point 5). The model authors state that TVSpeech is free of training overlap, but publish no method. Same-channel overlap with GigaSpeech2-th, which is over 95 % of the encoder's training data, cannot be excluded. The decoder was trained on transcripts with the same number conventions as TVSpeech's labels. So read the decoder-alone silver accuracy, 462 / 462, as an **upper bound, not as an estimate of the decoder's accuracy on other data**. The same applies to the decoder-decided 180 / 180 and to the decoder-based prior check (§5). The overlap verdict is "unknown" (asr-models.md §7.1). `[ASSUMPTION]` (asr-models.md §7.3 point 4): the CTC head runs on the same frozen encoder, so any acoustic overlap would also help CTC (441 / 462); the gap between the two fits a decoder language-model prior better than acoustic overlap, but does not rule overlap out.
- **The silver label favours the transcript.** The silver label is always the transcript text, while the other candidate is generated by our code, so any unnatural generated text works in the label's favour.
- **Clips are not independent; the group CI covers videos, not the channel.** The 463 main spans come from 16 source videos (18 in the manifest), with the key `clip_id.rsplit("_", 2)[0]` (0004 §3). 30 of the 59 digit-spoken spans come from one video (NpKmGZ0nZWg). The group CIs (§§3–4) account for clustering by video. They do not account for a shared channel: all clips sit in one `thaipublica-cc` folder, so they probably come from one channel `[ASSUMPTION]` (0004 §3), and 16 videos from one channel are not 16 independent sources.
- **Group CIs at or below the cut-off.** Price (4 videos) and time (3) have no group CI. Date has a win-rate group CI at exactly 10 videos, but no group CI for mean Δ (6 CTC videos) or mean ΔDEC (9 decoder videos, although it has 41 decoder spans). No digit-spoken silver accuracy has a group CI (9 videos overall).
- **Thin coverage.** Phone: no data. Price (12) and time (5) are cardinal-only. Digit-spoken spans exist only in date (36) and plain (23), so the prior check and digit-spoken accuracy rest on 58–59 spans from 9 videos.
- **Known wrong span** (0003): 4OjNzVsrxBI_749664_778912 / s10 is parsed as 40,000,000. It is counted as a correct cardinal win, as 0003 recorded.
- **Peak MPS memory was not measured.** Only CPU-side maximum RSS (1.34 GB) was recorded.
- **Time format:** the mean Δ clip CI skipped 61 of 1,000 resamples with no CTC-decided span, and the ΔDEC clip CI is undefined (n = 3). All time group CIs are undefined (3 videos).
- **The prior-subtracted sensitivity in §5** applies the span CE to the 18 `bpe_cross` spans and does not use the sentence-CE rule of 0002 change 4.
- **Calibration and evaluation share one set.** The TVSpeech silver set is both the calibration set (0001 §6, 0002 change 5) and the only labelled check, so the §7 grid shows sensitivity, not an independent tuning result. The settings are now fixed (0004), so FLEURS cannot be tuned after the fact.
- **The silver group CIs** (§4) were computed outside `summary.json`, by a read-only script, with my own gate count for silver accuracy `[ASSUMPTION]`. Their output folder sits in this agent's worktree (Provenance), which is git-ignored and is lost if the worktree is removed.

## 9. What was not done

- **FLEURS was not run in this step.** When v2 was written, it was to run next, with the fixed settings (§7), after the N1–N3 hardening round of `eval.resummarize` from qa Phase B (`docs/quality/reports/2026-11-26-evaluation-analyst-group-ci-build.md`) was merged. It has since been run and is reported in `docs/reports/2026-11-26-fleurs-run.md`. None of N1–N3 changes a TVSpeech figure: N1 (an `out` path inside the run folder is not refused) did not occur, since the re-summary was written under `data/results/`; N2 (settings read from `summary.json` only) does not bite, since `summary.json` and `run_manifest.json` agree on 0.02, 0.5, 1,000 and 20261121; N3 (`\d` matches non-ASCII digits) does not bite, since all 570 TVSpeech ids are ASCII.
- **No audio was re-run, and no setting, constant or code was changed.** The group CIs come from the read-only re-summary; the analysis in §§4–8 beyond `summary.json` was computed read-only from the run files by `analyze_run.py` and `silver_group_ci.py` (git-ignored, see Provenance). Nothing under `data/runs/` was written.
- **v3 changes text only.** It adds the 0005 §4 / §6.5 markers and the `variant_best` counts. The counts were computed read-only from `scores.jsonl` with the new `eval.variants` module, and nothing under `data/runs/` was written. No run was re-made and no figure changed. The listening check of 0005 §1 is not part of this version.
- **v4 changes text only.** It adds §10 from the user's filled listening list, which was read, not edited (Provenance). No run was re-made, nothing was re-scored, nothing under `data/runs/` was written, nothing was downloaded, and no figure changed.

## 10. Listening check

Added in v4 (0005 §1). The source is the listening list `docs/reports/2026-11-26-listening-list.md` as filled in by the user and reported on 2026-12-02 (Provenance, "Listening list"). This section covers its items 14–19: the six spans of §6.1 B, where the combined scorer (CTC-decided on all six) picks digit and the silver label is cardinal. They are also the six combined silver errors of §4.

**Listening is evidence on a small set, not a relabelling** (0005 §1). **No rate, Δ, CI or count anywhere else in this report changed because of it.** The heard labels are not a second label: no accuracy is recomputed with them.

How to read the table:
- Item, clip, span, span text, time, deciding scorer, the method's pick and the silver label are copied from the listening list. The method's pick is the combined winner (§6.1 B).
- **Heard** and **Notes** are the user's text, copied character for character from the list.
- Where a Notes field still holds the list's placeholder `______`, the table says *no note*. The user left no note there, and none was added.

| Item | Clip | Span | Span text | Time (s) | Deciding scorer | Method's pick | Silver label | Heard | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 14 | NpKmGZ0nZWg_780384_806464 | s2 | เจ็ดสิบเจ็ด | 23.18–23.96 | CTC | digit | cardinal | cardinal | *no note* |
| 15 | NDR985mXdBY_2189552_2219168 | s3 | เจ็ดพันสองร้อยยี่สิบสี่ | 9.50–11.74 | CTC | digit | cardinal | cardinal | The span in the transcript is already the answer. |
| 16 | pE1Dza6ezMU_1010912_1033376 | s1 | ปีสองพันห้าร้อยห้าสิบห้า | 4.44–5.94 | CTC | digit | cardinal | cardinal | The span in the transcript is already the answer. |
| 17 | pE1Dza6ezMU_1644640_1672256 | s0 | พฤษภาสองพันห้าร้อยสามสิบห้า | 7.76–10.62 | CTC | digit | cardinal | cardinal | The span in the transcript is already the answer. |
| 18 | pE1Dza6ezMU_1786976_1814048 | s0 | ปีสองพันห้าร้อยสามสิบเจ็ด | 18.32–20.84 | CTC | digit | cardinal | cardinal | The span in the transcript is already the answer. |
| 19 | pE1Dza6ezMU_1837744_1864160 | s1 | พฤษภาสองพันห้าร้อยสามสิบห้า | 9.32–11.42 | CTC | digit | cardinal | cardinal | The span in the transcript is already the answer. |

Item 15 is the second occurrence of 7,224 in its clip (s3); the first (s2) was not on the list.

**Tally** (6 spans, not a random sample):
- The Heard field is "cardinal" on all 6.
- Against the silver label (cardinal on all 6): the same on 6 of 6.
- Against the method's pick (digit on all 6, CTC-decided): different on 6 of 6.
- The decoder, which did not decide these spans, picks cardinal on all 6 (ΔDEC +8.97 to +21.59; §6.1 B), the same as the Heard field.
- No item has the Heard field "digit", "unclear" or a variant name.
- Notes. 5 of the 6 items (15–19) have the same note, quoted in the table. Item 14 has *no note*.
- Per the user's clarification below, the note on items 15–19 is not a statement about what was heard. It says that listening was not needed. The Heard field on those items is still "cardinal", as on all six.
- So on items 15–19 the Heard field rests on the transcript's written reading, which is the silver label itself. "The same on 6 of 6" against the silver label is therefore not independent evidence for those five items. Only item 14 is outside the clarification.

**User's clarification of 2026-12-02** (items 15–19, asked what the note "The span in the transcript is already the answer." means; the user's answer, verbatim): "Item was unnecessary". The option the user chose read: "Listening wasn't needed, because the transcript already writes the reading out in words." The notes in the table are left as written.

**What this does not change.**
- Silver accuracy (§4), win rates and means (§3), the prior check (§5), the cross-checks (§6) and the calibration evidence (§7) are as in v3. The six spans were already counted as combined errors against the silver label in §4, and they still are.
- The silver label is still the transcript's reading. Listening on these six spans does not turn it into ground truth for the other spans.

**Limitations of this check.**
- **Small and selected.** 6 of the 463 main spans, chosen because the combined scorer and the silver label disagree there, not at random. Nothing here estimates how often the silver label or the method is right on other spans.
- **One listener.** The user filled in every item. There is no second listener and no agreement measure.
- **Not blind.** The list showed the method's pick, the silver label, the scores, both main readings and the transcript, which spells each of these numbers in Thai words, next to each Heard field.
- **Clustered.** Four of the six (items 16–19) come from one source video, `pE1Dza6ezMU` (§4).
- **Times** are the union window W of the main pair, not each candidate's own alignment (listening list, "How the times were derived").
