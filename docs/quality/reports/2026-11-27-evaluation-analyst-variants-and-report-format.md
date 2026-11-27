# qa Phase B: `evaluation-analyst/variants-and-report-format` (0005 §3, §4, §6)

- Date: 2026-11-27
- Reviewer: qa-reviewer (branch `qa-reviewer/phase-b-0005-build`)
- Delivery: `evaluation-analyst/variants-and-report-format` @ 3820799 (commits 51a13ca, e649c65, 3820799), base 292a002
- Builder worktree: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-a6f3552507ad561d5`
- Spec: `docs/decisions/0005-gate-4-results-review.md` §3, §4, §6 (Accepted, committed in 292a002); catalog interfaces "0005 §3" and "0005 §4"
- Definition of done: `tests/test_eval_variants.py`, `tests/test_eval_run_variants.py`, `tests/test_report_format.py`

## Verdict: pass

There are no blocking findings. Every claim the builder made reproduces. I have three non-blocking notes (N1–N3). One of them (N1) is a finding against qa's own earlier reports.

## 1. Scope and process checks

| Check | Result |
|---|---|
| `git diff 292a002..3820799 --stat` | 5 files: `src/masked_asr_alignment/eval/{__init__,run,variants}.py` and `docs/reports/{2026-11-25-tvspeech-run,2026-11-26-fleurs-run}.md`. Nothing else changed. |
| `git diff 292a002..3820799 -- tests/` | empty. **No test changed.** |
| `git diff ... -- data/` | empty. |
| `data/runs/` untouched | Confirmed. No file under `data/runs/` is newer than 2026-11-26 21:00. The three run folders still have their write times from the runs (b69f3be 2026-11-25 23:16:36; the gate run 2026-11-26 18:14:37; FLEURS 2026-11-26 19:53:21). Every run file has the sha256 the reports print (§4). None of the recorded `summary.json` files has a `variant_best` key, so no run was re-made. |
| Attribution lines | none in the three commit messages, in `src/` or in the reports |
| `trust_remote_code`, network | none added. LIM-* pass. |
| `summary` and `group_ci` unchanged | Confirmed. `run.py` only adds `variant_best` (`run.py:617`, computed from `scores.jsonl` as written) and a trailing `RunOutcome.variant_best` field with default `None`. The code paths for `summary`, `reported` and `group_ci` are unchanged in the diff. RVAR-03 and VAR-14 pass. |

## 2. Test runs

All runs used `MASKED_ASR_DATA_DIR` and `MASKED_ASR_MODELS_DIR` pointed at the main checkout.

| Where | Model off | Model on (`MASKED_ASR_RUN_MODEL=1`) |
|---|---|---|
| Builder worktree @ 3820799, its own tests (820 items) | **801 passed, 19 skipped** | **820 passed** |
| Merged extract (3820799 + this branch's tests, 828 items) | 808 passed, 20 skipped | 827 passed, 1 skipped |

The builder's claim (801 / 19 and 820) reproduces exactly.

The extra skip in the merged extract is RUND-09 ("the package is not in a git checkout"): a `git archive` extract has no `.git`. RUND-09 passes in the builder's worktree, so a real merge gives **809 passed, 19 skipped** (model off) and **828 passed** (model on).

Per file, on the merged extract:

| File | Items | Result |
|---|---|---|
| `test_eval_variants.py` (VAR-01 … 26) | 75 (2 `data`) | all pass |
| `test_eval_run_variants.py` (RVAR-00 … 05) | 10 | all pass |
| `test_report_format.py` (RPT-00 … 16) | 40 (15 `data`) | all pass |
| every other file | 703 | pass or skip as before (model gate, RUND-09 in the extract only) |

## 3. Review against the spec

**`eval.variants` (0005 §3.1, §3.2, §6.1–6.3)** follows the catalog interface.
- `paired_main` pairs `cardinal_*` with the cardinal and `digit_o` with the digit.
- On a decoder span, the measure is the sentence CE whenever any of the three readings crosses (`variants.py:191`).
- A variant without a decoder score on a decoder span is skipped and counted (`:195`). On a CTC span it is compared by CTC.
- The flag needs more than the threshold over the better main reading (`:189`, `:199`).
- The tie test is `|margin| <= threshold` (`:200`).
- Shares are over `n_main` and over `n_latin_adjacent`, and no row has a CI key.
- `single_digit` spans are left out, as in `summarize`. The driver never writes them to `scores.jsonl`.

**Accepted deviation 3 (−ε is a tie).** It is implemented by `abs(margin) <= threshold`. No Phase A test pinned it. I added **VAR-26 (×6)**: exactly −ε (−0.25, and the real EPS via −0.02 − 0.0) and exactly −ε_dec (9.5 − 10.0) are `"tie"`, beyond them is `"main"`, and none is flagged. A scratch mutant with a band closed at +ε only (`-thr < margin <= thr`) fails VAR-26 ×3 and no other item. VAR-26 passes on 3820799.

**Recorded runs.** I recomputed these read-only with the builder's code (script in the session scratchpad):
- **FLEURS** `20261126-fleurs-full-10b351a`:
  - main 6 / 15 / 104 / 227 (352), flagged 0 / 1 / 0 / 0 (1, share 0.0028);
  - latin 0 / 6 / 5 / 12 (23), flagged 0 / 2 / 0 / 0 (2, 0.087);
  - 0 skipped and 36 comparisons;
  - flagged spans: test/14078229348975221602.wav s0 (`cardinal_jud` 2.00 against the digit 10.22, margin 8.22; rule-1 margin against the cardinal 8.98), and the two `latin_adjacent` spans test/12537282641170654080.wav s0 (`cardinal_jud`, 9.57 − 0.55) and test/2139244420629869820.wav s0 (`cardinal_mong`, 6.64 − 1.09);
  - none of the three is `bpe_cross`. **The builder's claim reproduces.**
- **TVSpeech** (both runs): main 12 / 5 / 69 / 377 (463), latin 7, 0 flagged, 0 skipped. Both `cardinal_nalika` comparisons go to the main reading, one decoder (−9.11) and one CTC (−1.28).
- **New text claims in FLEURS §7, all confirmed:**
  - 18 variant records sit on spans where the main cardinal crosses, and 12 of them cross themselves;
  - no main digit crosses on a span with a variant;
  - the flagged main span still counts as a digit win (10.98 − 10.22 = 0.76 > ε_dec).

**Report markers (0005 §4, §6.5).**
- RPT-00 … 15 pass on both reports.
- The caveat sentences are character for character those of 0005 §4: 3 in the TVSpeech report and 6 in the FLEURS report, as §6.4 asks.
- `Prior check:` lines: TVSpeech `:200` and FLEURS `:271`, both "gap 0.00 points … passed". All three runs record gap 0.0 and flag false.
- Dropped clips: TVSpeech says none (`dropped_clip_ids` is empty in both runs); FLEURS lists the 13, equal to the run manifest.
- Settings lines: all three runs have eps 0.02, eps_dec 0.5, leak 0.5, 1000 resamples, seed 20261121 in `summary.json`.

**Accepted deviation 4.** The FLEURS report names three runs (FLEURS, the gate run, and b69f3be for the §5 comparison). RPT-02 passes, and no run is named twice.

## 4. Hashes and figures

**Every sha256 in both reports matches its file.** I re-hashed every file under `data/runs/`, `data/results/` and `data/interim/manifests/`, and matched every 64-hex value printed in either report to the file named next to it:
- FLEURS report: 21 full hashes;
- TVSpeech report: 13 full hashes;
- the run blocks, derived results, scripts and manifests all match.

The elided hashes left outside Provenance also match:
- the model weights (`8c67f6fa…d95c`, `54abecd9…7c12`), against the `sha256` in both run manifests;
- `28412ff1…175b` in FLEURS §5.

**Accepted deviation 1 (wrong printed hash).** Confirmed. `data/results/20261126-tvspeech-full-10b351a/compare_vs_b69f3be.json` has sha256 `a0b60d9a61d10698e8e23bb8827946b5b9d415b2d9c40fd98218da05be871715`. FLEURS v1 (3919e4f) and v2 (833d3a5) printed `a0b60d9a…5715`. The file was last written at 2026-11-26 18:14:50, before v1 (20:32), so the value was a copying error from the start. v3 `:60` prints the full, correct value and says so. See N1 for a second wrong hash that v3 fixes without saying so.

**Accepted deviation 2 (no figure changed).** Confirmed against the reports at 292a002. I compared the multiset of number tokens in v2 and v3 of each report, with hashes, paths and clip ids masked:
- **TVSpeech:** the only tokens lost are fragments of three elided hashes (`49fedfd8…28cd`, `6762da06…394c`, `bdaa31fc…29ea`), now printed in full.
- **FLEURS:** the lost tokens are fragments of the elided Provenance hashes, now printed in full. The one other loss is a "38": the v2 sentence "in all 38 variant records", which was removed together with its `[ASSUMPTION]` label. 38 = 36 FLEURS + 2 TVSpeech is still true.
- **Every new token** comes from one of these:
  - the version and status lines;
  - the `Settings:` lines;
  - the `Prior check:` lines (0.00, already the reported gap);
  - section numbers of 0005;
  - the `variant_best` tables and the flagged-span table (all recomputed above);
  - the 18 / 12 crossing counts (confirmed);
  - the 18:14 file time.

No reported win rate, mean, CI, count or gate value changed.

## 5. Findings

### Blocking
None.

### Non-blocking
- **N1: a second wrong printed hash in FLEURS v1/v2, fixed in v3 but not declared. It also slipped past qa's earlier reports.**
  - FLEURS v1 and v2 printed the gate run's `run_manifest.json` as `6197ad70…6116` (v2 `:21`). The file's hash is `6197ad7056c0843a2b1a20a0495bdde43e1b44d7d224109c297473b715dd9116`, which ends in **9116**. The file has not changed since 2026-11-26 18:14:37.
  - v3 prints the full, correct value (`docs/reports/2026-11-26-fleurs-run.md:41`), but its note at `:60` names only the `…5715` error.
  - **Against qa:** `docs/quality/reports/2026-11-26-evaluation-analyst-fleurs-run.md` checked these hashes twice and was wrong both times. Its line 25 (round 1) says every printed prefix and suffix was confirmed, including `compare_vs_b69f3be.json`. Its line 250 (the N4 re-check) lists `6197ad70…6116` as matching. So qa missed both wrong hashes in two rounds. The record does not show how they were compared.
  - **Same failure in an earlier round: yes.** It was in v1 and v2, unreported.
  - Fixed in v3. **RPT-16** (new, §6) now catches it: on the base 292a002, RPT-16 fails the FLEURS report on exactly these two values, `(21, '6197ad70…6116')` and `(23, 'a0b60d9a…5715')`.
  - Suggested fix (wording only): extend the `:60` note to name both values.
- **N2: wording in the TVSpeech report, `docs/reports/2026-11-25-tvspeech-run.md:38`.** It says `summary.json` "differs only in provenance (`git_commit`, `git_dirty`, `timing`)". `git_dirty` is `false` in both runs, so it does not differ. FLEURS §5 (`:258`) has the correct form, "`git_dirty` (false in both)". No figure is affected.
- **N3 (for the record): `paired_main` accepts any `cardinal_<x>` name** (`variants.py`, `paired_main`). This matches the catalog ("a name starting `cardinal_`"), and VAR-02 refuses other names. A future variant family named `cardinal_*` that should pair with the digit would be paired with the cardinal without an error. No such name exists in `numbers.candidates` today. No change is asked for.

## 6. Tests added on `qa-reviewer/phase-b-0005-build`

These touch only `tests/` and `docs/quality/`. No existing assertion changed; both new items are stricter checks.
- **VAR-26 (×6)**, in `tests/test_eval_variants.py`: the symmetric tie band of accepted deviation 3. The module docstring no longer says −ε is untested.
- **RPT-16 (×2, `data`)**, in `tests/test_report_format.py`: every sha256 printed anywhere in a run report, full or elided, must be the sha256 of a file under the data root's `runs/`, `results/` or `interim/manifests/`, or a 64-hex value in a `run_manifest.json`.
  - It does not tie a hash to the file named next to it; RPT-15 does that inside the run blocks.
  - Mutants: FLEURS v3 with `…5715` put back fails RPT-16 (and RPT-14). A one-character typo in the TVSpeech §1 manifest hash, outside Provenance, fails RPT-16 only.
- Catalog: 828 items. The file table, the interface note on −ε and the hash-scope note are updated.

## 7. Open questions for research-lead
1. N1: should evaluation-analyst extend the v3 note at `docs/reports/2026-11-26-fleurs-run.md:60` to name the second corrected hash (`…6116` → `…9116`) before the merge, or in the final (post-listening) version?
2. RPT-16 relies on the derived files under `data/results/` staying in place, so deleting them would fail it. Is that acceptable for a `data` test, or should RPT-16 cover only `data/runs/` and the manifests?
