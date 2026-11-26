# TVSpeech full run, 2026-11-25 (DRAFT)

- Status: **Draft**, for Gate 4 review. Nothing in this report changes a setting or the code.
- Author: evaluation-analyst
- Scope: Stage 5 step 1, a **full TVSpeech run only**. FLEURS was **not** run.
- Spec: 0001 (Accepted), as amended by 0002 (Accepted; decisions A–G) and clarified by 0003 (Accepted).
- Labels: `[INTERPRETATION]` marks a reading beyond the numbers; `[ASSUMPTION]` marks anything inferred.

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
| Settings (accepted) | ε = 0.02 nats/frame; ε_dec = 0.5 nats/span; leak threshold 0.5; prior-gap limit 10 points; bootstrap over clips, 1,000 resamples, seed **20261121**, 95 % percentile CI |
| Runtime | 275.6 s wall time for the whole command (`/usr/bin/time`, including uv start-up); driver total 267.9 s, of which model load 16.0 s; 198 aligned clips, mean 1.26 s, median 1.01 s, max 6.13 s per clip |
| Peak memory | Maximum resident set size 1.34 GB (`/usr/bin/time -l`). This counts CPU-side memory only. **MPS (GPU) allocations were not measured** in this run. The build measured about 4.4–5.1 GB peak for the same pipeline. |
| Clip errors | 0. The log has no WARNING or ERROR lines from the driver. |
| Reproduction | Recomputing `metrics.summarize` from `scores.jsonl` gives exactly the figures in `summary.json` (0 mismatches). |

## 2. Spans, exclusions and flags

Clips: 570 in the manifest. 273 have no number span; 99 have only spans that are never scored (single-digit spans or approximations); **198 clips are scored**. 196 clips contribute to the main win rate.

| | price | time | phone | date | plain | overall |
|---|---|---|---|---|---|---|
| Spans found (scored + single-digit) | 12 | 8 | 0 | 74 | 692 | 786 |
| Single-digit, never scored (0002 cl. 4) | 0 | 3 | 0 | 5 | 308 | 316 |
| **Scored spans** (clips) | 12 (7) | 5 (4) | 0 | 69 (50) | 384 (172) | 470 (198) |
| `latin_adjacent`, out of the main rate | 0 | 0 | — | 0 | 7 | 7 |
| **Main spans** (clips) | 12 (7) | 5 (4) | 0 | 69 (50) | 377 (170) | 463 (196) |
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

CIs are 95 % bootstrap over clips with seed 20261121. The digit win rate is 1 − the cardinal rate, and its CI is the mirror of the cardinal CI.

| Format | n main (clips) | Cardinal win rate [95 % CI] | Digit win rate [95 % CI] | Cardinal rate, CTC-decided (n) | Cardinal rate, decoder-decided (n) |
|---|---|---|---|---|---|
| price | 12 (7) | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 (11) | 1.000 (1) |
| time | 5 (4) | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 (2) | 1.000 (3) |
| phone | 0 | no data | no data | — | — |
| date | 69 (50) | 0.428 [0.295, 0.565] | 0.572 [0.435, 0.705] | 0.393 (28) | 0.451 (41) |
| plain | 377 (170) | 0.932 [0.899, 0.963] | 0.068 [0.037, 0.101] | 0.923 (241) | 0.949 (136) |
| **overall** | 463 (196) | **0.860 [0.817, 0.902]** | **0.140 [0.098, 0.183]** | 0.874 (282) | 0.837 (181) |

Mean differences, each over its own scorer's spans (0002 cl. 8). Positive means cardinal wins. The two are never added together.

| Format | Mean Δ (CTC, nats/frame) [95 % CI] | Median Δ | n CTC | Mean ΔDEC (nats/span) [95 % CI] | Median ΔDEC | n decoder |
|---|---|---|---|---|---|---|
| price | 4.431 [3.597, 5.254] | 4.909 | 11 | 35.43, CI undefined (n < 10, 0002 cl. 14) | 35.43 | 1 |
| time | 1.677 [1.040, 2.313] (61 resamples with no CTC span skipped) | 1.677 | 2 | 17.53, CI undefined (n < 10) | 17.31 | 3 |
| phone | no data | | 0 | no data | | 0 |
| date | 0.230 [−0.182, 0.819] | −0.170 | 28 | 3.105 [−1.871, 8.708] | −5.030 | 41 |
| plain | 3.820 [3.215, 4.360] | 2.712 | 241 | 19.82 [15.45, 23.78] | 16.26 | 136 |
| **overall** | **3.472 [2.874, 3.989]** | 2.318 | 282 | **16.08 [12.01, 20.04]** | 15.34 | 181 |

