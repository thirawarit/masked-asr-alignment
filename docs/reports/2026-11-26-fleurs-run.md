# FLEURS full run, 2026-11-26 (final)

- Status: **Final** (v4, 2026-12-02), after the user's listening notes (0005 §1).
  - v4 adds §10, "Listening check": the user's notes on listening items 1–13, quoted verbatim, the user's clarification of 2026-12-02 on item 6, and a short factual tally. It adds the filled listening list to Provenance and pointers to §10 in §6.1 G, §7, §8 and §9. **No figure changed**: no rate, Δ, CI or count in §§1–8 moved.
  - v3 (2026-11-27) adds the 0005 §4 and §6.5 report markers: the `## Provenance` run blocks with full hashes, `## Dropped clips` (the list moved there from §1), the `Prior check:` line (§5) and the exact caveat sentences (`## Caveats`). It records the 0005 §3 variant rule as adopted and adds the `variant_best` counts (§7). **No figure changed.**
  - v2 (2026-11-26) was fix round 1 after qa Phase B (`docs/quality/reports/2026-11-26-evaluation-analyst-fleurs-run.md`, fail on B1, wording only). It changed wording, labels and printed hashes only; no number changed.
- Author: evaluation-analyst
- Scope: Stage 5 step 2.
  - A TVSpeech gate run at the current commit (§5). It reproduces the recorded TVSpeech run bit for bit.
  - A **full FLEURS run** (1,447 kept clips) with the fixed settings.
- Spec: 0001 (Accepted), as amended by 0002 (Accepted; decisions A–G), clarified by 0003 (Accepted), amended by 0004 (Accepted; decisions 1–4, §3, §4, §5) and by 0005 (Accepted; §3, §4, §6).
- **FLEURS has no labels.** Its transcripts use Arabic digits, so the true reading is unknown. Every FLEURS result here is reported **without ground truth** (0001 §2). This report has no silver accuracy; §4 explains what replaces it.
- **TVSpeech and FLEURS are never pooled** (0001 §8). TVSpeech figures appear only in §5 (the gate) and in the secondary variant table (§7), each in its own row.
- Labels: `[INTERPRETATION]` marks a reading beyond the numbers; `[ASSUMPTION]` marks anything inferred.

## Provenance

This report names three runs. All three folders are git-ignored and were only read for this report.
- the FLEURS run;
- the TVSpeech gate run, whose prior check gates the FLEURS results (0002 change 6; §5);
- the recorded TVSpeech run, which the gate run reproduces (§5). It was compared, not changed: its four files have the same sha256 before and after this work.

The FLEURS run and the gate run share commit 10b351a, the base of branch `evaluation-analyst/fleurs-run`. No commit was made on that branch before both runs finished.

v4 also reads one file that is not a run: the user's filled listening list, the source of §10 ("Listening list" below).

### FLEURS run
- Run id: `20261126-fleurs-full-10b351a`
- Commit: `10b351abee7eee3e0fc2e2276fe7f3284a9bca56`
- Settings: eps=0.02, eps_dec=0.5, leak_threshold=0.5, n_resamples=1000, seed=20261121
- Folder: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/runs/20261126-fleurs-full-10b351a/` (`git_dirty: false`)
- sha256 scores.jsonl: 6527f21b45c8002df3d4de1c5f49d321437c37d1c1d146837537a0c39e06f989
- sha256 summary.json: d8fd51553b22cd1900952301a1afcf76addebf0f9bed735e104c8edad258bce3
- sha256 run_manifest.json: a75c4b9d8f0e2f779de1262a0fe9dcd26f6b7b4e04b0d9502a270b29f2506e5a
- sha256 exclusions.jsonl: 30a5637e566e8c7af9c151c3204db6a5c35edfb0d74f546f2c2dec1fbbc83103

### TVSpeech gate run (§5)
- Run id: `20261126-tvspeech-full-10b351a`
- Commit: `10b351abee7eee3e0fc2e2276fe7f3284a9bca56`
- Settings: eps=0.02, eps_dec=0.5, leak_threshold=0.5, n_resamples=1000, seed=20261121
- Folder: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/runs/20261126-tvspeech-full-10b351a/` (`git_dirty: false`)
- sha256 scores.jsonl: 28412ff1bb756a48359d18e6cb700e5b493c3a98c107ce7a67bbff740705175b
- sha256 summary.json: 9376c610a0e8082d9390152b09f0583f15ed9945179edacf452e9ad9ab22bce6
- sha256 run_manifest.json: 6197ad7056c0843a2b1a20a0495bdde43e1b44d7d224109c297473b715dd9116
- sha256 exclusions.jsonl: 724c5e5619dcf7bf8fcfda2b0fa5d1551be74da846cf2de608ba79bc3405ec82
- Its `scores.jsonl` and `exclusions.jsonl` are byte-identical to the recorded run's below.

### Recorded TVSpeech run (compared in §5, not changed)
- Run id: `20261125-tvspeech-full-b69f3be`
- Commit: `b69f3be692a65be53de070b046a0ca24ea0ad694`
- Settings: eps=0.02, eps_dec=0.5, leak_threshold=0.5, n_resamples=1000, seed=20261121
- Folder: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/runs/20261125-tvspeech-full-b69f3be/` (`git_dirty: false`)
- sha256 scores.jsonl: 28412ff1bb756a48359d18e6cb700e5b493c3a98c107ce7a67bbff740705175b
- sha256 summary.json: c3e3f98607d133019a2ed0fd0aaf737a92b9baf6490850d92ce435e8ac2261be
- sha256 run_manifest.json: d05d0a2a9a7d6482c99325821baf03e6a2afe4b0727f32bda1a6cfb8c8a28bcd
- sha256 exclusions.jsonl: 724c5e5619dcf7bf8fcfda2b0fa5d1551be74da846cf2de608ba79bc3405ec82

### Derived files and manifests (git-ignored; all scripts are read-only on the run folders)

| Item | Value |
|---|---|
| FLEURS derived results | `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/results/20261126-fleurs-full-10b351a/`, holding three items. `analysis.json` (sha256 `1b805e74c7e54219e550f2c60c5b498d3c397c7634852de985c442f5ae1bb4e7`) comes from `analyze_fleurs.py` (`8063a8011b2c555dc4e19aabf325d3a5622c70e0a17c822a87cb0070f4599e96`). `extra.json` (`16b2208cba4a2b05f9e99591ff2b522a5eda8a10819089fc13c990dd0ec715a0`) comes from `extra_fleurs.py` (`a59293b4f4d0f5304322291cbeb22b516fcaf4b83f8769320717c7ac30e225b0`). The third is `fleurs-run.log`. |
| TVSpeech derived results | `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/results/20261126-tvspeech-full-10b351a/`, holding three items. `compare_vs_b69f3be.json` (`a0b60d9a61d10698e8e23bb8827946b5b9d415b2d9c40fd98218da05be871715`) comes from `compare_runs.py` (`648a9e635caf3f2ab0bf2782091d852ad78201a165d391364ffcf47e75d896e7`). Then `analysis.json` (`b2706af8c4a543325cbb9c6deeee1687252da8b5596a65bd974b95ca63cf69ee`) and `tvspeech-run.log`. v2 printed the `compare_vs_b69f3be.json` hash shortened, with a wrong last four characters (`…5715`). The file was last written at 18:14 on 2026-11-26, before the v2 report, so the shortened value was a copying error. The full value above is the file's. v1 and v2 also printed the gate run's `run_manifest.json` hash wrongly, as `…6116`; the file's hash ends `…dd9116`, and the gate run block above gives the full value. |
| Manifests | FLEURS `data/interim/manifests/fleurs_th_th.jsonl`, sha256 `bd40b83712c927cd43f3b3e80111e5af0047f8967c68c482abd6d514a4c4b9d3` (as recorded in `run_manifest.json`); TVSpeech `data/interim/manifests/tvspeech.jsonl`, sha256 `49fedfd8ee26e21f81feb51e5d84279c472b374019e41ff81204eceefa2228cd` (unchanged since the recorded run) |
| `variant_best` counts (§7, v3) | computed read-only with `masked_asr_alignment.eval.variants.summarize_variant_best` (branch `evaluation-analyst/variants-and-report-format`) from the FLEURS and gate-run `scores.jsonl`, with each run's eps and eps_dec. The recorded `summary.json` files predate 0005 and have no `variant_best` section. Nothing under `data/runs/` was written. |

### Listening list (the source of §10; not a run, read only)
- File: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/docs/reports/2026-11-26-listening-list.md`, the main checkout's working copy, as filled in by the user. The user reported it on 2026-12-02: "I just updated @docs/reports/2026-11-26-listening-list.md with my answers."
- The user's edits were **not committed** when v4 was written. The version committed on main (at 27b5dfa) still has every Heard field blank. v4 quotes the working copy, which was only read, not edited.
- **Content anchor: git blob id `e47799105ec1b6234fa612821cd5139a12280402`** (`git hash-object` on the working copy after the user saved the Status-line edit on 2026-12-02; size 52,198 bytes). The merge helper commits this file on main, unchanged, before this branch is merged (the user agreed: "Sure."). The committed file then has this blob id.
- The earlier version, blob `8bbfb45abe6c3e5158d3566d2e9a94c130a28465` (52,188 bytes), is the one §10 was first written from. It differs from the anchor only in line 3, the Status line, which the user changed to "filled in by the user, 2026-12-02". Restoring that one line in the anchor's content gives blob 8bbfb45 exactly (checked). Every Heard and Notes line §10 quotes is the same in both versions.
- Compared with the version committed at 27b5dfa, the anchor differs in the Status line, the 19 **Heard:** lines and the 6 **Notes:** lines (26 lines; `git diff --no-index`).
- Its sha256 is deliberately **not printed here**: the lead chose the blob id as the anchor (2026-12-02). The report-format check RPT-16 accepts a printed sha256 only for files under the data root's `runs/`, `results/` or `interim/manifests/`, and it stays unchanged.

