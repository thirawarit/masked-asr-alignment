# 0001 — Scoring method (method spec)

- Status: **Accepted** (Gate 2)
- Date: 2026-11-21
- Decided by: the user ("approve"). All five recommendations in §10 are accepted:
  1. (a) flag and exclude, plus a (d) smoke test
  2. add pyarrow
  3. mean per frame over W
  4. drop the clips over 30 s and list them
  5. keep the TTS fixtures locally
- Author: research-lead
- Based on:
  - `0000-gate-1-model-and-data.md`
  - the data-curator download record (branch `data-curator/gate1-downloads`, 849168a)
  - the alignment-engineer smoke test (branch `alignment-engineer/model-a-smoke-test`, e57bf67)
- Decisions the user still has to make are marked **[DECIDE]**. Each one carries the lead's recommendation.

## 1. Question the method answers
For each number span in a clip, which reading did the speaker use: **digit-by-digit** (2 0 → "สองศูนย์") or **cardinal** (20 → "ยี่สิบ")? Pick the reading whose span-masked alignment loss is lower. Then report, per format:
- the win rate of each reading;
- the mean loss difference;
- how often the span winner agrees with the sentence-level winner.

## 2. Data and clip rules
| Set | Role | Rule |
|---|---|---|
| FLEURS th_th test + dev (1,460 clips) | Target set. The transcripts use Arabic digits, so the true reading is unknown and results are reported without ground truth. | Drop the 13 clips longer than 30 s and list their ids in the run report. **[DECIDE 4]** |
| TVSpeech test (570 clips) | Silver-labelled check. The transcripts are written as spoken, so the reading in the transcript is the label. | All clips are ≤ 29.74 s; keep all. |
| Synthetic TTS clips (macOS Kanya voice, known reading) | Sanity fixtures only, never evidence. They are used in tests and for calibrating the tie threshold. | Kept locally under `data/synthetic/` (git-ignored, not redistributed). **[DECIDE 5]** |

Loading:
- **FLEURS:** extract the tar.gz files once into `data/interim/fleurs_th_th/`. Use `tarfile` with `filter="data"`, then check each member path and file count against the TSV.
- **TVSpeech:** read the parquet file with `pyarrow`. This adds a new dependency to `pyproject.toml` and `uv.lock` **[DECIDE 2]**. If you say no, data-curator converts the file to WAV and TSV once instead, using a one-off script run in an isolated environment.
- **TVSpeech licence:** the Hub card says only "CC-BY", with no version. The run report credits the source and records that the version is unknown. Non-commercial research use is unaffected.

## 3. Text normalization (before any alignment)
The CTC head has an 80-symbol vocabulary and silently drops anything outside it. The normalizer must do all of the following:
1. Fold ํ + า into ำ. Map ฌ and ฯ by rule, and convert Thai digits ๐–๙ to Arabic digits before span detection.
2. Expand ๆ by repeating the previous word, using pythainlp word tokenization.
3. Verbalize abbreviations, such as พ.ศ. → พุทธศักราช and ค.ศ. → คริสต์ศักราช, using a small fixed table kept in the code.
4. Strip `. , - %` and other punctuation outside spans. Inside a span, the candidate reading replaces them.
5. Remove spaces. Alignment targets contain no space symbol, matching the head's reference code.
6. **Assert** that every character in the target is in the vocabulary. The character count must be the same before and after the vocabulary lookup. A clip that fails is skipped and logged, never aligned silently.
7. Latin words have no symbols in the vocabulary. A span within 1 word of a Latin word is flagged `latin_adjacent` and reported separately.

## 4. Spans and candidates
- **Span:** the number plus its unit words, as the requirements ask: บาท, สตางค์, นาฬิกา, โมง, นาที, วินาที, and the month name or ปี for dates. The span is the same text interval in both candidates except for the number reading itself.
- **Formats:** price, time, phone, date (including years), plain.
- **Main comparison:** exactly two candidates per span, `digit` and `cardinal`, generated with pythainlp `num_to_thaiword` plus a digit-word table.
  - Format-specific variants, such as สิบโมง vs สิบนาฬิกา or 0 read as ศูนย์ vs โอ, are generated and scored but kept **out** of the main win rate.
  - They are reported as a secondary table.
- **Recovering TVSpeech spans:** find runs of Thai number words, parse them back to a value (pythainlp `thaiword_to_num`), and generate the other reading. The reading found in the transcript is the silver label.
- Every candidate carries its character offsets of the span in the full transcript.

## 5. Alignment and the span window
1. Compute emissions once per clip, in fp32 on MPS, then move the log-probs to CPU and run `torchaudio.functional.forced_align`. It is not implemented on MPS. Frames are 20 ms, and input is padded to one 30 s window.
2. Force-align each full candidate transcript.
3. **Common span window W:**
   - W starts at the first frame after the last left-context character and ends at the last frame before the first right-context character.
   - Take the union of these ranges over both candidates, so both are scored on **the same frames**.
   - This replaces the smoke test's per-candidate first-to-last-character range. That range gave candidates different frame counts (for example [47,73) vs [47,69)), which made a per-frame mean favour the shorter reading.
