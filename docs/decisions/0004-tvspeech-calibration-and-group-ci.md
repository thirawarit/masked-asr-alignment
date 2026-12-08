# 0004: TVSpeech calibration, group-level CIs and the training-overlap check (amends 0001 §8)

- Status: **Accepted** (all four decisions, the §3 grouping keys and rules (a)–(c), and the overlap outcome in §4)
- Date: 2026-11-25 (v2: §3 approved, §4 added)
- Second approval, verbatim: "Approve as proposed (Recommended)" for the §3 keys, and "Caveat, then continue (Recommended)" for the overlap result
- Decided by: the user, through the gate question after the TVSpeech run. The four answers, verbatim:
  - "Keep 0.5 (Recommended)"
  - "Fix as is (Recommended)"
  - "Add as a second CI (Recommended)"
  - "Check it (Recommended)"
- Author: research-lead
- Based on: the draft report `docs/reports/2026-11-25-tvspeech-run.md` (branch `evaluation-analyst/tvspeech-run-2` @ 8c96153) and run `20261125-tvspeech-full-b69f3be` (commit b69f3be, 570/570 clips, prior check passed with a gap of 0.00).

## Evidence
- **Leak posterior on TVSpeech.** It does not split into two groups: 253 of 470 spans fall between 0.15 and 0.88. The threshold therefore mostly sets how many spans the decoder decides:

  | Threshold | Spans decided by the decoder | Combined silver accuracy |
  |---|---|---|
  | 0.2 | 273 | 460/461 |
  | 0.5 | 181 | 455/461 |
  | 0.9 | 35 | 445/462 |

- **Tie thresholds.** For eps between 0 and 0.03, no winner flips and at most 1 span changes tie status. No eps_dec value from 0.25 to 2.0 changes any span.
- **Silver accuracy (ties excluded).** Combined 455/461, CTC alone 441/462, decoder alone 462/462.
- **How many sources.** The 463 main spans come from 16 source videos. Resampling by video widens the overall cardinal-win CI from [0.817, 0.902] to [0.754, 0.960].

## Decisions
1. **Leak threshold stays at 0.5 for FLEURS.**
   - Choosing a cut-off on TVSpeech would fit it to the set that judges it.
   - 0002 change 1 is unchanged: the decoder decides `digit_leak` spans, CTC decides clean spans, and the per-scorer win rates stay in the report as checks.
2. **ε = 0.02 nats per frame and ε_dec = 0.5 nats per span are now fixed.** This closes the calibration step in 0001 §6 and 0002 change 5. They are not changed after any FLEURS run.
3. **Group-level CI as a second CI (amends 0001 §8).**
   - The clip-level bootstrap stays the main CI.
   - Every rate and mean that has a CI also gets a second one from a cluster bootstrap over source groups. It uses the same 1,000 resamples and seed 20261121.
4. **Training-overlap check.**
   - asr-model-scout checks the cards and papers of the Typhoon Whisper models and of TVSpeech for whether the TVSpeech test split was used in training. Research only: no download, no code.
   - Until the check reports, the TVSpeech report carries the caveat that the decoder's 100 % may be inflated by overlap.

## 3. Grouping keys (Accepted)
Based on data-curator's read-only feasibility note of 2026-11-25. Nothing was written or downloaded.

- **TVSpeech: source video id = `clip_id.rsplit("_", 2)[0]`.**
  - All 570 ids match `^(.+)_(\d+)_(\d+)$` with an 11-character YouTube id. The two numbers are millisecond offsets.
  - Four video ids contain `_` themselves (23 clips), so splitting on the first `_` is wrong.
  - The parquet has no video, channel or speaker column. All clips come from `thaipublica-cc/`, so they are probably one channel `[ASSUMPTION]`.
  - There are 18 videos over all 570 clips and 16 over the 198 clips with scored spans. Two of the 16 contribute one clip each.