## Dropped clips

13 FLEURS clips were dropped as longer than 30 s (0001 decision 4). The ids come from `fleurs_th_th.meta.json`, and the FLEURS run manifest's `dropped_clip_ids` lists the same 13. Neither TVSpeech run dropped a clip.

| Clip id | Duration (s) |
|---|---|
| test/15562179679913201884.wav | 34.56 |
| test/3780780496767811701.wav | 35.16 |
| test/6450064256384594724.wav | 30.36 |
| test/396815045725419819.wav | 37.68 |
| test/7978334306492306763.wav | 32.64 |
| test/9935708754390703183.wav | 33.96 |
| test/14585874738151142636.wav | 32.34 |
| test/7401286830660594704.wav | 35.94 |
| test/15703408259483600465.wav | 35.10 |
| test/15993691600439987424.wav | 46.56 |
| dev/6290422799207530169.wav | 40.74 |
| dev/11014863724103936460.wav | 35.40 |
| dev/7895131638469338603.wav | 31.02 |

## Caveats

These are the fixed sentences of 0005 §4. This report also carries the two TVSpeech sentences, because it relies on the TVSpeech gate run (0005 §6.4). §8 gives the details.
- TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated.
- TVSpeech and FLEURS results are never pooled.
- FLEURS results are reported without ground truth.
- Sentence-id grouping does not cover shared speakers or articles.
- Whether the model was trained on FLEURS is not stated.
- Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech cannot be ruled out.

## 1. Setup

| Item | Value |
|---|---|
| Commands | TVSpeech: `uv run --frozen python -m masked_asr_alignment.eval.run --manifest <main>/data/interim/manifests/tvspeech.jsonl --out <main>/data/runs/20261126-tvspeech-full-10b351a`. FLEURS: `… --manifest <main>/data/interim/manifests/fleurs_th_th.jsonl --out <main>/data/runs/20261126-fleurs-full-10b351a --prior-check-summary <main>/data/runs/20261126-tvspeech-full-10b351a/summary.json`. Both ran with `MASKED_ASR_DATA_DIR=<main>/data`, `MASKED_ASR_MODELS_DIR=<main>/models`, `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`, from the clean worktree at 10b351a, under `/usr/bin/time -l`. |
| Model A | `typhoon-ai/typhoon-whisper-medium` @ `945a87c38a2a6390e43dbca1d09c060fd4c00bc2` (model.safetensors sha256 `8c67f6fa…d95c`); `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a6988bc2f5fad6435632efba487e79e986c` (head.safetensors sha256 `54abecd9…7c12`). The sha256 values are copied from the local download records, not recomputed. fp32 on MPS. |
| FLEURS data | `google/fleurs` th_th test + dev @ `70bb2e84b976b7e960aa89f1c648e09c59f894dd`, licence CC-BY-4.0. 1,460 source clips; **1,447 kept** (test 1,011, dev 436); **13 dropped** as longer than 30 s (0001 decision 4; listed in Dropped clips). All 1,447 were selected (`n_selected` = `n_manifest`). |
| TVSpeech data (gate run, §5) | `typhoon-ai/TVSpeech` test @ `b5cca17eb2933e96badabb96531545ed1f1bc318`, 570 clips, all selected. **Credit:** TVSpeech, by the Typhoon team (`typhoon-ai`), described in "Typhoon ASR Real-time: FastConformer-Transducer for Thai Automatic Speech Recognition" (arXiv:2601.13044). **Licence: "CC-BY", version unknown**: the Hub card gives no version (0001 §2). Non-commercial research use is unaffected. |
| Settings (**fixed**, 0004 decisions 1 and 2) | ε = **0.02** nats/frame; ε_dec = **0.5** nats/span; leak threshold **0.5**; prior-gap limit 10 points. Both runs recorded these values in `summary.json` and `run_manifest.json`. They were not changed after the FLEURS run. |
| CIs | 95 % percentile bootstrap, 1,000 resamples, seed **20261121**. **Clip CI** (main, 0001 §8) resamples clips. **Group CI** (second, 0004 decision 3) is a cluster bootstrap over `fleurs_sentence_id` (0004 §3) with the same resamples and seed. A group CI is **undefined when its row has fewer than 10 groups** (0004 §5.1). The count that gates it is the number of groups holding the spans the statistic uses (0004 §5.2): `n_groups` for win rates, `n_groups_ctc` for mean Δ, `n_groups_decoder` for mean ΔDEC. The group count is always shown. |
| Runtime, FLEURS | Driver clock (`time.perf_counter`, `summary.json` `timing`): **340.3 s**, of which model load 3.8 s. 264 aligned clips: mean 1.27 s, median 0.79 s, max 10.44 s per clip. **Wall time for the command was 5,889 s** (`/usr/bin/time`; start 18:15:12, files written 19:53:21). The process used only 27.3 s of CPU (22.3 user, 5.0 sys), so the extra ~5,550 s was not computation. Probably the machine slept during the run `[ASSUMPTION]`: on macOS, `perf_counter` does not advance during sleep, while wall time does. The log has no warnings apart from the one vocabulary skip. |
| Runtime, TVSpeech gate run | 267.0 s wall; driver 265.1 s, of which model load 12.4 s; 198 aligned clips, mean 1.27 s, median 1.03 s, max 6.18 s per clip |
| Peak memory | Maximum resident set size: FLEURS 0.81 GB, TVSpeech 1.66 GB (`/usr/bin/time -l`). This counts CPU-side memory only. **MPS (GPU) allocations were not measured.** |
| Clip errors | 0 in both runs. Both exited with code 0. |
| Tests | `uv run --frozen pytest` at 10b351a in this worktree: **684 passed, 19 skipped** (model gate off), as expected for the 703-item suite |

## 2. Spans, exclusions and flags

Clips: 1,447 in the manifest.
- 1,161 have no number span.
- 21 have only single-digit spans, which are never scored.
- 1 is skipped by the §3.6 vocabulary check: `test/16831203281781410348.wav`, the ½ ¾ clip that 0003 decision 6 keeps skipped (2 plain spans).
- **264 clips are scored** (test 199, dev 65). 248 clips contribute to the main win rate.

