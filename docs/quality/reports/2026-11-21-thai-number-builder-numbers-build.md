# Phase B report: `thai-number-builder/numbers-build`

- Reviewer: qa-reviewer
- Date: 2026-11-21
- Branch under review: `thai-number-builder/numbers-build` at 862d973
  - 4 commits on top of main 8dd8493: 2db9c7d, 8becaa6, 60936e1, 862d973
- Review method: the reviewed commit was checked out read-only in the qa-reviewer worktree. The builder's worktree was not touched.
- Specs:
  - 0001 §3–4
  - 0002 clarifications 1, 3, 4 and 17
  - 0003 decisions 1–6 and "Lead clarifications after acceptance"
- Round: 1. This is the first delivery of this branch, so no failure repeats an earlier round.

## Verdict: **fail**, with 1 blocking finding (a narrow fix)
Everything in the Phase A suite for `numbers` passes (165 of 165), and the builder's claims reproduce exactly. One accepted rule is broken: numbers after วันที่ (0003 decision 4 and the clarification "วันที่ N stays date"). The new 0003 tests F3-13, F3-14 and F3-15 catch it. Everything else is non-blocking.

## Scope of the diff
`git diff 8dd8493..862d973 --stat` shows 5 files, all under `src/masked_asr_alignment/numbers/` (`__init__.py`, `_thai.py`, `candidates.py`, `normalize.py`, `spans.py`), 1,047 insertions. `git diff 8dd8493..862d973 -- tests/` is **empty**.

## Test results
The command was `MASKED_ASR_DATA_DIR=<main>/data MASKED_ASR_MODELS_DIR=<main>/models uv run --frozen pytest`. `MASKED_ASR_RUN_MODEL` was not set.

| Suite | Total | Pass | Fail | Skip | Failure reasons |
|---|---|---|---|---|---|
| Phase A suite on main (as claimed) | 369 | **205** | **155** | **9** | all `ModuleNotFoundError`: eval 74, align 39, scoring 33, constants 9 |
| plus the new `tests/test_numbers_0003.py` (42 items) | 411 | 244 | 158 | 9 | 155 `ModuleNotFoundError` as above, plus **3 assertion failures**: F3-13, F3-14, F3-15 |

- **Builder's claim of 205 / 155 / 9: confirmed.**
- **NORM-21 … 24 pass.** NORM-24 ran on the real data (`data` marker, not skipped).
- Every `numbers` test file passes: normalize 53, spans 35, candidates 51, recover 14.
- The `data` tests ran rather than skipping: 13 data-loading and 11 manifest tests pass.

## Builder's claims

| Claim | Result |
|---|---|
| 205 pass / 155 fail / 9 skip; failures only `ModuleNotFoundError` for align, scoring, eval, constants | confirmed |
| NORM-21 … 24 pass | confirmed |
| `numbers.spoken_approximations(text) -> list[(start, end)]` and `numbers.tv_arabic_digits(text) -> bool` exported | confirmed (`numbers/__init__.py:33-56`, `spans.py:404-411`); added to the catalog and tested (F3-00, F3-09 … 11) |
| Dry run: FLEURS price 6 / time 21 / phone 0 / date 112 / plain 316; TVSpeech 12 / 8 / 0 / 73 / 640; 15 `tv_arabic_digits` clips; 17 approximations | **reproduced exactly**. I read the builder's `scratchpad/dryrun.py` first (it reads and prints only), then ran it against 862d973. Also: FLEURS has 286 clips with spans, matching the 286 kept rows with digits from the Phase B data review. 9 of the 15 `tv_arabic_digits` clips have word spans, as 0003 says. §3.6 skips exactly 1 clip, the ½/¾ one. |
| Pyright: unused local `sep` at `candidates.py:124` | **Dead code, not a missed use.** Decision 2 reads "." and ":" both as จุด, so the separator never changes the output. `spans.py:133` does use its own `sep`, to tell ":" (always a clock time) from "." (clock only with a cue). Suggest `hour, _, minute = clock.groups()`. Non-blocking. |

## Spec review

