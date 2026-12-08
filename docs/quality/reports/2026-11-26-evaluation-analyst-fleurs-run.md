# Phase B report: `evaluation-analyst/fleurs-run` (FLEURS run and its Draft report)

- Reviewer: qa-reviewer
- Date: 2026-11-26
- Branch under review: `evaluation-analyst/fleurs-run` at 3919e4f, one commit on 10b351a (also its parent). Builder worktree: `.claude/worktrees/agent-ad9f2eb62264d6ced`.
- qa branch: `qa-reviewer/phase-b-fleurs-run`. It changes only `docs/quality/` (catalog: PLAN-02 retired, check proposals PROP-08a/b and PROP-10a–e; this report). No test was added or changed, so the suite stays at 703 items.
- Runs checked, read-only, in the main checkout: `data/runs/20261126-fleurs-full-10b351a/`, `data/runs/20261126-tvspeech-full-10b351a/`, `data/runs/20261125-tvspeech-full-b69f3be/` (comparison), and the derived files in `data/results/20261126-fleurs-full-10b351a/` and `data/results/20261126-tvspeech-full-10b351a/`. Nothing was written there. All my outputs went to the session scratchpad.
- Spec: 0001 §2, §4, §8, §9; 0002; 0003; 0004 (all); `docs/research/asr-models.md` §7; catalog PLAN-08, PLAN-10.
- Round: 1 for this report. No finding repeats a failure from an earlier round. No earlier qa round reviewed a run report.

## Verdict: **fail** (one blocking finding, B1, wording only)

**Re-check at 833d3a5 (end of this report): pass with notes.** B1 is fixed, and so are N1–N4. N5 is open, information only. My B1 table below was wrong in two cells; the correction is in the re-check.

Every number I checked reproduces exactly from the run files. That covers every row of every table in §2, §3, §4, §6 and §7, plus the §6.1 lists. Provenance holds: both runs are at 10b351a with `git_dirty: false`, use the fixed settings, cover 570/570 and 1,447/1,447 clips, and have 0 errors. The FLEURS gate is reportable with `settings_match: true`, and the TVSpeech scores are byte-identical to b69f3be. All the required content is present.

The one blocking finding is a claim stronger than the evidence. In §7 and §8 the report states as fact that, for 3 time spans, the main pair "does not contain the reading the speaker used" ("the spoken reading", bolded in §8). FLEURS has no labels (0001 §2). For one of the three spans, the decoder's own sentence CE and the CTC score both prefer the main cardinal over the variant. Two of the three are `latin_adjacent` spans, which 0001 §3.7 keeps out of the main rate. The fix is a wording change, and no number changes.

## Builder's claims

| Claim | Result |
|---|---|
| Only `docs/reports/2026-11-26-fleurs-run.md` changed | **Confirmed.** `git diff 10b351a..evaluation-analyst/fleurs-run --stat`: 1 file, +408. `git diff 10b351a..evaluation-analyst/fleurs-run -- tests/ src/` is empty. |
| 684 passed, 19 skipped at 10b351a | **Confirmed** in the builder's worktree: `uv --directory <builder-worktree> run --frozen pytest`: 684 passed, 19 skipped (12 s). |
| Run files' sha256 (report lines 20–24) | **Confirmed**, every printed prefix and suffix: the four files of each new run, the recorded run's `scores.jsonl` and `exclusions.jsonl`, both manifests (full hashes), and the derived files and scripts (`analysis.json`, `analyze_fleurs.py`, `extra.json`, `extra_fleurs.py`, `compare_vs_b69f3be.json`, `compare_runs.py`, TVSpeech `analysis.json`). |
| Recorded TVSpeech run unchanged | **Consistent.** Its `scores.jsonl` hashes to the value in the TVSpeech report (28412ff1…175b), its `exclusions.jsonl` equals the gate run's (724c5e56…ec82), and its mtimes are still 2026-11-25 23:16:36. I cannot see "before" hashes for its `summary.json` and `run_manifest.json`; they are now `c3e3f986…61be` and `d05d0a2a…8bcd` (N4). |
| No attribution lines | **Confirmed.** |

## 1. Provenance