| | price | time | phone | date | plain | overall |
|---|---|---|---|---|---|---|
| Spans found (scored + single-digit + vocab skip) | 6 | 21 | 0 | 112 | 316 | 455 |
| Single-digit, never scored (0002 cl. 4) | 0 | 0 | 0 | 3 | 75 | 78 |
| Vocabulary skip (½ ¾ clip) | 0 | 0 | 0 | 0 | 2 | 2 |
| **Scored spans** (clips) | 6 (6) | 21 (15) | 0 | 109 (94) | 239 (176) | 375 (264) |
| `latin_adjacent`, out of the main rate | 0 | 6 | — | 5 | 12 | 23 |
| **Main spans** (clips) | 6 (6) | 15 (12) | 0 | 104 (89) | 227 (168) | 352 (248) |
| Sentence groups holding main spans: all / CTC-decided / decoder-decided | 2 / 0 / 2 | 4 / 0 / 4 | 0 | **30** / 15 / 19 | 57 / 41 / 37 | 84 / 49 / 57 |
| `digit_leak` (decoder decides) among scored | 6 | 21 | — | 57 | 118 | 202 |
| Decoder-decided among main | 6 | 15 | — | 57 | 117 | 195 |
| CTC-decided among main | 0 | 0 | — | 47 | 110 | 157 |
| `bpe_cross` (decoder uses the sentence CE) | 0 | 9 | — | 0 | 15 | 24 |
| `multi_span` | 3 | 15 | — | 48 | 154 | 220 |
| Ties (main) | 0 | 0 | — | 0 | 3 (CTC) | 3 |

The spans found per format (6 / 21 / 0 / 112 / 316) equal the thai-number-builder dry-run counts recorded in 0003.

Other counts, all overall: 0 approximations (a TVSpeech-only rule); 0 `decoder_too_long`; 0 variants over the token limit; 0 `candidate_error`; 0 `clip_error`.

`bpe_cross` share (0002 cl. 9, 13):
- overall: 24 / 375 = 6.4 % of all scored spans, and 20 / 202 = 9.9 % of `digit_leak` spans;
- time: 9 / 21 = 42.9 % both ways;
- plain: 15 / 239 = 6.3 % and 11 / 118 = 9.3 %;
- price and date: 0.

**Phone: no data.** Price (6 spans, from 2 sentences) and time (15 main spans, from 4 sentences) are too small for any group CI.

**Leak posterior.** The distribution over the 375 scored spans:
- 86 below 0.15, **204 between 0.15 and 0.88**, and 85 at 0.88 or above;
- 202 are above the 0.5 threshold; the median is 0.57.

Time spans are almost all high: 19 of 21 are at 0.88 or above. As on TVSpeech, the distribution does not split into two groups. The threshold was fixed before this run (0004 decision 1) and was not revisited.

## 3. Win rates and mean differences (main spans; ties count half)

Each figure has two 95 % CIs (seed 20261121, 1,000 resamples):
- **Clip CI** resamples clips. It is the main CI (0001 §8).
- **Group CI** resamples FLEURS sentence ids (0004 decision 3). The number in parentheses is the group count g, and the CI is undefined when g < 10 (0004 §5.1).

The digit win rate is 1 − the cardinal rate, and both of its CIs are the mirror of the cardinal CIs. **No result here is checked against a label** (0001 §2).

| Format | n main (clips) | Cardinal win rate | Clip CI | Group CI (g) | Digit win rate | Clip CI | Group CI (g) | Cardinal rate, CTC-decided (n) | Cardinal rate, decoder-decided (n) |
|---|---|---|---|---|---|---|---|---|---|
| price | 6 (6) | 1.000 | [1.000, 1.000] | undefined (2) | 0.000 | [0.000, 0.000] | undefined (2) | — (0) | 1.000 (6) |
| time | 15 (12) | 0.933 | [0.786, 1.000] | undefined (4) | 0.067 | [0.000, 0.214] | undefined (4) | — (0) | 0.933 (15) |
| phone | 0 | no data | | | no data | | | — | — |
| date | 104 (89) | 0.904 | [0.843, 0.953] | [0.838, 0.962] (30) | 0.096 | [0.047, 0.157] | [0.038, 0.162] (30) | 1.000 (47) | 0.825 (57) |
| plain | 227 (168) | 0.985 | [0.968, 0.996] | [0.960, 1.000] (57) | 0.015 | [0.004, 0.032] | [0.000, 0.040] (57) | 0.968 (110) | 1.000 (117) |
| **overall** | 352 (248) | **0.959** | **[0.937, 0.979]** | **[0.931, 0.980] (84)** | **0.041** | **[0.021, 0.063]** | **[0.020, 0.069] (84)** | 0.978 (157) | 0.944 (195) |

No CI, clip or group, has a skipped resample (every `*_ci_skipped` and `*_group_ci_skipped` is 0).

**Where the digit wins are.** The main rate has 13 digit wins and 3 ties among 352 spans:
- 10 date spans, all decoder-decided years;
- 1 time span (decoder);
- 2 plain spans (CTC), both "403".

All 13 are listed in §6.1 G.

Mean differences are each computed over their own scorer's spans (0002 cl. 8). Positive means cardinal wins, and the two are never added together. The group count gates each CI:
- mean Δ: sentence ids with CTC-decided spans (`n_groups_ctc`);
- mean ΔDEC: sentence ids with decoder-decided spans (`n_groups_decoder`). 0002 cl. 14 (at least 10 decoder-decided spans) also applies.

| Format | Mean Δ (CTC, nats/frame) | Clip CI | Group CI (g) | Median Δ | n CTC | Mean ΔDEC (nats/span) | Clip CI | Group CI (g) | Median ΔDEC | n decoder |
|---|---|---|---|---|---|---|---|---|---|---|
| price | no CTC span | | undefined (0) | | 0 | 22.27 | undefined (n < 10, 0002 cl. 14) | undefined (2; n < 10) | 21.45 | 6 |
| time | no CTC span | | undefined (0) | | 0 | 25.23 | [15.82, 32.59] | undefined (4) | 30.39 | 15 |
| phone | no data | | | | 0 | no data | | | | 0 |
| date | 1.047 | [0.824, 1.276] | [0.748, 1.365] (15) | 0.909 | 47 | 13.74 | [11.26, 15.78] | [11.64, 15.87] (19) | 17.14 | 57 |
| plain | 3.034 | [2.530, 3.545] | [2.188, 3.789] (41) | 2.147 | 110 | 14.05 | [13.20, 14.95] | [12.74, 15.48] (37) | 13.84 | 117 |
| **overall** | **2.439** | **[2.041, 2.857]** | **[1.832, 3.030] (49)** | 1.640 | 157 | **15.07** | **[13.85, 16.30]** | **[13.43, 16.96] (57)** | 14.71 | 195 |

Where both CIs are defined, the group CI is wider than the clip CI at both ends, with one exception: the lower end of the date mean ΔDEC (11.64 against 11.26). No defined CI includes 0, so every defined mean favours cardinal for both scorers.

**How much the group CI widens** (width of the group CI over the width of the clip CI, minus 1):

| Statistic | Overall | Plain | Date |
|---|---|---|---|
| Win rate | +19 % | +45 % | +13 % |
| Mean Δ | +47 % | +58 % | +36 % |
| Mean ΔDEC | +44 % | +57 % | −6.5 % (narrower) |

For the means, the sentence-level CIs are about 36–58 % wider than the clip CIs (overall mean Δ +47 %, mean ΔDEC +44 %). The one exception is the date mean ΔDEC, which is 6.5 % narrower. The overall analysis rests on 84 sentence groups against 248 clips.

`[INTERPRETATION]` Most sentences have three recordings, and their winners mostly agree (§6.1 H: 107 of 119 span groups). That agreement is what makes the clip CI overstate precision: near-copies of one sentence count as separate observations. The win-rate CIs widen less, mainly because the rates are close to 1. Even the group CI covers only the dependence that the sentence id captures (§8).

Separately reported `latin_adjacent` spans: n = 23, cardinal win rate 0.565 (time 0.833 of 6; date 0.600 of 5; plain 0.417 of 12). In plain, 9 of the 12 are "802.11" in an IEEE standard name, read next to Latin letters.

## 4. No silver accuracy on FLEURS: what is reported instead

FLEURS transcripts write numbers as Arabic digits, so no reading is labelled and **no accuracy can be computed** (0001 §2). The figures below describe how the scorers behave. They are not evidence that either reading is right.

**Each scorer alone, over all 352 main spans** (cardinal rate, ties half):

| Format | n | CTC alone | Decoder alone | Combined (accepted rule) |
|---|---|---|---|---|
| price | 6 | 1.000 | 1.000 | 1.000 |
| time | 15 | 1.000 | 0.933 | 0.933 |
| date | 104 | **0.654** | 0.904 | 0.904 |
| plain | 227 | 0.916 | 0.991 | 0.985 |
| overall | 352 | 0.844 | 0.963 | 0.959 |