- **FLEURS: `fleurs_sentence_id`.**
  - It is already in the manifest.
  - There are 495 groups in the 1,447 kept clips: 464 × 3 recordings, 24 × 2 and 7 × 1. No sentence id appears in both dev and test.
  - FLEURS publishes no speaker id, and `gender` is FEMALE for every kept clip. So this grouping covers repeated readings of the same sentence, but not shared speakers or sentences from the same article.
- **Proposed rules (research-lead):**
  - (a) The key is derived inside the eval code from fields the manifest already has. No data or manifest change.
  - (b) Every group is kept as its own cluster, including single-clip videos. A cluster bootstrap handles uneven sizes. The number of groups is reported next to each group CI.
  - (c) The FLEURS report states that the sentence-id CI does not cover speaker or article dependence. No further research into FLoRes article metadata for now.

## 4. Training-overlap check: result (Accepted)
Source: `docs/research/asr-models.md` v2, §7, by asr-model-scout, research only.
- **Verdict: unknown.** The typhoon-whisper-medium card (945a87c) states "TVSpeech is 100 % clean" but does not say how this was checked.
- The CTC head card (da0a5a6) does not mention TVSpeech.
- Over 95 % of the encoder's training data is GigaSpeech2-th, crawled from Creative Commons YouTube. TVSpeech probably comes from a single channel (`thaipublica-cc`) `[ASSUMPTION]`, and no public list exists to check it against.
- **Outcome:**
  - The TVSpeech decoder-alone silver accuracy (462/462) is reported as an **upper bound**, not as an estimate of the decoder's accuracy on other data, using the wording in asr-models.md §7.3 point 5.
  - The overlap check no longer blocks the FLEURS run.
  - Not pursued: a GigaSpeech2 metadata check (gated, needs a login and a download; ruled out by 0000 decision 3) and a public question to the model authors.

## 5. Clarifications after qa Phase A (`qa-reviewer/phase-a-0004-group-ci` @ 167a856)
1. **Minimum number of groups (decided by the user, 2026-11-26).** Answer, verbatim: "Undefined below 10 (Recommended)".
   - A group CI is reported as undefined when its row has fewer than 10 groups.
   - The group count is always shown.
   - This applies on top of 0002 cl. 14, which counts decoder-decided spans. A decoder group CI needs at least 10 decoder-decided spans **and** at least 10 groups containing such spans.
2. **Lead decisions, within the accepted text:**
   - **Where group CIs go.** summary.json gets a separate `group_ci` section, and the main `summary` table stays unchanged, because the clip-level CI stays the main one.
   - **Re-summarize refuses a changed manifest.** It refuses a manifest whose sha256 differs from the one in run_manifest.json. A rebuilt manifest means a new run, not a re-summary (0001 §9).
   - **Grouping key edge cases.**
     - Datasets without a key, such as the TTS fixtures, get no group CI.
     - A FLEURS clip without a sentence id raises an error.
     - A TVSpeech id that does not match `^(.+)_(\d+)_(\d+)$` also raises an error. All 570 real ids match, and qa updates the fake ids in its tests.
   - **Group order.** Groups are taken in order of first appearance in the scores. This is deterministic and reproduces the 0004 evidence figure [0.754, 0.960] exactly, and the build is held to it.
   - **Which group count sets the "fewer than 10" gate in §5.1.** Each CI is gated on the groups that contain the spans its statistic uses:
     - win rates: `n_groups`;
     - mean Δ: `n_groups_ctc` (CTC-decided spans, 0002 cl. 8);
     - mean ΔDEC: `n_groups_decoder`.
     - The qa tests hold under this reading (225672b).

## Consequences
- **Order of work:**
  1. qa-reviewer Phase A adds tests for decision 3.
  2. evaluation-analyst builds it.
  3. qa-reviewer Phase B checks it.
  4. TVSpeech is re-reported with both CIs; the recorded scores can be re-summarized without re-aligning.
- **The FLEURS run** waits only for decision 3 to be built and merged. The overlap check is resolved (§4).