| Check | FLEURS `20261126-fleurs-full-10b351a` | TVSpeech gate `20261126-tvspeech-full-10b351a` |
|---|---|---|
| git commit, dirty | 10b351ab…, `false` (summary.json and run_manifest.json) | 10b351ab…, `false` (both files) |
| eps / eps_dec / leak threshold | 0.02 / 0.5 / 0.5 (top level and `constants`) | 0.02 / 0.5 / 0.5 |
| resamples / seed | 1000 / 20261121 (`n_resamples`, `bootstrap_seed`, `constants`) | 1000 / 20261121 |
| clips selected / manifest | 1447 / 1447 | 570 / 570 |
| clip errors | `n_error` 0, `clip_error` 0, `candidate_error` 0 | 0, 0, 0 |
| manifest sha256 | `bd40b837…b9d3`, equal to the file now | `49fedfd8…28cd`, equal to the file now |
| gate | `fleurs_report_gate`: `reportable: true`, "prior check passed", `prior_check_flag: false`, `gap_points: 0.0`, `full_tvspeech_run: true` (570/570), `tvspeech_n_error: 0`, `settings_match: true`, `settings_mismatches: {}`; the same block in run_manifest.json | `prior_check`: 58/58 digit-spoken, 404/404 cardinal-spoken, gap 0.0, `flag: false`, `stop: false` |

**TVSpeech gate vs b69f3be.** `scores.jsonl` has the same sha256 in both runs (`28412ff1bb75…705175b`), so the two files are byte-identical, and so is `exclusions.jsonl` (`724c5e56…ec82`). I diffed `summary.json` myself. The only differences are `git_commit`, `timing`, and the new `grouping_key` and `group_ci` sections. `group_ci` equals `data/results/20261126-tvspeech-full-b69f3be-group-ci-707feb9/resummary.json` in every value (overall [0.7537, 0.9596], 16 groups). `run_manifest.json` differs only in `git_commit`, `created_unix` and the new `constants.MIN_GROUPS_FOR_CI`. This matches report §5 and `compare_vs_b69f3be.json`.

## 2. Numbers: what I reproduced and how

1. **Summary and group CIs, with the merged eval code.** In my worktree (10b351a), I ran `metrics.summarize` and `metrics.group_cis` on `span_results_from_records(read_score_records(scores.jsonl))`, using the run's own settings. Script: `qa_repro_summary.py` in the session scratchpad. Then I diffed the result against the recorded `summary.json`. For both runs, `group_ci` is equal in every value. `summary` is equal in every value except `n_single_digit` and `n_single_digit_source`. The driver fills these from the exclusion counts, which are not in `scores.jsonl`, and they equal `exclusions.counts.single_digit` (FLEURS 3 / 75 / 78).
2. **Everything else, independently of the analyst's scripts.** I wrote a separate script from the raw records (`qa_repro_extra.py`, `qa_repro_variants.py`). It covers:
   - the clip split;
   - the leak-posterior bins;
   - each scorer alone;
   - the silent-prior lean;
   - the prior-subtracted rates;
   - the 13 digit winners;
   - the ties;
   - the `latin_adjacent` list;
   - the 39 decoder-vs-CTC-sentence rows;
   - the span groups;
   - the variant table.
3. **The analyst's scripts.** I re-ran `analyze_fleurs.py` and `extra_fleurs.py`, read-only, with their outputs in the scratchpad. `extra.json` is byte-identical. `analysis.json` has the same content, but two keys of `scored_clips_by_split` come out in a different order (N5).

Report tables against the recorded or recomputed values (✓ = equal at the printed precision):