The CTC-alone date rate is low because CTC picks digit on 35 of the 57 decoder-decided date spans (cardinal on 20, tie on 2). It picks cardinal on all 47 CTC-decided ones. These are the spans where the head writes Arabic digits and neither spelled-out candidate fits (0001 §7). See §6.1 C.

**Decoder prior (0002 risk; 0004 §4).** The silent-input preference is CE_silent(digit) − CE_silent(cardinal), computed from the recorded `dec_prior_subtracted`; positive leans cardinal.
- Over the 352 main spans: mean +4.1 nats, and 84 % lean cardinal.
- By format: date +3.0 (77 % lean cardinal), plain +4.3 (88 %), time +9.3 (80 %), price +4.6 (100 %).
- On the 195 decoder-decided spans, the decoder's winner points the same way as its silent prior on 150 (77 %).

**Prior-subtracted sensitivity** (0002 change 2; span CE minus the span CE on 1 s of silence; computed from the recorded values; it uses the span CE even for `bpe_cross` spans):

| Group (decoder-decided) | n | Cardinal rate, main | Cardinal rate, prior-subtracted | Spans that change |
|---|---|---|---|---|
| price | 6 | 1.000 | 1.000 | 0 |
| time | 15 | 0.933 | 0.900 | 1 |
| date | 57 | 0.825 | 0.781 | 5 |
| plain | 117 | 1.000 | 1.000 | 0 |
| overall | 195 | 0.944 | 0.928 | 6 |

`[INTERPRETATION]`
- On FLEURS the silent prior leans cardinal on dates (77 %). On TVSpeech dates it leaned digit (29 % cardinal; TVSpeech report §5).
- So on FLEURS dates, the decoder's cardinal winners agree with its prior, and FLEURS alone cannot separate the audio from the prior.
- The 11 decoder-decided digit winners point the other way: 9 of them win against a prior that leans cardinal (§6.1 G). For those spans, the audio-conditioned score overrode the silent-input prior. The margins are small, though: 10 of the 11 are under 3.5 nats, so a modest change in the score could reverse them.
- Subtracting the prior changes only 6 of 195 decoder-decided spans, and moves the rate by under 5 points in every format.
- The TVSpeech prior check (§5) passed, but its decoder accuracies are upper bounds (0004 §4). So the check does not show that the decoder's prior is harmless on FLEURS.

## 5. TVSpeech gate run, prior check and the FLEURS gate

**Stop rule (0002 change 6).** On TVSpeech, the decoder's silver accuracy is computed separately for digit-spoken and cardinal-spoken spans. If digit-spoken accuracy is more than 10 points below cardinal-spoken, the lead stops and brings the prior-subtracted score to the user before any FLEURS result is reported. An undefined check is also a stop. The FLEURS run reads a TVSpeech `summary.json` (`--prior-check-summary`). The FLEURS results are reportable only if all of these hold:
- that check did not flag;
- the TVSpeech run selected every manifest clip;
- eps, eps_dec, the leak threshold and the git commit equal this run's.

**Why a gate run.** The recorded TVSpeech run is at b69f3be, so its commit would not match. The full TVSpeech manifest was re-run at 10b351a with the fixed settings, into a new folder. The old folder was left untouched (same sha256 before and after).

**Reproducibility: bit-identical.** Compared with `20261125-tvspeech-full-b69f3be` (`compare_vs_b69f3be.json`):
- `scores.jsonl` is **byte-identical** (same sha256 `28412ff1…175b`): 942 records, all 8,478 float values bit-identical (maximum absolute difference 0.0), and the same record order and keys.
- Span outcomes are the same for all 470 spans: scorer, span winner, CTC sentence winner and decoder sentence winner.
- `exclusions.jsonl` is identical.
- `summary.json` equals the recorded one in every key apart from provenance (`git_commit`, `git_dirty` (false in both), `timing`) and the new `grouping_key` / `group_ci` sections. These cover the main `summary` table, exclusions, prior check and settings.
- The new `group_ci` section equals the read-only re-summary of the recorded run (`20261126-tvspeech-full-b69f3be-group-ci-707feb9/resummary.json`) in every value, e.g. the overall cardinal win-rate group CI [0.754, 0.960] (16 videos).
- `run_manifest.json` differs only in `git_commit`, `created_unix` and the new `constants.MIN_GROUPS_FOR_CI` (10).
- So every TVSpeech figure in the final TVSpeech report (`docs/reports/2026-11-25-tvspeech-run.md`) holds at 10b351a.

**TVSpeech prior check at 10b351a:**

| Group | Decoder accuracy, digit-spoken | Decoder accuracy, cardinal-spoken | Gap (points) | Flag |
|---|---|---|---|---|
| **overall** | 58 / 58 = 100 % | 404 / 404 = 100 % | **0.00** | **false** |

The same result as at b69f3be: `stop: false`, and the driver exited with code 0.

Prior check: gap 0.00 points (TVSpeech, overall decoder accuracy digit-spoken minus cardinal-spoken; limit 10), passed, in both TVSpeech runs named in Provenance and in the FLEURS run's `fleurs_report_gate` (`gap_points: 0.0`, `prior_check_flag: false`).

**FLEURS gate verdict: reportable.** `fleurs_report_gate` in the FLEURS `summary.json`:
- `reportable: true`, reason "prior check passed";
- `prior_check_flag: false`, `gap_points: 0.0`;
- `full_tvspeech_run: true` (570 / 570), `tvspeech_n_error: 0`;
- `settings_match: true`, with no mismatches.

The caveat from the TVSpeech report §5 still applies: both sides of the gap are decoder-alone accuracies, which on TVSpeech are upper bounds (0004 §4). Passing the check says little about the decoder's prior on other data (see §4).

## 6. Cross-checks

| Format | Span vs sentence agreement (deciding scorer, 0002 cl. 7, 12) | CTC–decoder agreement on clean spans (cl. 10) | Decoder-decided vs CTC sentence (information, cl. 7) | Per-character flip share (CTC) | Per-token flip share (decoder; bpe_cross excluded) |
|---|---|---|---|---|---|
| price | 6 / 6 | — (no clean span) | 6 / 6 | — | 0 / 6 |
| time | 14 / 15 = 0.933 | — (no clean span) | 14 / 15 | — | 1 / 6 = 0.167 (9 bpe_cross excluded) |
| date | 104 / 104 = 1.000 | 47 / 47 = 1.000 | 34 / 57 = 0.596 | 0 / 47 | 0 / 57 |
| plain | 224 / 224 = 1.000 | 107 / 107 = 1.000 | 102 / 117 = 0.872 | 0 / 107 | 0 / 106 (11 excluded) |
| **overall** | **348 / 349 = 0.997** | **154 / 154 = 1.000** | 156 / 195 = 0.800 | **0 / 154 = 0.000** | **1 / 175 = 0.006** (20 excluded) |

The 3 CTC ties (plain) are left out of span-vs-sentence agreement (352 − 3 = 349), of CTC–decoder agreement and of the CTC flip share (110 CTC-decided plain spans − 3 = 107). No decoder tie occurs.

Span-boundary check: 0001 §5.3 scores both candidates on the same common window W, so the boundaries cannot differ between candidates inside W. The spec sets no other boundary threshold, so no clip is flagged for this.

### 6.1 Clips for manual listening

Every disagreement is listed. FLEURS has no labels, so no row says which reading is right. "Sentence" is the `fleurs_sentence_id`, written as split/id.

**A. Span winner vs sentence winner (1).**

| Clip | Span | Format | Sentence | Span text | Span winner (decoder, ΔDEC) | Decoder sentence winner | CTC (Δ) |
|---|---|---|---|---|---|---|---|
| test/14078229348975221602.wav | s0 | time | test/1854 | 12.00 นาฬิกา | digit (−0.764) | cardinal | cardinal (+0.386) |

On this span the decoder prefers the secondary variant สิบสองจุดศูนย์ศูนย์นาฬิกา ("twelve point zero zero o'clock") to both main readings, on all three decoder measures:
- summed span CE: 2.00 against cardinal 10.98 and digit 10.22;
- mean per token: 0.074 against 0.915 and 0.365;
- sentence CE: 14.82 against 22.85 and 23.55.

CTC prefers the main cardinal: the variant's span score is 0.117 nats/frame lower, and its CTC sentence loss is 73.47 against 57.10. The two other recordings of sentence 1854 come out cardinal. `[INTERPRETATION]` The scorers disagree on whether a reading outside the main pair fits better. Only listening can tell which reading was spoken (§7).