Separately reported `latin_adjacent` spans (plain, n = 7): cardinal win rate 0.714. Their silver accuracy is not part of §5.

Format variants (0001 §4, secondary table). Only 2 variant records exist, both `cardinal_nalika` for spoken "สิบเอ็ดโมง" (time, silver label cardinal with โมง):

| Clip / span | Scorer | Span score: transcript (โมง) / นาฬิกา variant / digit | Decoder span CE: โมง / นาฬิกา / digit |
|---|---|---|---|
| pE1Dza6ezMU_847408_870240 / s1 | decoder | −0.600 / −4.929 / −4.420 | 0.01 / 9.11 / 17.23 |
| pE1Dza6ezMU_870240_898752 / s0 | CTC | −0.094 / −1.369 / −1.134 | 0.00 / 9.95 / 22.39 |

In both, the transcribed โมง reading beats the นาฬิกา variant under both scorers.

## 4. Silver accuracy (0001 §8; 0002 change 6)

Main spans only. Ties are excluded and counted. "Combined" is the accepted rule: each span is decided by its own scorer. "CTC alone" and "decoder alone" let that scorer decide **every** main span. CIs are bootstrap over clips (seed 20261121). Where a group has no error, the bootstrap CI collapses to [1, 1], so the exact Clopper–Pearson 95 % lower bound is given instead.

| Group | Combined | CTC alone | Decoder alone |
|---|---|---|---|
| **Overall, all labels** | 455 / 461 = **98.7 %** [97.7, 99.6] (2 ties) | 441 / 462 = **95.5 %** [93.0, 97.4] (1 tie) | 462 / 462 = **100 %** (CP lower bound 99.2 %) (1 tie) |
| Overall, digit-spoken | 58 / 58 = 100 % (CP ≥ 93.8 %) (1 tie) | 59 / 59 = 100 % (CP ≥ 93.9 %) | 58 / 58 = 100 % (CP ≥ 93.8 %) (1 tie) |
| Overall, cardinal-spoken | 397 / 403 = 98.5 % [97.4, 99.5] (1 tie) | 382 / 403 = 94.8 % [92.0, 97.0] (1 tie) | 404 / 404 = 100 % (CP ≥ 99.1 %) |
| date, digit-spoken | 35 / 35 (1 tie) | 36 / 36 | 35 / 35 (1 tie) |
| date, cardinal-spoken | 29 / 33 = 87.9 % [75.0, 97.3] | 24 / 33 = 72.7 % [53.3, 88.6] | 33 / 33 |
| plain, digit-spoken | 23 / 23 | 23 / 23 | 23 / 23 |
| plain, cardinal-spoken | 351 / 353 = 99.4 % [98.6, 100] (1 tie) | 341 / 353 = 96.6 % [94.2, 98.5] (1 tie) | 354 / 354 |
| price (cardinal-spoken only) | 12 / 12 | 12 / 12 | 12 / 12 |
| time (cardinal-spoken only) | 5 / 5 | 5 / 5 | 5 / 5 |

By deciding scorer (combined rule): CTC-decided 275 / 281 right (digit-spoken 29 / 29, cardinal-spoken 246 / 252, 1 tie); decoder-decided 180 / 180 right (digit-spoken 29 / 29 with 1 tie, cardinal-spoken 151 / 151).

All six combined errors are **CTC-decided, cardinal-spoken spans that CTC reads as digit**, with small margins (|Δ| 0.03–0.20 nats/frame) and leak posteriors of 0.11–0.40 (see §7). The decoder gets all six right. Four of the six are Buddhist-era years in dates, all from one source video (`pE1Dza6ezMU`); two are plain numbers (77 and 7,224).

## 5. Prior check (0002 change 6)