| Report part | Rows checked | Result |
|---|---|---|
| §2 table (spans found, single-digit, vocab skip, scored, `latin_adjacent`, main, groups all / CTC / decoder, `digit_leak`, decoder- and CTC-decided, `bpe_cross`, `multi_span`, ties) | all 5 formats and overall, every row | ✓ (e.g. overall 455, 78, 2, 375 (264), 23, 352 (248), 84 / 49 / 57, 202, 195, 157, 24, 220, 3) |
| §2 text | 1,161 / 21 / 1 / 264 clips; test 199, dev 65; spans found 6 / 21 / 0 / 112 / 316 = 0003; 0 approximations, `decoder_too_long`, variants over the limit, `candidate_error`, `clip_error`; `bpe_cross` shares 6.4 % / 9.9 %, time 42.9 %, plain 6.3 % / 9.3 % | ✓ |
| §2 leak posterior | 86 / 204 / 85; 202 > 0.5; median 0.573; time 19 of 21 ≥ 0.88 | ✓ |
| §3 win-rate table | price, time, date, plain, overall: n (clips), cardinal rate, clip CI, group CI (g), digit rate and both mirrored CIs, CTC- and decoder-decided rates (n) | ✓ every cell (overall 0.959, [0.937, 0.979], [0.931, 0.980] (84); digit 0.041, [0.021, 0.063], [0.020, 0.069]; 0.978 (157), 0.944 (195)) |
| §3 undefined below 10 | price (2), time (4) undefined for the win rate; mean Δ undefined (0) for both; ΔDEC price undefined (n < 10 and g 2), time clip CI defined, group CI undefined (4) | ✓; matches `*_group_ci_defined` and 0004 §5.1/§5.2 |
| §3 mean Δ / ΔDEC table | every cell, including medians and n | ✓ (overall 2.439 [2.041, 2.857] [1.832, 3.030] (49), 1.640, 157; 15.07 [13.85, 16.30] [13.43, 16.96] (57), 14.71, 195) |
| §3 text | 0 skipped resamples; group wider at both ends except the lower end of the date ΔDEC; no defined CI includes 0; 13 digit wins and 3 ties (10 date, 1 time, 2 plain "403"); `latin_adjacent` 0.565 (0.833 / 0.600 / 0.417), 9 of 12 plain are 802.11 | ✓ |
| §4 tables and text | each scorer alone (all rows); CTC on 57 decoder-decided dates: digit 35, cardinal 20, tie 2, and cardinal on all 47 CTC-decided; silent lean +4.1 (84 %), date +3.0 (77 %), plain +4.3 (88 %), time +9.3 (80 %), price +4.6 (100 %); 150 / 195; prior-subtracted table (all rows) | ✓ |
| §6 table | agreement, CTC–decoder agreement, decoder vs CTC sentence, both flip shares, per format and overall | ✓ every cell (348 / 349, 154 / 154, 156 / 195, 0 / 154, 1 / 175 with 20 excluded) |
| §6.1 A, D, E, F, G, H | the 1 span-vs-sentence disagreement; the 1 decoder flip (Δ +0.655, ΔDEC +3.34); the 3 ties; the 23 `latin_adjacent` spans; the 13 digit winners with Δ, ΔDEC, leak p and silent lean; 119 span groups (114 × 3, 5 × 2), 107 agreeing, and the 12 others | ✓ every row |
| §6.1 C | 39 rows: 38 cardinal vs CTC digit plus 1 the other way; date 23, plain 15, time 1; Δ −0.859 … −0.023; leak p 0.512 … 0.998 | ✓ |
| §7 variant table | all 5 rows: spans (clips), deciding scorer, beats (ties), best of three, CTC mean (median), decoder mean (median), and the 4 rows with a win or tie | ✓ (see §4 below for the rule) |
| §1 runtime | driver timing in `summary.json`; 5,889 s wall and 22.3 + 5.0 s CPU (`fleurs-run.log`); TVSpeech 267.0 s wall; RSS 0.805 GB and 1.66 GB | ✓ |

## 3. Required content

| Item | Where | Result |
|---|---|---|
| "reported without ground truth"; no silver accuracy for FLEURS | lines 9, 110, 149–151, 386 | present; no FLEURS accuracy anywhere |
| 0004 §3(c) caveat (sentence id does not cover speaker or article dependence) | §8, lines 388–391 | present |
| Training on FLEURS not stated (asr-models.md §7.3 point 6) | §8, line 387 | present, consistent with §7.3 point 6 and rows 6 and 19 |
| No pooling of TVSpeech and FLEURS (0001 §8) | lines 10, 399; TVSpeech only in §5 and in its own row in §7 | present; no pooled figure. §4 sets the FLEURS date lean beside the TVSpeech one as a comparison, which is not pooling |
| PLAN-10: the 13 dropped ids | §1, lines 42–60 | present; ids and durations equal `fleurs_th_th.meta.json` `dropped` (13, same order) and run_manifest `dropped_clip_ids`; none is in the manifest; per split 10 test + 3 dev |
| PLAN-10: TVSpeech credit, licence version unknown | §1, line 33 | present: `typhoon-ai/TVSpeech` @ b5cca17, arXiv:2601.13044 (asr-models.md §7.2 row 18), "CC-BY", version unknown (0001 §2) |
| PLAN-10: prior-check stop rule and result | §5, lines 189–219 | present: the 0002 change 6 rule, the gate conditions, 58/58 vs 404/404, gap 0.00, `stop: false`, gate reportable; the 0004 §4 upper-bound caveat |
| PLAN-10: provenance | lines 13–24, §1 | present and verified (§1 above) |
| PLAN-08 secondary variant table, out of the main win rate | §7 | present; stated as out of the main rate. `span_results_from_records` ignores variants, so `summarize` cannot include them |