| Rule | Where | Result |
|---|---|---|
| §3.1–3.3, 0002 cl. 4 and 17: ํา, ฌ→ช, the ฯ table, Thai digits, ๆ, abbreviations, zero-width characters | `normalize.py:112-122` | OK. U+200B becomes a space before ๆ expansion, so "ช้า​ๆ" → ช้าช้า. The ฯ and abbreviation tables match the ones 0003 records. |
| §3.4–3.5, 0002 cl. 3 and 17: strip punctuation, symbols, spaces, Latin, zero-width | `normalize.py:125-138` | OK. Characters such as ½ and ¾ survive, so §3.6 skips the clip (0003 dec. 6; F3-20). |
| 0002 cl. 1: other spans in the context are cardinal, or as transcribed on TVSpeech | `candidates.py:176-217` | OK (CAND-13 … 15) |
| 0002 cl. 4: phone cardinal by group, leading 0 read ศูนย์ | `candidates.py:118-122`, `_thai.py:117-127` | OK (CAND-16) |
| 0003 dec. 1: "N ปี" is `plain` with ปี in the span; `date` is calendar only; วันที่ N is `date` | `spans.py:176-191` | OK for Arabic digits (F3-01 … 03). **Not OK for number words after วันที่: see B1.** |
| 0003 dec. 2 and the ":" clarification: clock main pair, minute dropped at 00, โมง and จุด as variants | `candidates.py:123-131` | OK (F3-04 … 08) |
| 0003 dec. 3: Arabic digits stay in TVSpeech, and the clip is flagged | `spans.py:409-411`, `candidates.py` context | OK (F3-09, F3-10) |
| 0003 dec. 4: approximations excluded and counted; with a date cue, the pair is a digit-read number | `spans.py:316-338` | OK after ปี, an era word or a month name (F3-11, 12, 16). **Fails after วันที่ (B1).** The "consecutive" reading is narrow (N2). |
| 0003 dec. 5: a bare 4-digit year only with no unit, classifier, % or comma after it | `spans.py:204-205`, `_thai.py:179-188` | OK (F3-17) |
| 0003 dec. 6: other currencies; เหรียญ only as เหรียญสหรัฐ | `_thai.py:27-29` | OK (F3-18, F3-19) |
| Project limits | `src/` | LIM-00 … 06 pass. The module uses no network, pickle or `trust_remote_code`. |

## Findings

### Blocking
| # | Where | Finding |
|---|---|---|
| **B1** | `spans.py:266-275` (`_morphemes`), `spans.py:329`, `spans.py:171` | **Numbers after วันที่ are split or lost when newmm glues ที่ to the first digit word.** newmm splits "วันที่หนึ่ง", "วันที่สอง", "วันที่สาม", "วันที่สี่" and "วันที่หก" as วัน\|ที่X. `_morphemes` keeps only tokens made entirely of number morphemes, so the first digit word disappears into the context. The results: (1) **"วันที่สามสิบเอ็ดธันวาคม" is recovered as 11** (a `date`, cardinal, text "สิบเอ็ดธันวาคม") with สาม left in the context, so the generated digit candidate "…สามหนึ่งหนึ่งธันวาคม" is not a reading of 31; (2) **"วันที่สองสาม" gives สาม = 3, `plain`**, where decision 4 requires one digit-read `date` = 23; (3) **"วันที่หนึ่งมีนาคม" gives no day span at all**, where it should be detected, flagged `single_digit`, and counted. On real data this affects 1 of the 7 TVSpeech "วันที่ + number word" cases (`NDR985mXdBY_154784_184032`, case 3, a single-digit day that would be excluded anyway). It is blocking because the output is silently wrong for an input class that the accepted rule names explicitly (วันที่ is a listed date cue, and "วันที่ N stays date"), and the fix is narrow. The tests that capture it are F3-13, F3-14 and F3-15. A suggested fix: when a token is วัน followed by ที่ + a number morpheme, re-split it as วันที่ + the number before collecting morphemes. Do **not** do this for every ที่, because of N3. |

### Non-blocking
| # | Where | Finding |
|---|---|---|
| N1 | `candidates.py:124` | `sep` is unused dead code (see the claims table). Use `_`. |
| N2 | `spans.py:325-332` | Decision 4 ("two consecutive single-digit words") is implemented as **ascending consecutive values** (n, n+1) only. So สามสี่ and สองสาม are approximations, but สามห้า, สี่สาม and ห้าเจ็ด become digit-read numbers (`ราคาสามห้าบาท` gives price 35, digit). This is defensible: otherwise every two-digit digit reading such as สองศูนย์ would be an approximation. But the accepted text doesn't say it. See question 1. |
| N3 | `spans.py:266-275` | **The ที่ + digit-word gluing is also outside วันที่, and there it is ambiguous.** It happens in TVSpeech twice. `4OjNzVsrxBI_749664_778912` "ปีที่สี่\|สิบล้าน" is a genuine ordinal ("year four, ten million"), and the build's 10,000,000 is right. `5nc1cE0oRQM_1290336_1319584` "ราคาอยู่ที่สี่\|พันเหรียญ" means "at 4,000", but is recovered as **1,000** (`plain`, cardinal, a scored silver span). See question 2. |
| N4 | `candidates.py:123-131` | A written โมง (`10:05 โมง`) becomes นาฬิกา in both main readings. Decision 2 allows this ("plus นาฬิกา when a unit is written"; โมง is a variant), but it means the main pair doesn't keep the written unit word. Recorded here for the variant table. |
| N5 | 0003 coverage table | The coverage table in 0003 predates decisions 1, 5 and 6. The build now gives FLEURS price 6, date 112, plain 316, and TVSpeech date 73, plain 640. The Gate 4 table should use the dry-run numbers above. |