**B. CTC vs decoder on clean spans (0).** None.

**C. Decoder-decided winner vs CTC sentence winner (information only, 39).**
- In 38 rows the decoder picks cardinal, while the CTC sentence loss (and the CTC span score) picks digit.
- In 1 row (the time span of A) it is the other way round.
- Date 23, plain 15, time 1.
- Every one of the 38 has a negative CTC Δ (−0.023 to −0.859) and a leak posterior of 0.51–1.00. This is the digit-leak case 0002 change 1 hands to the decoder.

| Clip | Span | Format | Sentence | Span text | Δ (CTC) | ΔDEC | leak p |
|---|---|---|---|---|---|---|---|
| test/14909658684599285035.wav | s0 | date | test/1712 | ปี 1966 | −0.023 | +17.67 | 0.705 |
| test/4565518365084319440.wav | s1 | date | test/1705 | 1940 | −0.318 | +23.25 | 0.998 |
| test/15406017613650860950.wav | s0 | date | test/1951 | 2545 | −0.395 | +15.72 | 0.876 |
| test/2910957518684917938.wav | s0 | date | test/1951 | 2545 | −0.169 | +15.29 | 0.835 |
| test/264271920403532634.wav | s0 | date | test/1951 | 2545 | −0.797 | +17.26 | 0.993 |
| test/6092952200925107148.wav | s0 | plain | test/1710 | 34 | −0.294 | +6.58 | 0.894 |
| test/12671448240490411287.wav | s0 | plain | test/1710 | 34 | −0.099 | +7.55 | 0.626 |
| test/15611460638424746628.wav | s0 | plain | test/1710 | 34 | −0.057 | +9.17 | 0.512 |
| test/18441790240278497643.wav | s0 | plain | test/1722 | 53 ปี | −0.046 | +12.69 | 0.669 |
| test/12859127050762065744.wav | s0 | plain | test/1722 | 53 ปี | −0.161 | +13.77 | 0.738 |
| test/7198880081116871748.wav | s0 | date | test/1986 | 1989 | −0.032 | +16.15 | 0.668 |
| test/281760377780276950.wav | s0 | date | test/1986 | 1989 | −0.137 | +12.57 | 0.923 |
| test/4159893127667636789.wav | s0 | plain | test/1733 | 78 | −0.146 | +12.34 | 0.769 |
| test/13250995615133296567.wav | s0 | plain | test/1733 | 78 | −0.272 | +12.34 | 0.980 |
| test/16588175836163644941.wav | s0 | plain | test/1733 | 78 | −0.056 | +12.28 | 0.604 |
| test/14078229348975221602.wav | s0 | time | test/1854 | 12.00 นาฬิกา | +0.386 | −0.76 (digit) | 0.980 |
| test/9330802013912971141.wav | s0 | plain | test/1924 | 45 | −0.111 | +11.01 | 0.524 |
| test/17812467920523033000.wav | s0 | plain | test/1924 | 45 | −0.184 | +12.03 | 0.819 |
| test/14239533209640528488.wav | s0 | date | test/1928 | ปี 1976 | −0.548 | +19.42 | 0.989 |
| test/10806101501042932703.wav | s0 | date | test/1928 | ปี 1976 | −0.200 | +18.56 | 0.923 |
| test/2062221283869720374.wav | s0 | date | test/1721 | ปี 1963 | −0.598 | +21.31 | 0.994 |
| test/12616329123873904527.wav | s0 | date | test/1795 | ปี 1988 | −0.383 | +17.15 | 0.992 |
| test/625734835767150111.wav | s0 | date | test/1795 | ปี 1988 | −0.427 | +17.99 | 0.985 |
| test/2301812948377857648.wav | s0 | date | test/1795 | ปี 1988 | −0.437 | +17.45 | 0.938 |
| test/11635440547585236938.wav | s0 | plain | test/1693 | 36 | −0.074 | +12.65 | 0.518 |
| test/1203709135448941309.wav | s0 | plain | test/1693 | 36 | −0.037 | +11.84 | 0.538 |
| test/12707438777625535418.wav | s0 | date | test/1723 | ปี 1889 | −0.392 | +19.33 | 0.947 |
| test/5528238473576274343.wav | s0 | date | test/1723 | ปี 1889 | −0.094 | +17.26 | 0.759 |
| test/5066595388534848005.wav | s0 | date | test/1723 | ปี 1889 | −0.208 | +19.86 | 0.865 |
| test/13402275886331267961.wav | s0 | date | test/1704 | 2533 | −0.052 | +17.14 | 0.742 |
| test/187397638585967313.wav | s0 | date | test/1704 | 2533 | −0.217 | +16.18 | 0.862 |
| test/7884330284273991267.wav | s0 | date | test/1765 | ปี 1537 | −0.339 | +18.15 | 0.971 |
| test/3482901758251708244.wav | s0 | date | test/1765 | ปี 1537 | −0.598 | +20.12 | 0.982 |
| test/1255209545473284304.wav | s0 | date | test/1765 | ปี 1537 | −0.859 | +20.96 | 0.993 |
| dev/13704124003915594914.wav | s0 | date | dev/1593 | ปี 1767 | −0.463 | +18.57 | 0.992 |
| dev/10252514169784354608.wav | s0 | plain | dev/1586 | 36 | −0.200 | +13.55 | 0.846 |
| dev/8598253463743658468.wav | s0 | plain | dev/1586 | 36 | −0.160 | +14.06 | 0.665 |
| dev/357553323988549481.wav | s0 | plain | dev/1586 | 36 | −0.165 | +13.93 | 0.812 |
| dev/11555971850497993445.wav | s4 | date | dev/1637 | 1789 | −0.036 | +18.33 | 0.799 |

**D. Decoder per-token flip (1).** test/11067082515718647802.wav / s1, time, "60 นาที" (sentence test/1773): the span sum and the sentence CE pick cardinal (ΔDEC +3.34), but the mean per token picks digit. CTC also picks cardinal (Δ +0.655).

**E. Ties (3, all CTC, plain).** In all three the decoder and both sentence losses pick cardinal.

| Clip | Span | Sentence | Span text | Δ | ΔDEC | leak p | bpe_cross |
|---|---|---|---|---|---|---|---|
| test/1372641388311030139.wav | s0 | test/1685 | 35 | +0.013 | +12.84 | 0.475 | yes |
| test/15916546688979718162.wav | s0 | test/1685 | 35 | +0.011 | +12.93 | 0.362 | yes |
| test/3117183892276468059.wav | s0 | test/1693 | 36 | −0.000 | +12.44 | 0.272 | no |

**F. `latin_adjacent` spans (23, reported separately):**
- test/14262552146991454014 s0, test/10965445226580523202 s0, test/695240803406300267 s0 (802.11, sentence 1811);
- test/15298136058969746570 s0, test/10298102842969090649 s0 (2006, sentence 1927);
- test/11680366317603556742 s0, test/17813880791644851799 s0, test/1666035585983695018 s0 (16, sentence 1736);
- test/651506126680900954 s0, s1, s2 and test/8683054838905162221 s0, s1, s2 (802.11, sentence 1850);
- test/12537282641170654080 s0, s1, test/4308069913374338032 s0, s1, test/2139244420629869820 s0, s1 (06.30 and 07.30 นาฬิกา, sentence 1730);
- dev/8233621486385208787 s0, dev/12428033850773246475 s0, dev/7818322566442703624 s0 (1995, sentence dev/1655).

(All ids end in `.wav`.)

**G. Digit winners in the main rate (13).** FLEURS has no labels, so these are the spans where the method claims a digit reading; they are worth listening to first.
- "Silent lean" is CE_silent(digit) − CE_silent(cardinal); positive means the decoder's silent prior leans cardinal.
- All 11 decoder-decided margins are under 10 nats (10 of 11 under 3.5 nats). Over all 57 decoder-decided date spans, the median ΔDEC is +17.1.