## 4. The PLAN-08 comparison rule

**Judgement: consistent with 0001 §4, and the numbers reproduce. Three gaps (N3) should be closed before the rule is reused or built.**
- 0001 §4 asks only that variants be "generated and scored but kept out of the main win rate" and "reported as a secondary table". The rule does that.
- Comparing on the main pair's W follows 0002 cl. 5. W is shared, so the CTC per-frame comparison has no window-length bias, as in the main comparison.
- Using the span's deciding scorer and tie rule (ε 0.02, ε_dec 0.5) follows 0002 change 1. Using the sentence CE on `bpe_cross` spans follows 0002 change 4.
- Leaving out CIs is allowed, because the spec asks for none.
- Comparing with the main cardinal matches 0001 §4's own example (สิบโมง vs สิบนาฬิกา). Every variant in these runs (`cardinal_mong`, `cardinal_jud`, `cardinal_nalika`) is a cardinal-family form.

Reproduction: I recomputed the table from the 36 FLEURS and 2 TVSpeech variant records, and every cell matches.
- FLEURS main: `cardinal_mong`, 12 (9), 0 wins and 1 tie, best 0, CTC −1.056 (−0.892), decoder −8.90 (−9.51). `cardinal_jud`, 1 win, best 1, −2.585 (−1.991), −30.84 (−30.19).
- FLEURS `latin_adjacent`: `cardinal_mong`, 1 / 1, −0.275 (−0.291), −4.25 (−6.80). `cardinal_jud`, 1 / 1, −0.607 (−0.535), −13.12 (−17.79).
- TVSpeech: `cardinal_nalika`, 2 (2), decoder 1 and CTC 1, 0 wins, −2.802, −9.53.

The decoder column uses the sentence CE on 9 of the 12 main FLEURS time spans (all `bpe_cross`). With the span CE throughout, those two means would be −6.95 and −28.84, so the column follows the stated rule.

## Findings

### Blocking