## Tests added (Phase A additions on this branch)
`tests/test_numbers_0003.py` has 42 items, F3-00 … F3-20, cataloged in `docs/quality/catalog.md`:
- the exports;
- decision 1, including วันที่ N;
- decision 2 and ":";
- decision 3;
- decision 4, including B1 as F3-13 … 15;
- decision 5;
- decision 6, including ½ and ¾.

On 862d973, 39 pass and 3 fail (B1). The catalog also adds `spoken_approximations` and `tv_arabic_digits` to the `numbers.spans` interface.

## Questions (to research-lead)
1. **N2:** does "two consecutive single-digit words" in decision 4 mean consecutive *values* (n, n+1, as built), or any two adjacent digit words? The second would also catch สามห้า, but it would turn every two-digit digit reading without a date cue (สองศูนย์) into an approximation.
2. **N3:** outside วันที่, how should "ที่ + digit word + multiplier" be split? It is an ordinal in "ปีที่สี่ สิบล้าน" and a quantity in "อยู่ที่สี่พัน". Accept the build's ordinal default (1 known wrong span), or exclude such spans as ambiguous and count them?
3. **B1 scope:** besides วันที่, should other date cues that newmm might glue (for example "ปีที่", "ครั้งที่", where the ordinal is not a date) be left alone? My suggested fix is limited to วันที่.

---

## Addendum, round 2: re-check at cd2ace2 (2026-11-21)

- **Delivery:** 1 commit on top of 862d973 ("numbers: split ที่ off a glued number word (qa B1, N1)"). It touches only `numbers/spans.py` (`_morphemes`, `spans.py:263-282`) and `numbers/candidates.py:124`. `git diff 862d973..cd2ace2 -- tests/` is empty.
- **Spec:** 0003 "Lead clarifications after acceptance", the items raised by qa-reviewer: the ที่ rule, ordinals after ปีที่/ครั้งที่, and the (n, n+1) approximation rule.
- **Method:** cd2ace2 was checked out detached in the qa-reviewer worktree, with this branch's `tests/test_numbers_0003.py` copied in. The builder's worktree was not touched.

### Verdict, round 2: **pass with notes**
B1 and N1 are fixed. There are no blocking findings, and the splitting of ที่ introduced no regression. One non-blocking note (R2-N1) says the builder's "scored set unchanged except N3" is not exact. R2-N2 records an error in my round-1 wording that the lead's rule inherited.

### Builder's claims

| Claim | Result |
|---|---|
| With `test_numbers_0003.py`: 247 / 155 / 9, all 155 failures `ModuleNotFoundError`; F3-13, 14, 15 pass | **confirmed** (411 items; failures: eval 74, align 39, scoring 33, constants 9) |
| TVSpeech dry run 12 / 8 / 0 / 74 / 692; FLEURS unchanged | **confirmed**. FLEURS is 6 / 21 / 0 / 112 / 316 again. TVSpeech single-digit spans rose 263 → 316 (+53); approximations stay 17; `tv_arabic_digits` stays 15. |
| "The 53 new spans are all single-digit ordinals and are left out, so the scored silver set is unchanged except that N3 is now 4000" | **Partly.** The scored *counts* are unchanged (date 36 / 33, plain 23 / 354), but a span-by-span diff of 862d973 vs cd2ace2 changes **3** scored spans, not 1 (R2-N1). The 53 added single-digit spans are correct. |
| Side effect: "อยู่ที่หนึ่งจุดสามหนึ่ง" becomes the decimal 1.31, single-digit, left out | confirmed (now F3-21). This follows the recorded rule that decimals with a one-digit integer part are `single_digit`. |
| N1: `sep` removed | confirmed (`hour, _, minute`) |