| Clip | Span | Format | Sentence | Span text | Scorer | Δ (CTC) | ΔDEC | leak p | Silent lean |
|---|---|---|---|---|---|---|---|---|---|
| test/3472137306956782480.wav | s0 | date | test/1712 | ปี 1966 | decoder | −1.051 | −0.77 | 0.518 | +1.53 |
| test/14380183912220461756.wav | s1 | date | test/1705 | 1940 | decoder | −1.649 | −2.87 | 0.998 | +7.68 |
| test/2934829104495491554.wav | s1 | date | test/1705 | 1940 | decoder | −1.585 | −2.75 | 0.992 | +7.68 |
| test/7958544032156726211.wav | s0 | date | test/1986 | 1989 | decoder | −0.984 | −3.44 | 0.823 | −2.82 |
| test/10238045899288506400.wav | s0 | date | test/1988 | 1920 | decoder | −1.439 | −9.21 | 0.992 | +3.03 |
| test/14078229348975221602.wav | s0 | time | test/1854 | 12.00 นาฬิกา | decoder | +0.386 | −0.76 | 0.980 | +23.36 |
| test/11957172548473900093.wav | s0 | date | test/1749 | ปี 1940 | decoder | −0.495 | −1.42 | 0.863 | +0.74 |
| test/16928976584164368169.wav | s0 | date | test/1749 | ปี 1940 | decoder | −0.834 | −1.17 | 0.880 | +0.74 |
| test/18006633090076958133.wav | s0 | date | test/1928 | ปี 1976 | decoder | −1.825 | −1.49 | 1.000 | +3.70 |
| test/11961264386618792363.wav | s0 | date | test/1721 | ปี 1963 | decoder | −1.420 | −1.39 | 0.995 | +2.58 |
| test/14013190948028316425.wav | s0 | plain | test/1805 | 403 | CTC | −0.474 | −6.46 | 0.098 | +3.53 |
| test/4897025022696049964.wav | s0 | plain | test/1805 | 403 | CTC | −0.626 | −5.60 | 0.172 | +3.53 |
| dev/6627820026240552118.wav | s0 | date | dev/1593 | ปี 1767 | decoder | −1.612 | −3.38 | 0.974 | −3.96 |

In all 13, both sentence losses agree with the span winner, except the time span (A).

The user's listening notes on these 13 spans are quoted in §10 (added in v4). They change no figure in this section.

**H. Repeated readings of one sentence: do the winners agree?** (descriptive; FLEURS has several recordings per sentence, 0004 §3)
- A "span group" is one span (same sentence id, span id and text) across its recordings.
- 119 span groups have 2 or more main recordings (114 × 3, 5 × 2). In 107 of them (89.9 %) every recording has the same winner.
- In the other 12, recordings of the same sentence get different winners:
  - 8 year spans, one recording or two coming out digit: sentences 1712, 1705, 1986, 1988, 1749, 1928, 1721 and dev/1593;
  - 12.00 นาฬิกา (1854);
  - 403 (1805), where 2 of 3 are digit;
  - 35 (1685) and 36 (1693), each with CTC ties.

`[INTERPRETATION]` Every digit winner in G sits in a sentence where at least one other recording came out cardinal. That fits different readers choosing different readings of the same written number, and it also fits scorer noise on small margins. Listening is the only way to tell them apart. Whether the recordings come from different speakers is not known (FLEURS publishes no speaker id, 0004 §3).

## 7. Secondary variant table (PLAN-08; 0001 §4)

The variant scores **are recorded** in `scores.jsonl`: one record per variant, with every raw value, scored on the main pair's window W (0002 cl. 5). This table is built from them, read-only, and is kept **out of the main win rate**. In v2 the comparison rules below were mine `[ASSUMPTION]`, because 0001 §4 gave no format (PLAN-08). At Gate 4 the user accepted them ("Accept, and add a flag (Recommended)"), and they are now 0005 §3.1, with the lead's clarifications in 0005 §6.1–6.2. v3 therefore drops the label. The rules:
- Each cardinal-family variant (`cardinal_mong`, `cardinal_nalika`, `cardinal_jud`, `cardinal_o`, `cardinal_nueng`) is compared with the main **cardinal** reading of its span. Every variant in these two runs is cardinal-family.
- The digit-family variant `digit_o` (phone, 0 read โอ) is compared with the main **digit** reading. No such record exists yet.
- "Beats" uses the span's deciding scorer and its tie threshold:
  - CTC: variant span score minus main span score > ε;
  - decoder: main CE minus variant CE > ε_dec. The sentence CE is used for `bpe_cross` spans (0002 change 4).
  - A margin exactly equal to ε or ε_dec is a tie, not a variant win (0005 §6.2).
- The crossing rule (0005 §6.1; 0002 cl. 16): if **any** of the three readings (the variant, the main cardinal, the main digit) has a token crossing the span edge, every comparison for that variant uses the sentence CE.
  - v2 stated the rule for the variant and the main reading it is compared with. The two readings give the same result here.
  - FLEURS: 18 variant records sit on a span where the main cardinal (their paired reading) crosses, and 12 of them cross themselves. No main digit crosses on a span with a variant. TVSpeech: nothing crosses on either variant's span. So no case has only the unpaired main reading crossing, and §6.1 changes no count in this section.
- "Best of three" means the variant beats both main readings under the deciding scorer. 0005 §3.2 calls such a span `variant_best` (counts below).
- A variant with no decoder score on a decoder-decided span is skipped and counted (0005 §6.2). Neither run has one: 0 variants were over the token limit (§2).
- There are no CIs: the counts are too small, and the spec asks for none.

| Dataset | Format / variant | Example (variant vs main cardinal) | Spans (clips) | Deciding scorer | Variant beats the main cardinal (ties) | Best of three | CTC: variant − cardinal span score, mean (median), nats/frame | Decoder: cardinal − variant CE, mean (median), nats (summed span CE, or the sentence CE on `bpe_cross` spans: 9 of the 12 FLEURS main time spans) |
|---|---|---|---|---|---|---|---|---|
| FLEURS | time / `cardinal_mong` (โมง for นาฬิกา), main spans | ยี่สิบสองโมง vs ยี่สิบสองนาฬิกา | 12 (9) | decoder 12 | 0 (1 tie) | 0 | −1.056 (−0.892) | −8.90 (−9.51) |
| FLEURS | time / `cardinal_jud` (hour จุด minute digits), main spans | สิบสองจุดศูนย์ศูนย์นาฬิกา vs สิบสองนาฬิกา | 12 (9) | decoder 12 | **1** (0) | **1** | −2.585 (−1.991) | −30.84 (−30.19) |
| FLEURS | time / `cardinal_mong`, `latin_adjacent` spans | หกโมงสามสิบนาที vs หกนาฬิกาสามสิบนาที | 6 (3) | decoder 6 | 1 (0) | 1 | −0.275 (−0.291) | −4.25 (−6.80) |
| FLEURS | time / `cardinal_jud`, `latin_adjacent` spans | หกจุดสามศูนย์ vs หกนาฬิกาสามสิบนาที | 6 (3) | decoder 6 | 1 (0) | 1 | −0.607 (−0.535) | −13.12 (−17.79) |
| TVSpeech | time / `cardinal_nalika` (นาฬิกา for the transcribed โมง), main spans | สิบเอ็ดนาฬิกา vs สิบเอ็ดโมง (the transcript) | 2 (2) | decoder 1, CTC 1 | 0 (0) | 0 | −2.802 (−2.802) | −9.53 (−9.53) |

Rows with a variant win or tie, with every measure. Values are variant / main cardinal (main digit). Lower is better for the three decoder measures and the CTC sentence loss; higher is better for the CTC span score. None of these spans is `bpe_cross`, so the deciding measure is the summed span CE.

| Span | Variant | In the main rate | Decoder span CE (deciding) | Decoder mean per token | Decoder sentence CE | CTC span score (nats/frame) | CTC sentence loss |
|---|---|---|---|---|---|---|---|
| test/14078229348975221602.wav s0, 12.00 นาฬิกา | `cardinal_jud` | yes | 2.00 / 10.98 (10.22): prefers the variant | 0.074 / 0.915 (0.365): prefers the variant | 14.82 / 22.85 (23.55): prefers the variant | −0.361 / −0.244 (−0.630): **prefers the cardinal** | 73.47 / 57.10 (115.57): **prefers the cardinal** |
| same span | `cardinal_mong` | yes | 11.01 / 10.98: decoder tie (\|diff\| 0.03 < ε_dec) | 1.376 / 0.915: prefers the cardinal | 27.90 / 22.85: prefers the cardinal | −0.764 / −0.244: prefers the cardinal | 137.64 / 57.10: prefers the cardinal |
| test/12537282641170654080.wav s0, 06.30 | `cardinal_jud` | no (`latin_adjacent`) | 0.55 / 12.16 (9.57): prefers the variant | 0.042 / 0.676 (0.503): prefers the variant | 37.74 / 36.77 (44.32): **prefers the cardinal** | −0.834 / −0.652 (−1.142): **prefers the cardinal** | 289.38 / 346.18 (353.81): prefers the variant |
| test/2139244420629869820.wav s0, 06.30 | `cardinal_mong` | no (`latin_adjacent`) | 1.09 / 6.64 (26.73): prefers the variant | 0.078 / 0.369 (1.407): prefers the variant | 55.97 / 61.40 (81.18): prefers the variant | −0.182 / −0.416 (−0.855): prefers the variant | 250.08 / 282.34 (394.03): prefers the variant |