4. **Blanks:** blank frames inside W are counted for both candidates. Boundary blanks are inside W by construction.

## 6. Scores
For each candidate, record all of the following raw values:
- the best-path log-prob summed over W;
- the number of frames in W, the number of blank frames, and the number of characters;
- the full-sentence all-paths CTC loss.

| Measure | Definition | Use |
|---|---|---|
| **Main: span score** | Mean best-path log-prob per frame over W. W is shared, so this equals the sum divided by a constant, and there is no length bias from the window. | Picks the winner |
| Per character | Sum over W divided by the number of span characters | Sensitivity check |
| Sentence level | Full-transcript CTC loss (all paths); lower wins | Cross-check |

- **Δ** = span score(cardinal) − span score(digit). Positive means cardinal wins.
- **Tie rule:** if |Δ| < ε, the span is a tie and counts as half a win for each reading.
  - The starting value is ε = 0.02 nats per frame `[ASSUMPTION]`.
  - ε is fixed on the TTS and TVSpeech sets **before** any FLEURS run, and it is not changed afterwards.
- **Cross-check:** the span and sentence-level winners agree if both pick the same reading. Report the agreement rate per format. Every disagreement is listed with its clip id for manual listening.

## 7. Digit leakage (the blocking finding from the smoke test)
For years and dates, the head writes Arabic digits ("2567", "15") whichever reading was spoken. Neither spelled-out candidate can use that probability mass, so the comparison falls back to how many characters each candidate must fit into the frames. In 1 of 2 known-truth year tests, it picked the wrong reading.

- **Detector:** compute the maximum digit-symbol posterior over the frames of W from the unconstrained emissions.
  - If it is above 0.5, the span is flagged `digit_leak`.
  - Values seen so far: ≤ 0.15 on clean spans and ≥ 0.88 on affected spans. The 0.5 cut-off is `[ASSUMPTION]`, to be checked on TVSpeech.
- **What to do with flagged spans [DECIDE 1]:**
  - **(a) Flag and exclude.** Flagged spans leave the main win rate and are reported as a count and share per format. This costs nothing, but much of the date format may disappear.
  - **(b) Fallback model B** (`airesearch/wav2vec2-large-xlsr-53-th`) for flagged spans. Its vocabulary has no digits. It needs a +1.26 GB download and a pickle-or-safetensors decision.
  - **(c) Narrow the scope** to spans where model A writes Thai words.
  - **(d) Whisper decoder, teacher-forced, for flagged spans.**
    - The downloaded `model.safetensors` already holds the full Typhoon Whisper model: 580 decoder tensors next to the 367 encoder tensors. This was checked from the file header, so no download is needed.
    - The decoder is fed each full candidate transcript, and the cross-entropy is masked to the span's BPE tokens. This is the "normalize by tokens" path in the requirements.
    - Untested so far. It needs one small smoke test by alignment-engineer on the same 7 clips.
  - **Recommendation: (a) now, plus a (d) smoke test.**
    - If (d) separates the known-truth year clips correctly, a short amendment to this spec adds it as the scorer for flagged spans.
    - If it fails, (a) stays and B is reconsidered.

## 8. Report
Per format and overall:
- the number of spans, flagged counts (`digit_leak`, `latin_adjacent`), and ties;
- the win rate of each reading, with 95 % bootstrap confidence intervals over clips (1,000 resamples, fixed seed);
- the mean Δ with its 95 % CI;
- span-vs-sentence agreement;
- on TVSpeech, accuracy against the silver label, the main purpose of that set;
- the per-character sensitivity: the share of spans whose winner changes.

Reported separately for FLEURS and TVSpeech, never pooled.

## 9. Reproducibility
- Pinned model revisions (as in 0000), fp32, and fixed seeds.
- Each run writes a JSONL file of score records, one line per candidate, with all raw values from §6, under `data/runs/<run-id>/` (git-ignored). It also writes a small run manifest: git commit, model revisions, ε, the leak threshold, and the dropped clip ids.
- Future Hub downloads set `HF_HUB_DISABLE_XET=1`. Xet transfers stalled on this machine.

## 10. Decisions needed at Gate 2
| # | Question | Recommendation |
|---|---|---|
| 1 | Digit-leak spans | (a) flag and exclude now, plus a (d) Whisper-decoder smoke test (no download) |
| 2 | Add `pyarrow` to read TVSpeech | Yes |
| 3 | Main measure | Mean per frame over the common window W; per character and sentence level as checks |
| 4 | The 13 FLEURS clips over 30 s | Drop and list them (0.9 % of FLEURS) |
| 5 | Keep the synthetic TTS clips as local test fixtures | Yes, under `data/synthetic/`, never as evidence |