| Group | Decoder accuracy, digit-spoken | Decoder accuracy, cardinal-spoken | Gap (points) | Flag |
|---|---|---|---|---|
| **overall** | 58 / 58 = 100 % | 404 / 404 = 100 % | **0.00** | **false** |
| date | 35 / 35 | 33 / 33 | 0.00 | false |
| plain | 23 / 23 | 354 / 354 | 0.00 | false |
| price | — (0 spans) | 12 / 12 | undefined | undefined |
| time | — (0 spans) | 5 / 5 | undefined | undefined |

**Verdict: passed. Gap 0.00 ≤ 10 points; `flag: false`, `stop: false`; the driver exited with code 0.** One decoder tie is excluded: 5c6hg2Vn43M_1604000_1619616 / s0, a digit-spoken year (ปีหนึ่งเก้าหกศูนย์), ΔDEC −0.121.

`[INTERPRETATION]` With 0 errors in 58 digit-spoken spans, the data are consistent with a true digit-spoken accuracy as low as about 94 % (Clopper–Pearson), so a true gap of up to about 6 points cannot be ruled out. That is still below the 10-point limit.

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

## 7. Calibration evidence (0001 §6, 0002 change 5): no setting changed

Every figure here is recomputed from the recorded scores in `scores.jsonl`, with no re-run. One setting moves at a time while the other two stay at their accepted values. A leak-threshold change reassigns the deciding scorer using the recorded `digit_leak_p`. "Changed" counts main spans whose outcome (cardinal, digit or tie) differs from the accepted settings. The prior check uses the decoder on every span, so ε and the leak threshold cannot move it.

**ε (CTC, nats/frame), with ε_dec 0.5 and threshold 0.5**

| ε | Ties | Changed | Became tie | Left tie | Winner flipped | Silver (combined) | Cardinal win rate |
|---|---|---|---|---|---|---|---|
| 0 / 0.005 / 0.01 | 1 | 1 | 0 | 1 | 0 | 456 / 462 | 0.861 |
| **0.02 (accepted)** | 2 | 0 | — | — | — | 455 / 461 | 0.860 |
| 0.03 | 2 | 0 | 0 | 0 | 0 | 455 / 461 | 0.860 |
| 0.05 | 5 | 3 | 3 | 0 | 0 | 454 / 458 | 0.861 |
| 0.1 | 8 | 6 | 6 | 0 | 0 | 453 / 455 | 0.862 |

Among the 282 CTC-decided spans, |Δ| is below 0.02 for 1, below 0.05 for 4 and below 0.1 for 7. The 5th percentile of |Δ| is 0.24. Raising ε turns CTC errors into ties (|Δ| of the six errors: 0.032, 0.049, 0.052, 0.064, 0.143, 0.197), but it also removes correct spans: at ε = 0.1, 4 errors and 2 correct spans become ties.

**ε_dec (decoder, nats/span), with ε 0.02 and threshold 0.5**

| ε_dec | Ties | Changed | Silver (combined) | Prior gap |
|---|---|---|---|---|
| 0 | 1 | 1 (the date tie becomes digit, which is correct) | 456 / 462 | 0.00 |
| 0.25 / **0.5 (accepted)** / 1.0 / 2.0 | 2 | 0 | 455 / 461 | 0.00 |

Over all 463 main spans, only 1 span has |ΔDEC| < 2.0 nats. The 5th percentile of |ΔDEC| is 6.98 nats and the median is 16.8.

**Leak threshold, with ε 0.02 and ε_dec 0.5**

| Threshold | Decoder-decided (of 463) | Changed | Winner flipped | Silver (combined) | Cardinal win rate |
|---|---|---|---|---|---|
| 0.2 | 273 | 5 | 5 (all to correct) | 460 / 461 | 0.870 |
| 0.3 | 237 | 1 | 1 (to correct) | 456 / 461 | 0.862 |
| 0.4 | 211 | 1 | 1 (to correct) | 456 / 461 | 0.862 |
| **0.5 (accepted)** | 181 | 0 | — | 455 / 461 | 0.860 |
| 0.6 | 149 | 1 | 1 (to wrong) | 454 / 461 | 0.857 |
| 0.7 | 116 | 3 | 3 | 452 / 461 | 0.853 |
| 0.8 | 74 | 7 | 6, plus 1 leaves tie | 450 / 462 | 0.846 |
| 0.9 | 35 | 12 | 11, plus 1 leaves tie | 445 / 462 | 0.835 |