- TVSpeech: none. In both spans the transcribed โมง reading beats นาฬิกา under both scorers, as the TVSpeech report §3 also showed.

On most FLEURS clock times, the generated main cardinal (… นาฬิกา … นาที) scores better than both variants under both scorers.

**On 1 main span, the deciding scorer (the decoder, summed span CE) prefers a variant to both main readings.** This is test/14078229348975221602.wav s0 (12.00 นาฬิกา) with `cardinal_jud`:
- The decoder prefers the variant on all three of its measures, including the deciding summed span CE (2.00 against 10.98 and 10.22).
- CTC prefers the main cardinal, on both its span score and its sentence loss.
- So the measures disagree, and this span counts in the main win rate as a digit win (ΔDEC −0.764, §6.1 A).
- FLEURS has no labels (0001 §2), so these scores do not show which reading was spoken. Only listening can tell.
- The user's listening note on this span (listening item 6) is quoted in §10. It is evidence on one span, not a label, and changes no count here.

**Outside the main rate** (`latin_adjacent`, 0001 §3.7), the summed decoder span CE also prefers a variant on 2 spans, both 06.30:
- test/2139244420629869820.wav s0 (`cardinal_mong`): every measure, decoder and CTC, prefers the variant.
- test/12537282641170654080.wav s0 (`cardinal_jud`): the decoder's span CE and mean per token, and the CTC sentence loss, prefer the variant. The decoder sentence CE and the CTC span score prefer the main cardinal.
- Their Latin neighbour is removed from the alignment target (0002 cl. 3). That is why such spans are kept out of the main rate, so they do not support the main-rate claim above.

**`variant_best` flag (0005 §3.2; added in v3).** A span is flagged when at least one variant beats the better of the two main readings by more than the deciding scorer's threshold, under the rule above. Computed read-only from the recorded `scores.jsonl` (Provenance).
- The flag changes no main figure or CI. The flagged main span still counts as a digit win in §3.
- Shares are over the main spans, and the `latin_adjacent` share over the `latin_adjacent` spans (0005 §6.3).
- These are the "Best of three" spans of the table above.

FLEURS run `20261126-fleurs-full-10b351a`:

| Format | Main spans | `variant_best` (share) | `latin_adjacent` spans | `variant_best` among them (share) | Variants skipped, no decoder score |
|---|---|---|---|---|---|
| price | 6 | 0 (0.000) | 0 | — | 0 |
| time | 15 | 1 (0.067) | 6 | 2 (0.333) | 0 |
| phone | 0 | no data | 0 | — | — |
| date | 104 | 0 (0.000) | 5 | 0 (0.000) | 0 |
| plain | 227 | 0 (0.000) | 12 | 0 (0.000) | 0 |
| **overall** | 352 | **1 (0.003)** | 23 | **2 (0.087)** | 0 |

Every flagged FLEURS span, for listening. All are time spans decided by the decoder on the summed span CE, and none is `bpe_cross`. The margin is the better main reading's CE minus the variant's.

| Clip | Span | Span text | Counts as | Variant | Variant CE | Better main reading, CE | Margin (nats) |
|---|---|---|---|---|---|---|---|
| test/14078229348975221602.wav | s0 | 12.00 นาฬิกา | main | `cardinal_jud` | 2.00 | digit, 10.22 | 8.22 |
| test/12537282641170654080.wav | s0 | 06.30 | `latin_adjacent` | `cardinal_jud` | 0.55 | digit, 9.57 | 9.02 |
| test/2139244420629869820.wav | s0 | 06.30 | `latin_adjacent` | `cardinal_mong` | 1.09 | cardinal, 6.64 | 5.55 |

TVSpeech gate run `20261126-tvspeech-full-10b351a` (its own row, never pooled): 0 of 463 main spans and 0 of 7 `latin_adjacent` spans are flagged, and 0 variants are skipped. The per-format table is in the TVSpeech report §3.

**What the table cannot show, and what would be needed:**
- **ศูนย์/โอ (`digit_o`, `cardinal_o`)** is generated only for phone spans (0003, "Readings"). Neither dataset has a phone span, so no record exists. That needs phone data (0003 decision 7, Gate 4).
- **`cardinal_nueng`** (final เอ็ด read หนึ่ง): no span in either run produced one, so no record exists.
- **TVSpeech has almost no variants by construction.** Recovered spans keep the transcript as one reading and generate only the other main reading (`numbers.candidates`). Only the unit swap and the เอ็ด/หนึ่ง rule can add a variant, so TVSpeech has 2 variant records in total.
- **No variant has a silver label.** On TVSpeech the label covers only the transcribed reading. A variant win therefore cannot be scored as right or wrong on either set.
- v2 said the spec would have to name any CIs or a different rule. 0005 §3.1 now sets the rule above and asks for no CIs. `eval.variants` implements it; the counts above come from it.

## 8. Limitations

- **No ground truth on FLEURS** (0001 §2). Every FLEURS figure says which reading the scorers prefer, not which reading was spoken. The only labelled check is TVSpeech, and there the decoder-alone accuracy is an upper bound (0004 §4).
- **Was the model trained on FLEURS? Not stated** (`docs/research/asr-models.md` §7.3 point 6). The Typhoon paper's training mixture (Table 2) does not list FLEURS. Whether the medium model's own mix includes FLEURS is not stated anywhere. The sibling `typhoon-whisper-large-v3` lists "Google Fleurs (Thai)" as an evaluation set. If FLEURS audio or transcripts were seen in training, the decoder's preferences here could reflect memorized transcripts. That is not testable from these runs.
- **Sentence-id grouping does not cover shared speakers or articles** (0004 §3(c)).
  - The group CI resamples `fleurs_sentence_id`, so it accounts for repeated readings of the same sentence.
  - FLEURS publishes no speaker id, and `gender` is FEMALE for every kept clip (0004 §3). The same speaker may read many sentences, and sentences from the same FLoRes article may share topics and number styles. For example, sentences 1811 and 1850 both contain 802.11, so they may come from the same article `[ASSUMPTION]`; this was not checked (0004 §3(c)).
  - Neither dependence is covered, so the group CIs are still too narrow by an unknown amount.
- **The decoder's prior is not separable from the audio on FLEURS** (§4). On dates the silent prior leans cardinal, the same way as most winners. The TVSpeech prior check passed, but it rests on upper-bound accuracies, so it does not rule out a prior effect here.
- **On 1 main span, the deciding scorer prefers a reading outside the main pair** (§7): test/14078229348975221602.wav s0, 12.00 นาฬิกา, `cardinal_jud`.
  - The measure that prefers it is the decoder: summed span CE, mean per token and sentence CE all prefer the variant. CTC prefers the main cardinal on both its span score and its sentence loss.
  - The span still counts in the main win rate, as a digit win (0001 §4 keeps variants out of the main rate).
  - FLEURS has no labels, so only listening can tell which reading was spoken. The user's note on this span is in §10; it is evidence on one span, not a label.
  - Separately, outside the main rate, the decoder span CE also prefers a variant on 2 `latin_adjacent` 06.30 spans (0001 §3.7). Not all measures agree on one of them.