### Regression search for "split ที่ off generally"
- **Span-by-span diff of all 1,188 → 1,241 spans** (FLEURS and TVSpeech): 56 added and 3 removed. FLEURS is unchanged. The 3 removals are replaced by the 3 changed spans in R2-N1. The other 53 additions are single-digit TVSpeech spans, mostly ordinals such as ที่หนึ่ง and ที่สอง, all left out.
- **Candidate texts:** for all 463 scored TVSpeech spans, the main candidate texts are **identical** to 862d973, apart from the 3 spans whose offsets changed. The new single-digit "other spans" are written as transcribed (they carry a label), so no context changed.
- **The regex only fires when the whole remainder of the token after ที่ is number words** (`_GLUED_THI_RE` with `fullmatch`). So words that merely start with a number word don't match: ที่สามารถ, ที่สี่แยก, คนที่หกล้ม, ที่ห้าม, ที่เก้าอี้ and ที่สองแง่สองง่าม give no spans (now F3-23).
- **ที่ inside a non-number word** (เจ้าหน้า\|ที่สอง, สถาน\|ที่สาม, หน้า\|ที่หนึ่ง): only single-digit spans result, and they are left out (F3-24).
- **Pre-existing, not caused by cd2ace2:** after a *separate* ที่ token, a lone multiplier homograph is still a span (ที่แสนหวาน → 100000, ที่พันกัน → 1000, ที่ร้อยเรียง → 100). In the real TVSpeech data all 50 lone-multiplier spans are genuine numbers (ร้อยเปอร์เซ็นต์, สิบกว่าปี, หมื่นคน, …), so there is no current impact.

### Findings, round 2

| # | Severity | Where | Finding |
|---|---|---|---|
| B1 | **resolved** | `spans.py:263-282` | F3-13, F3-14 and F3-15 pass. Day 31, digit-read 23, and the single-digit day 1 are all handled. |
| N1 | **resolved** | `candidates.py:124` | `sep` replaced by `_` |
| N3 | **resolved** | TVSpeech `5nc1cE0oRQM_1290336_1319584` | "ราคาอยู่ที่สี่พันเหรียญ" → 4000 |
| R2-N1 | non-blocking | TVSpeech, 3 scored spans | The scored set changed in 3 spans: **(a)** `5nc1cE0oRQM…` 1000 → 4000, correct (N3). **(b)** `4OjNzVsrxBI_749664_778912` "พอปีที่สี่สิบล้านชุดแรก": 10,000,000 → **40,000,000**. The transcript has **no space** between สี่ and สิบล้าน, so the rule joins them. In context it means "by year four, ten million", so the new value is rule-consistent but semantically wrong (see R2-N2). **(c)** `NDR985mXdBY_154784_184032`: the day span is now "หนึ่งมีนาคม", so the year span shrank from "มีนาคมสองห้าหกเจ็ด" to "สองห้าหกเจ็ด". The value (2567, digit, date) is unchanged. It is consistent with "15 มกราคม 2567" (day with the month, then the year). |
| R2-N2 | non-blocking (reviewer error) | this report, round-1 question 2 | **Round-1 question 2 quoted the TVSpeech case as "ปีที่สี่ สิบล้าน", with a space. The transcript has none.** The round-1 findings table wrote it "ปีที่สี่\|สิบล้าน", where `\|` meant a token boundary. The lead's clarification copied the spaced version as its example, so the rule's own example ("separate, because of the space") does not match the real clip, which now gives 40,000,000. The impact is 1 scored silver span: its label (`cardinal`) is still right, and its cardinal candidate still equals the transcript. |

### Tests added in round 2
`tests/test_numbers_0003.py` has 14 more items, F3-21 … F3-24 (56 in total). All pass on cd2ace2.
- **F3-21 (×3):** the lead's examples. อยู่ที่สี่พันเหรียญ = 4000; ปีที่สี่ สิบล้าน (with the space) = 4 and 10,000,000; อยู่ที่หนึ่งจุดสามหนึ่ง = 1.31, single-digit.
- **F3-22 (×2):** ordinals after ปีที่ and ครั้งที่ are `plain`.
- **F3-23 (×6):** words starting with a number word after ที่ are not numbers.
- **F3-24 (×3):** ที่ inside a word yields only single-digit spans.

The full suite on cd2ace2 is then 425 items: 261 pass, 155 `ModuleNotFoundError`, 9 skip.

### Questions, round 2 (to research-lead)
1. **R2-N1(b) / R2-N2:** with no space, "ปีที่สี่สิบล้าน" now gives 40,000,000, but the speaker means "year four, ten million". Should an ordinal digit word after ปีที่ or ครั้งที่ stay a separate single-digit ordinal even without a space? Or is the rule as written ("unless a space separates them") final, accepting 1 semantically wrong scored span?
2. Lone multiplier homographs after a separate ที่ (ที่แสนหวาน → 100000) are pre-existing and don't occur in the current data. Leave them as they are, or add a rule before new data arrives from the data-curator scouting?