The distribution of the leak posterior over the 470 scored spans is **not bimodal on TVSpeech**: 173 spans below 0.15, **253 between 0.15 and 0.88**, and 44 at 0.88 or above (bins in `analysis.json`). The smoke test saw ≤ 0.15 on clean spans and ≥ 0.88 on affected spans; that gap does not hold here. The leak flag is not a proxy for the reading: digit-spoken spans have a median posterior of 0.53 (30 / 59 flagged), cardinal-spoken 0.31 (151 / 404 flagged).

**Recommendation** (the user decides; nothing has been changed):
- **ε: keep 0.02** `[ASSUMPTION]`. Between 0 and 0.03 no winner flips and at most 1 span changes tie status. A larger ε hides some CTC errors as ties but also drops correct spans, so it does not fix the errors.
- **ε_dec: keep 0.5** `[ASSUMPTION]`. The decoder margins sit far from the threshold, so no value from 0.25 to 2.0 changes any span.
- **Leak threshold: a method decision, not a calibration.** `[INTERPRETATION]` On TVSpeech the threshold does not separate two groups of spans. In effect it sets how many spans the decoder decides, and silver accuracy rises steadily as the decoder decides more (decoder alone 462 / 462; CTC alone 441 / 462). Lowering the threshold to 0.2 fixes 5 of the 6 errors, but that choice would be tuned on the same silver set that is used to judge it. `[ASSUMPTION]` My recommendation is to keep 0.5 as accepted for now. The question the user should decide is whether the decoder should decide **every** span (an amendment to 0002 change 1). Any change should be made before FLEURS and backed by evidence that does not come from this silver set alone (see §8).

## 8. Limitations

- **Clips are not independent.** The 463 main spans come from only 16 source videos (18 in the manifest). The source video is inferred from the clip id prefix `[ASSUMPTION]`. 30 of the 59 digit-spoken spans come from one video (NpKmGZ0nZWg). The accepted bootstrap resamples clips, which understates the uncertainty. A video-level bootstrap (same seed, 1,000 resamples; a sensitivity check only, not the spec measure) gives these wider CIs: cardinal win rate overall [0.754, 0.960] (clip-level [0.817, 0.902]), date [0.281, 0.842] (clip-level [0.295, 0.565]), plain [0.881, 0.974]; mean Δ overall [2.712, 4.502]; mean ΔDEC overall [9.72, 21.77]; combined silver overall [0.967, 1.000]; CTC-alone silver overall [0.916, 0.974].
- **The decoder's perfect silver score needs care.** `[ASSUMPTION]` TVSpeech and Typhoon Whisper come from the same publisher. Whether the TVSpeech test audio or transcripts were in the model's training data is not known and was not checked. If they were, the teacher-forced decoder could favour the transcribed reading for reasons other than the audio. Also, the silver label is always the transcript text, while the other candidate is generated by our code, so any unnatural generated text works in the label's favour.
- **Thin coverage.** Phone: no data. Price (12) and time (5) are cardinal-only. Digit-spoken spans exist only in date (36) and plain (23), so the prior check and digit-spoken accuracy rest on 58–59 spans.
- **Known wrong span** (0003): 4OjNzVsrxBI_749664_778912 / s10 is parsed as 40,000,000. It is counted as a correct cardinal win, as 0003 recorded.
- **Peak MPS memory was not measured.** Only CPU-side maximum RSS (1.34 GB) was recorded.
- **Time format:** the mean Δ CI skipped 61 of 1,000 resamples with no CTC-decided span, and the ΔDEC CI is undefined (n = 3).
- **The prior-subtracted sensitivity in §5** applies the span CE to the 18 `bpe_cross` spans and does not use the sentence-CE rule of 0002 change 4.
- **Calibration and evaluation share one set.** The TVSpeech silver set is both the calibration set (0001 §6, 0002 change 5) and the only labelled check, so the §7 grid shows sensitivity, not an independent tuning result.

## 9. What was not done

- FLEURS was not run, as the scope requires.
- No setting, constant or code was changed. The analysis in §§4–8 beyond `summary.json` was computed read-only from the run files by `analyze_run.py`, which is kept with the results under `data/results/` (git-ignored).