- **Thin coverage.** Phone: no data. Price: 6 spans from 2 sentences. Time: 15 main spans from 4 sentences. None of these has a group CI, and price and time have no CTC-decided span, so no mean Δ. 13 digit wins carry the whole digit side of the main rate.
- **Many decoder-decided spans.** 195 of 352 main spans (55 %) are decoder-decided, including every price and time span. The leak posterior does not split into two groups here either (§2), so the 0.5 threshold mostly sets how many spans the decoder decides (as on TVSpeech, 0004 Evidence). It was fixed before this run and not tuned.
- **Peak MPS memory was not measured.** Only CPU-side maximum RSS was recorded (FLEURS 0.81 GB, TVSpeech 1.66 GB).
- **Wall time is unexplained** (§1). The FLEURS command took 5,889 s of wall time against 340 s on the driver's clock and 27 s of CPU. No result depends on it.
- **The prior-subtracted sensitivity** in §4 applies the span CE to `bpe_cross` spans and does not use the sentence-CE rule of 0002 change 4, as in the TVSpeech report.
- **TVSpeech and FLEURS are never pooled** (0001 §8). Their figures are not comparable as one estimate. The domains differ: FLEURS reads Wikipedia-style sentences with mostly Common Era years; TVSpeech is broadcast speech with mostly Buddhist-era years `[ASSUMPTION]`.
- **The variant rule is now the spec** (0005 §3.1, §6). In v2 it was mine (§7, `[ASSUMPTION]`), because PLAN-08 had no specified format. Its result is unchanged.
  - The `variant_best` counts (§7) come from `eval.variants`, run on the recorded `scores.jsonl`.
  - The recorded `summary.json` files predate the flag and have no `variant_best` section. A new run would write one.

## 9. What was not done

- **No setting, constant or code was changed** for the runs, and nothing under `src/` or `tests/` was touched in v1 or v2. The only file on the v2 branch was this report.
- **v3 changes text only.** It adds the 0005 §4 / §6.5 markers and the `variant_best` counts. The counts were computed read-only from `scores.jsonl` with the new `eval.variants` module (branch `evaluation-analyst/variants-and-report-format`, which also adds the flag to future `summary.json` files). No run was re-made, nothing under `data/runs/` was written, and no figure changed.
- **The recorded TVSpeech run folder was not changed** (same sha256 before and after). The two new run folders were written by the driver. The derived files in `data/results/` were written by read-only scripts.
- **No download and no online API** was used. Both runs set `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.
- **v4 changes text only.** It adds §10 from the user's filled listening list, which was read, not edited (Provenance). No run was re-made, nothing was re-scored, nothing under `data/runs/` was written, nothing was downloaded, and no figure changed.
- **No listening by evaluation-analyst.** The clips in §6.1 are listed for manual listening, which is the only way to check any FLEURS reading. The user listened to the 13 spans of §6.1 G (§10). One of them, test/14078229348975221602.wav s0, is also the one span of §6.1 A and one of the 39 rows of §6.1 C. No other clip in §6.1 was on the listening list (0005 §1), so the other 38 rows of C, and D, E and F, have no listening notes.
- **No re-calibration on FLEURS.** ε, ε_dec and the leak threshold stay fixed (0004 decisions 1 and 2).

## 10. Listening check

Added in v4 (0005 §1). The source is the listening list `docs/reports/2026-11-26-listening-list.md` as filled in by the user and reported on 2026-12-02 (Provenance, "Listening list"). This section covers its items 1–13: the 13 digit winners of §6.1 G. Item 6 is also the one `variant_best` main span of §7, so it answers both questions: digit or cardinal, and whether a variant was spoken.

**Listening is evidence on a small set, not a relabelling** (0005 §1). **No rate, Δ, CI or count anywhere else in this report changed because of it.** The heard labels are not used as labels: FLEURS still has no ground truth, and no accuracy is computed from them.

How to read the table:
- Item, clip, span, span text, time, deciding scorer and the method's pick are copied from the listening list. The method's pick is the main-rate winner under the deciding scorer (§6.1 G). For item 6 it also gives the variant result of §7.
- **Heard** and **Notes** are the user's text, copied character for character from the list.
- Where a Notes field still holds the list's placeholder `______`, the table says *no note*. The user left no note there, and none was added.

| Item | Clip | Span | Span text | Time (s) | Deciding scorer | Method's pick | Heard | Notes |
|---|---|---|---|---|---|---|---|---|
| 1 | test/3472137306956782480.wav | s0 | ปี 1966 | 5.46–8.02 | decoder | digit | digit | *no note* |
| 2 | test/14380183912220461756.wav | s1 | 1940 | 2.44–4.06 | decoder | digit | digit | *no note* |
| 3 | test/2934829104495491554.wav | s1 | 1940 | 4.86–6.36 | decoder | digit | digit | *no note* |
| 4 | test/7958544032156726211.wav | s0 | 1989 | 4.44–7.08 | decoder | digit | digit | *no note* |
| 5 | test/10238045899288506400.wav | s0 | 1920 | 1.42–3.32 | decoder | digit | digit | *no note* |
| 6 | test/14078229348975221602.wav | s0 | 12.00 นาฬิกา | 5.10–8.22 | decoder | digit (main pair); `cardinal_jud` beats both (`variant_best`) | cardinal_jud | The output text is "สิบสองจุดศูนย์ศูนย์นาฬิกา". |
| 7 | test/11957172548473900093.wav | s0 | ปี 1940 | 7.74–12.58 | decoder | digit | digit | *no note* |
| 8 | test/16928976584164368169.wav | s0 | ปี 1940 | 9.32–12.10 | decoder | digit | digit | *no note* |
| 9 | test/18006633090076958133.wav | s0 | ปี 1976 | 0.98–2.80 | decoder | digit | digit | *no note* |
| 10 | test/11961264386618792363.wav | s0 | ปี 1963 | 2.56–4.54 | decoder | digit | digit | *no note* |
| 11 | test/14013190948028316425.wav | s0 | 403 | 3.24–4.82 | CTC | digit | digit | *no note* |
| 12 | test/4897025022696049964.wav | s0 | 403 | 2.16–3.30 | CTC | digit | digit | *no note* |
| 13 | dev/6627820026240552118.wav | s0 | ปี 1767 | 4.60–6.34 | decoder | digit | digit | *no note* |

**Tally** (13 spans, not a random sample):
- Main pair. The method picks digit on all 13. The Heard field is "digit" on 12 (items 1–5 and 7–13). On item 6 it is "cardinal_jud", which is neither of the two main readings.
- Variant. On item 6, "cardinal_jud" is the name of the variant that the deciding scorer, the decoder, prefers to both main readings (summed span CE 2.00 against cardinal 10.98 and digit 10.22; §7). CTC prefers the main cardinal on this span (§7). The list's other variant for this span, `cardinal_mong`, was not named.
- No item has the Heard field "cardinal", and none "unclear".
- Notes. 1 of the 13 items has a note (item 6). The other 12 have *no note*.
- The Thai text quoted in the note on item 6 is, character for character, the `cardinal_jud` reading the list gives for that span (checked by string comparison). The note itself does not say what "output text" refers to. The user clarified it separately (below). The note above is left as written.

**User's clarification of 2026-12-02** (item 6, asked what "output text" in the note refers to; the user's answer, verbatim): "What the speaker said". The option the user chose read: "You heard the speaker say สิบสองจุดศูนย์ศูนย์นาฬิกา (the cardinal_jud reading)."

**What this does not change.**
- The 13 digit wins and 3 ties of §3, every rate and CI of §3, and every count of §§2–7 are as in v3.
- Item 6 still counts as a digit win in the main rate. Variants stay out of the main rate (0001 §4), and listening does not relabel (0005 §1).
- The `variant_best` counts of §7 (1 main span, 2 `latin_adjacent`) are computed from the scores, not from listening, and are unchanged.

**Limitations of this check.**
- **Small and selected.** 13 of the 352 main spans, chosen because the method picked digit on them, not at random. None of the 339 other main spans, all cardinal winners or ties, was listened to. So nothing here estimates how often the method is right on FLEURS.
- **One listener.** The user filled in every item. There is no second listener and no agreement measure.
- **Not blind.** The list showed the method's pick, the scores, both main readings (and, for item 6, the two variants) and the transcript next to each Heard field. In FLEURS the transcript writes these numbers in digits.
- **Same sentences.** Items 2 and 3, 7 and 8, and 11 and 12 are recordings of the same sentence. FLEURS publishes no speaker id, so they may or may not be the same speaker (§8).
- **Not listened to:** the 2 `latin_adjacent` 06.30 spans flagged `variant_best` in §7 were outside the list (0005 §1).
- **Times** are the union window W of the main pair, not each candidate's own alignment (listening list, "How the times were derived").