**B1. §7 and §8 state the spoken reading on an unlabelled set.**
- Where: `docs/reports/2026-11-26-fleurs-run.md:375` ("For those spans, the main digit/cardinal pair does not contain the reading the speaker used") and `:393` ("**The main pair does not always contain the spoken reading** (§7). For 1 main time span and 2 `latin_adjacent` time spans, a variant fits far better than either main reading").
- Why it blocks:
  - FLEURS results are reported without ground truth (0001 §2, and the report's own line 9). These sentences assert what the speaker said, which is the kind of claim the brief rules out ("calling FLEURS winners 'the spoken reading'").
  - The evidence is also weaker than "far better" in all three cases (decoder CE values from the records; digit CE in parentheses):

| Span | Variant | Span CE: variant / cardinal (digit) | Sentence CE: variant / cardinal (digit) | CTC: variant − cardinal (nats/frame) |
|---|---|---|---|---|
| test/14078229348975221602 s0, 12.00 นาฬิกา (main) | `cardinal_jud` | 2.00 / 10.98 (10.22); mean per token 0.074 / 0.915 | 14.82 / 22.85 (23.55): agrees | −0.117: **prefers the cardinal** |
| test/12537282641170654080 s0, 06.30 (`latin_adjacent`) | `cardinal_jud` | 0.55 / 12.16 (9.57) | **37.74 / 36.77 (44.32): prefers the cardinal** | −0.182: **prefers the cardinal** |
| test/2139244420629869820 s0, 06.30 (`latin_adjacent`) | `cardinal_mong` | 1.09 / 6.64 (26.73) | 55.97 / 61.40 (81.18): agrees | +0.234: agrees |

- For the second span, only the summed span CE favours the variant. The decoder's own sentence-level cross-check (0002 cl. 7) and CTC both favour the main cardinal.
- Two of the three spans are `latin_adjacent`. Their Latin neighbour is removed from the target (0002 cl. 3), and 0001 §3.7 keeps such spans out of the main rate for exactly that reason.
- Fix, wording only:
  - Say that the scorers prefer a variant on these spans. Name the measure that does (decoder span CE). State that the sentence CE and CTC disagree on 12537282641170654080 s0 and that CTC disagrees on 14078229348975221602 s0. State that only listening can tell which reading was spoken.
  - The §8 bullet becomes something like "A variant scores far better than both main readings on 1 main and 2 `latin_adjacent` time spans (decoder span CE; not all measures agree)."
  - Optionally, `:245` (§6.1 A, "The speaker probably used this mixed reading") should add that CTC prefers the main cardinal on this span (−0.117). It is already hedged and labelled, so it does not block on its own.

### Non-blocking

**N1. §3's reading of the group CI understates the widening, and its reasoning runs the wrong way.**
- Where: `docs/reports/2026-11-26-fleurs-run.md:145`.
- What the report says: grouping "widens the CIs only a little" and "the clip CI therefore overstates the precision only moderately", because the recordings of a sentence "mostly agree".
- Measured widths (group over clip):

| Statistic | Overall | Plain | Date |
|---|---|---|---|
| Win rate | +19 % | +45 % | +13 % |
| Mean Δ | +47 % | +58 % | +36 % |
| Mean ΔDEC | +44 % | +57 % | −6.5 % (narrower) |

- For the means, 40–60 % wider is not "a little".
- The reasoning is also inverted. Recordings that agree within a sentence are exactly what makes clip resampling overstate precision, because three near-copies count as three observations. The win-rate CIs widen little mainly because the rate is near 1.
- Suggest giving the width ratios and dropping the causal sentence.

**N2. Some smaller claims need a label or a hedge.**
- `:390`: "sentences from the same FLoRes article share topics and number styles (for example 802.11 in sentences 1811 and 1850)". Nothing establishes that 1811 and 1850 come from one article, and 0004 §3(c) rules out article research for now. Label it `[ASSUMPTION]`, or say "may come from the same article".
- `:183`: "For those spans, the audio, not the prior, decided." The supportable statement is that the audio-conditioned score overrode the silent-input prior. Add that 10 of these 11 margins are under 3.5 nats (§6.1 G).

**N3. Gaps in the PLAN-08 rule (judged consistent above).**
- (a) `:353`: "every generated variant is a form of the cardinal reading" does not hold in general. `digit_o` (0003 "Readings": โอ variants are generated for phone numbers) is a digit-family form. Compared with the main cardinal, it would be measured against the wrong reading. No such record exists today, but the rule should say that a digit-family variant is compared with the main digit reading, or the spec should decide.
- (b) The rule uses the main pair's `span_bpe_cross` flag. It does not say what happens when only the variant has a token crossing the span edge. Its span CE would then not be comparable, which is the 0002 cl. 16 logic. I checked all 38 variant records: in this data, no variant crosses on a span whose main pair does not.
- (c) The decoder column header at `:360` reads as span CE throughout. It is the sentence CE on 9 of the 12 main time spans, and the header should say so.

These are spec questions for research-lead before PROP-08a can be built.

**N4. The recorded TVSpeech run's hashes are not all printed.** `:22` says the recorded run's four files have the same sha256 before and after this work. I can confirm only `scores.jsonl`, against the TVSpeech report. `exclusions.jsonl` equals the gate run's, which is consistent. The report does not print the hashes of the other two (summary.json `c3e3f986…61be`, run_manifest.json `d05d0a2a…8bcd`). Printing all four would make the claim checkable.

**N5. Key order in `analysis.json` is not deterministic.**
- `analyze_fleurs.py` builds `scored_clips_by_split` from a set, so a re-run can order `test` and `dev` differently. My re-run did, and the bytes and sha256 then differ, although the content is equal.
- The script and print-helper mtimes (20:27) are later than `analysis.json` (20:21). The re-run still shows that the hashed script reproduces the content. Sorting the keys would make the printed sha256 reproducible.
- Information only. No number depends on it.

## Project limits
- Nothing under `src/` or `tests/` changed. `tests/test_project_limits.py` passes: no `trust_remote_code=True`, no network inference.
- The report says both runs set `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Nothing in the run files contradicts it.
- No download or model run was needed for this review.

## Catalog changes on this branch
- **PLAN-02 retired.** The user's answer, verbatim: "Retire it (Recommended)". It is superseded by 0004 decision 1, and the fixed threshold is CON-10.
- **PLAN-08 and PLAN-10 stay `planned`.** Their check proposals are recorded with the new status `proposal`:
  - PROP-10a–e: dropped ids against the meta file, the TVSpeech credit and licence, the stop rule and gate equal to `fleurs_report_gate`, the fixed caveats, and the provenance hashes.
  - PROP-08a/b: a public `variant_table` builder with synthetic tests, then a report-equals-builder check.
- **What the proposals need first.**
  - PROP-10a–e: research-lead must fix literal markers or a required provenance row, because matching free prose is brittle.
  - PROP-08a/b: a spec decision on the variant rule, including N3 (a) and (b).
- Nothing is built yet.

## Open questions for research-lead
1. B1: is the proposed wording acceptable, or should §7 and §8 also drop the 2 `latin_adjacent` spans from the claim, since they are outside the main rate?
2. PLAN-08 (N3): should the analyst's rule become the spec rule? If so, what is the pairing for digit-family variants (`digit_o`), and does a variant-only crossing token switch the span to the sentence CE?
3. PLAN-10: will you fix required literal markers in run reports (a provenance row naming each run id, and fixed caveat phrases), so that PROP-10a–e can be built as tests?

## Re-check (round 1 of the fix): `evaluation-analyst/fleurs-run` @ 833d3a5

- Commit under review: 833d3a5, parent 3919e4f. The report is now Draft v2.
- Lead decisions for B1, from the brief:
  - name the measures and show where they disagree;
  - say that only listening can tell;
  - keep the 2 `latin_adjacent` spans out of the main claim.
- **Verdict: pass with notes.** B1 is fixed, and so are N1, N2, N3 and N4. N5 is still open; it is information only and was not in the fix brief.

### Scope, tests, attribution
- `git diff 3919e4f..833d3a5 --stat`: only `docs/reports/2026-11-26-fleurs-run.md` changed (+54 / −18). Nothing under `tests/` or `src/` changed.
- The commit message has no attribution lines.
- The builder's worktree at 833d3a5 passes the suite: 684 passed, 19 skipped.

### Correction to my own B1 table
The builder's difference from the brief is correct, and I confirmed it against the records. My B1 table above was wrong for test/12537282641170654080 s0 (`cardinal_jud`, 06.30):
- I wrote that only the summed span CE favours the variant. The decoder mean per token favours it too (0.042 vs 0.676; digit 0.503).
- I said CTC favours the main cardinal, but I had looked only at the CTC span score (−0.834 vs −0.652). The CTC sentence loss, which I did not check for variants, favours the variant (289.38 vs 346.18; digit 353.81).
- So 3 measures favour the variant (span CE, mean per token, CTC sentence loss) and 2 favour the main cardinal (decoder sentence CE 37.74 vs 36.77, CTC span score). v2 says exactly this.

B1 itself stands as raised: the v1 text claimed the spoken reading.

### B1: fixed
The new measure table is at `docs/reports/2026-11-26-fleurs-run.md:385–396`. I printed every value from `scores.jsonl` for the 3 spans and their main and variant records (`qa_recheck_variants.py`, session scratchpad), and every cell matches:
- test/14078229348975221602 s0, `cardinal_jud`, variant / cardinal (digit):
  - span CE 2.00 / 10.98 (10.22);
  - mean per token 0.074 / 0.915 (0.365);
  - sentence CE 14.82 / 22.85 (23.55);
  - CTC span score −0.361 / −0.244 (−0.630);
  - CTC sentence loss 73.47 / 57.10 (115.57).
- The same span, `cardinal_mong`: 11.01 / 10.98, a tie (|0.03| < ε_dec), then 1.376 / 0.915, 27.90 / 22.85, −0.764 / −0.244 and 137.64 / 57.10.
- test/12537282641170654080 s0, `cardinal_jud`: 0.55 / 12.16 (9.57), 0.042 / 0.676 (0.503), 37.74 / 36.77 (44.32), −0.834 / −0.652 (−1.142), 289.38 / 346.18 (353.81).
- test/2139244420629869820 s0, `cardinal_mong`: 1.09 / 6.64 (26.73), 0.078 / 0.369 (1.407), 55.97 / 61.40 (81.18), −0.182 / −0.416 (−0.855), 250.08 / 282.34 (394.03).
- The "prefers" labels and "none is `bpe_cross`" are correct.

The wording meets all three lead decisions:
- **§7, `:398–408`.** The main claim rests on 1 main span. It names the deciding measure, says that CTC disagrees on both of its measures, and says "Only listening can tell". The 2 `latin_adjacent` spans are reported separately, with the reason (0002 cl. 3, 0001 §3.7) and with where the measures disagree.
- **§8, `:425–429`.** It is restated as a scorer preference, names the measures, and says only listening can tell. The `latin_adjacent` spans are separate.
- **§6.1 A, `:255–260`.** All three decoder measures and both CTC measures are given, and the CTC figures match the records: the span score is 0.117 nats/frame lower, and the sentence loss is 73.47 vs 57.10. "The speaker probably used…" is gone, and the text ends with "Only listening can tell".
- No sentence in v2 calls a FLEURS winner or variant "the spoken reading".

Note, not a finding: two of the three measures that favour the 06.30 `cardinal_jud` variant are sums over different lengths (the summed span CE and the CTC all-paths sentence loss). The variant is shorter, at 13 decoder tokens against 18. The mean per token is length-normalized and favours it too, and v2 draws no conclusion from the count, so nothing needs to change.

### N1: fixed
- The table at `:145–151` matches my width ratios to the rounding shown:
  - win rate: overall +18.7 %, plain +45.3 %, date +12.8 %;
  - mean Δ: +46.7 %, +57.8 %, +36.4 %;
  - mean ΔDEC: +43.9 %, +56.7 %, −6.5 %.
- The "36–58 %" range for the means is correct, with date ΔDEC as the stated exception.
- The reasoning at `:155` is corrected: within-sentence agreement is what makes the clip CI overstate precision. The win-rate CIs widen less because the rates are near 1.

### N2: fixed
- `:422`: 1811 and 1850 "may come from the same article `[ASSUMPTION]`; this was not checked (0004 §3(c))".
- `:193`: "the audio-conditioned score overrode the silent-input prior", plus "10 of the 11 are under 3.5 nats". The margins are 0.77, 2.87, 2.75, 3.44, 9.21, 0.76, 1.42, 1.17, 1.49, 1.39 and 3.38, so 10 are under 3.5.

### N3: fixed in the report text
- `:369`: `digit_o` is compared with the main digit reading `[ASSUMPTION]`.
- `:373`: a crossing token in either the variant or the main reading sends that comparison to the sentence CE `[ASSUMPTION]`. "No case in all 38 variant records" is correct; I checked this in round 1.
- `:377`: the decoder column header now says "sentence CE on `bpe_cross` spans: 9 of the 12 FLEURS main time spans", which is correct.
- The rule is still the analyst's own and is left open for Gate 4, so open question 2 above still stands.

### N4: fixed. Every printed sha256 matches
I re-hashed every file the report names, after the fix. All prefixes and suffixes match:
- FLEURS run, 4 files: `6527f21b…f989`, `d8fd5155…bce3`, `a75c4b9d…6e5a`, `30a5637e…3103`.
- TVSpeech gate run, 4 files: `28412ff1…175b`, `9376c610…bce6`, `6197ad70…6116`, `724c5e56…ec82`.
- Recorded b69f3be run, the 4 files now printed at `:22`: `28412ff1…175b`, `c3e3f986…61be`, `d05d0a2a…8bcd`, `724c5e56…ec82`.
- The 7 derived files and scripts.
- Both manifests, by full hash.

### No number changed from 3919e4f
- I compared the numeric tokens of v1 and v2 (`qa_recheck_numbers.py`, session scratchpad). Every number in v1 appears in v2 at least as often, with one exception: an "18" drops from 2 occurrences to 1. That is the v1 sentence "In 3 of the 18 time spans that have variants…", which was removed as part of B1.
- Every number new in v2 is one of the following, and each reproduces:
  - the B1 measure values and the §6.1 A figures;
  - the N1 width percentages;
  - the N2 "10 of the 11 under 3.5";
  - "38 variant records" and "9 of the 12";
  - the N4 hashes;
  - spec and section references.

### Remaining
- **B#:** none.
- **N5** (key order in `analysis.json`): still open, information only. No number depends on it.
- Open questions 2 and 3 above still stand. Question 1 is answered by the lead's decision.
