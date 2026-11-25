# Phase B report: `evaluation-analyst/eval-build` and `data-curator/constants-and-fixtures`

- Reviewer: qa-reviewer
- Date: 2026-11-25
- Branches under review (build step 4), both based on main 12cd77a:
  - `evaluation-analyst/eval-build` at 68baf0a, 2 commits. It adds `src/masked_asr_alignment/eval/` (`metrics.py`, `bootstrap.py`, `run_io.py`, `run.py`).
  - `data-curator/constants-and-fixtures` at 74e07da, 2 commits:
    - `data/clips.py` imports `MAX_CLIP_SECONDS` from `constants` (qa N1 of the data build);
    - new `data/fixtures.py`;
    - `manifest.write_manifest_records`.
- Review method:
  - A temporary detached checkout in the qa scratchpad: 68baf0a, with 74e07da merged in using `--no-commit`. The merge was clean, nothing was committed there, and the checkout was removed afterwards.
  - The qa tests from `qa-reviewer/phase-b-eval-build` were copied in and run there. `MASKED_ASR_DATA_DIR` and `MASKED_ASR_MODELS_DIR` pointed at the main checkout's `data/` and `models/`.
  - The model tests ran serially.
  - The builders' worktrees were not touched.
- Specs:
  - 0001 §6, §8, §9;
  - 0002 changes 1–6 and clarifications 2 and 7–17;
  - 0003;
  - catalog PLAN-16;
  - the lead decisions in the review brief (2026-11-25, numbered 1–4 below), and the earlier lead decisions on qa N3 and N4 (weights sha256 from the download records; `decoder_too_long`).
- Round: 1 for both branches. No failure repeats an earlier round. The EVM-44 failure the eval builder reported was a test-data conflict with 0002 cl. 14. It is fixed on the qa branch (lead decision 1), so it is not counted against the builder.

## Verdicts

| Branch | Verdict | Blocking |
|---|---|---|
| `evaluation-analyst/eval-build` @ 68baf0a | **blocking failures** (1) | B1: `summary.json` reports `n_single_digit = 0` in every group, while the true count is in the exclusions table |
| `data-curator/constants-and-fixtures` @ 74e07da | **pass with notes** | none |

B1 is a one-place fix in `run.py`. Everything else in the eval build matches the spec and the lead decisions, and every hard safety check passes for both branches. The brief asked to "report it if it does" for B1. I classed it as blocking because lead decision 2 says the reported count must be the true count. The lead may downgrade it.

## Scope of the diffs

| Branch | `--stat` | `-- tests/` | Paths touched |
|---|---|---|---|
| eval-build | 5 files, +1480 | **empty** | `src/masked_asr_alignment/eval/` only (owned) |
| constants-and-fixtures | 4 files, +266 / −6 | **empty** | `src/masked_asr_alignment/data/` only (owned) |

The two branches merge without conflicts. The eval driver does not import `data.fixtures`, so either branch can land first. The PLAN-03 test (E2E-01) needs both.

## Test results (merged temporary checkout, data and models set)

| Run | Items | Pass | Fail | Skip | Failures |
|---|---|---|---|---|---|
| Phase A suite as merged on main (12cd77a tests), model off | 445 | 428 | 1 | 16 | EVM-44 (test data, lead decision 1) |
| Same, `MASKED_ASR_RUN_MODEL=1` | 445 | 444 | 1 | 0 | EVM-44 |
| **qa branch suite, model off** | **501** | **481** | **1** | **19** | RUND-06 (B1) |
| **qa branch suite, `MASKED_ASR_RUN_MODEL=1`** | **501** | **499** | **2** | **0** | RUND-06 and E2E-03 (both B1) |

- With the corrected EVM-44 table, EVM-44 passes on 68baf0a.
- The full suite with the model took 22.7 s. Each process loads the model once.
- Per-file results: every item in the 23 files passes except RUND-06 and E2E-03.

## Hard safety checks

| Check | Result | Evidence |
|---|---|---|
| No `trust_remote_code` | OK | LIM-01; `git grep` over both commits is empty |
| No pickle, `torch.load` or joblib | OK | LIM-03; grep empty. Only the docstring of `align/model.py` mentions "unpickled". |
| No network | OK | LIM-02 passes. The grep finds no `requests`, `httpx`, `urllib`, `socket` or hub download. The only `subprocess` use is a local `git rev-parse HEAD` / `git status --porcelain` with list arguments and no shell (`run.py:97-111`). The test socket guard was active in every run. |
| `standalone_align.py` never imported or run | OK | LIM-05; grep empty |
| Offline loading | OK | LIM-07; the eval build adds no `from_pretrained` |
| Nothing written to `data/runs/` | OK | `run_dataset` has no default `out_dir`, and `--out` is required (RUND-21). The data root listing is `interim raw synthetic` before and after every run. RUND-01, E2E-02 and E2E-03 check that no file under the data root changes. |
| Data written by builders | OK | `data/synthetic/tts_kanya/manifest.jsonl` and `manifest.meta.json` were written by data-curator on 2026-11-25, as the lead's decision on PLAN-03 asked. `data/` is git-ignored. The wavs and `cases.json` are unchanged (their sha256 values match the meta, and FIX-05 checks it on a copy). |
| Only owned paths | OK | See "Scope of the diffs" |

## Review against the spec and the lead decisions

| Item | Where | Result |
|---|---|---|
| PLAN-16: data manifest sha256 | `run_io.py` `write_run_manifest(data_manifests=)` | OK. `{dataset: {"path", "sha256"}}`, as proposed. RUN-07 recomputes the sha256 independently, and RUND-08 and E2E-02 check it on driver runs. |
| Run manifest: git commit | `run.py:_git_state` | OK. The HEAD of the code checkout (RUND-09) plus `git_dirty`. In the merged scratch checkout it recorded 68baf0a with `git_dirty: true`, which is correct for an uncommitted merge. |
| Run manifest: weights sha256 from the download records (lead decision on qa N3) | `run.py:120-133` | OK. Line 2 of each `.metadata` file for `model.safetensors` and `head.safetensors`, with the revision checked against the pin. It is marked "copied …; not recomputed". E2E-02 compares both entries with the real records (`8c67f6fa…`, `54abecd9…`). |
| Run manifest: constants, dropped ids | `run.py:_constants_snapshot`, `_dropped_ids` | OK. All 8 spec constants plus `MIN_DECODER_SPANS_FOR_CI`. Dropped ids come from `<dataset>.meta.json`; RUND-08 checks this on a fake meta. The real FLEURS meta lists the 13 dropped ids. |
| `decoder_too_long` (lead decision on qa N4) | `run.py:193, 320-341` | OK. The check is prompt (4) plus text tokens against `max_target_positions`. A main candidate over the limit excludes its span under its format, and the run continues. A variant over the limit keeps its CTC values with empty decoder fields (lead decision 3), is logged in `exclusions.jsonl` and counted as `n_variant_decoder_too_long` (RUND-10). |
| `clip_error` (lead decision 3) | `run.py:378-385` | OK. Counted per span and format; the 11th error raises (RUND-11, 12). |
| Counted exclusions (lead decision 2) | `run.py:EXCLUSION_REASONS`, `_Counts` | OK except B1. `latin_adjacent`, `bpe_cross` and `tv_arabic_digits` spans are scored, flagged and counted (RUND-05, 07; on the TTS run, `bpe_cross` time 2). Approximations are counted under "n/a" (RUND-07; 4 in the first 12 TVSpeech clips). Single-digit spans are never scored, and `exclusions.counts.single_digit` has the true count per format. **B1:** `summary.json` still shows `n_single_digit = 0` (below). |
| Bootstrap rules (§8–9, cl. 8, 14) | `bootstrap.py`, `metrics.py:408-421, 444-449` | OK. Clips are the resampling unit. The defaults are 1,000 resamples and seed 20261121, and the interval is a percentile CI. Resamples with no value are skipped and counted (`*_ci_skipped`). The mean ΔDEC CI is `None` below 10 kept decoder-decided spans, per format and overall (EVM-45/46, BOOT-09 … 11). The CTC and decoder means each get their own CI and are never added. |
| Exact sentence-loss tie (lead decision 3) | `metrics.py:_lower_wins` | Accepted as built: a tie, left out of agreement |
| How the prior-check flag is surfaced (0002 ch. 6; lead decision 3) | `run.py:391-430, 551, 613-617` | OK. On TVSpeech, `summary.json` `prior_check` holds `metrics.prior_check`, plus `by_format` and `stop`. The manifest has `prior_check_flag`. A STOP banner is logged, and `main` returns 3 (RUND-13, 14). FLEURS gets `fleurs_report_gate` in both files. It is reportable only after a full TVSpeech run whose flag is False (RUND-15 … 18). Non-blocking notes N1, N2 and N4 are below. |
| §8: never pooled; one run is one dataset | `metrics.summarize`, `run_dataset` | OK (EVM-19, RUND-20) |
| §9: JSONL per candidate with all raw values | `run.py:_record`, `run_io.write_score_records` | OK. The report can be rebuilt from `scores.jsonl`: `span_results_from_records` gives the same `SpanResult`s and `summarize` the same summary (RUND-03). |
| §3.6: clip skipped and logged on a vocabulary failure | `run.py:292-307` | OK. Every candidate, variants included, is checked before alignment (RUND-05: ½). |
| data: `clips.MAX_CLIP_SECONDS` | `data/clips.py:9` | OK (DATA-12) |
| data: fixtures (lead decision 4) | `data/fixtures.py` | OK. `CASES` keeps the spaced min20 text, and the two whitespace-only differences from `cases.json` are listed in the meta. `detect_spans` agrees with every fixture format (FIX-02). Loading checks each wav's sha256, rate and length (FIX-09, 11). |

## End-to-end check, rerun (scratchpad only, never evidence)
I reran the driver on the merged checkout. My script read the fixtures with `data.fixtures.load_tts_fixtures`, wrote them as a `Clip` manifest with `as_clip()` and `write_manifest`, and called `eval.run.run_dataset`. Everything was written under the qa scratchpad. No FLEURS clip was run, and no full TVSpeech run was made.

**TTS fixtures through `eval.run`** (the spans now include the unit words, ปี 2567 and 20 นาที, unlike the sanity script):

| Clip | Truth | Scorer | Leak | `bpe_cross` | CTC Δ | ΔDEC | CTC | Decoder | Combined |
|---|---|---|---|---|---|---|---|---|---|
| room20_digit | digit | ctc | no | no | −2.728 | −13.75 | digit | digit | **digit** |
| room20_cardinal | cardinal | ctc | no | no | +3.316 | +15.90 | cardinal | cardinal | **cardinal** |
| year2567_digit | digit | decoder | yes | no | −2.049 | −1.15 | digit | digit | **digit** |
| year2567_cardinal | cardinal | decoder | yes | no | −0.208 | +13.28 | *digit* | cardinal | **cardinal** |
| min20_digit | digit | decoder | yes | yes | −0.440 | −13.63 | digit | digit | **digit** |
| min20_cardinal | cardinal | decoder | yes | yes | +1.045 | +8.91 | cardinal | cardinal | **cardinal** |

- Combined **6/6**, CTC alone **5/6** (the miss is `year2567_cardinal`, which is leak-flagged), decoder alone 6/6. This reproduces the established sanity result.
- "20 นาที" is leak-flagged, consistent with the 0002 evidence. The year2567_digit decoder margin is again small (1.15 nats; 0002: "the audio won by only 1.15 nats").
- 0.57 s per clip on average.

**The first 12 TVSpeech clips (a partial run):**
- 18 spans scored (date 5, plain 13);
- `single_digit` plain 24, approximations "n/a" 4;
- the prior check is undefined (no digit-spoken span among them), so `stop` is true. That is expected for a partial run.

## PLAN-03 pass criterion: proposal **[DECIDE]** (the user decides)
The test E2E-01 encodes this proposal:
1. Every fixture is scored: one span per clip, of the fixture's format, holding the written number, with no counted exclusion other than `bpe_cross`.
2. **The combined scorer picks the known reading on all 6**, with no tie.
3. **CTC alone misses only on `digit_leak` spans**, which the decoder decides, and on at most 1 of the 6. That keeps the established 5/6 as a floor.

The decoder-alone count (6/6 today) is printed but not asserted. On clean spans it does not decide anything, and asserting it would also pin the small 1.15-nat margin.

The fixtures stay sanity checks, never evidence (0001 decision 5). Alternatives for the user:
- (a) combined 6/6 only;
- (b) also require decoder alone 6/6.

## Findings

### Blocking
| # | Branch | Where | Finding |
|---|---|---|---|
| B1 | eval-build | `run.py:512` and `run.py:551`, via `metrics.py:459` | **`summary.json` shows a misleading `n_single_digit = 0`.** The driver never scores single-digit spans (correct, 0002 cl. 4), so `summarize` never sees them, and every group's `n_single_digit` is 0. The true counts are only in `exclusions.counts.single_digit`. Real driver run, first 12 TVSpeech clips: `summary.plain.n_single_digit = 0` and `summary.overall.n_single_digit = 0`, while the exclusions table counts **24**. Lead decision 2 asks for the true count per format. Fix in `run.py`, either way: (a) set each group's `n_single_digit` (and `overall`) from the exclusions table before writing `summary.json`; or (b) drop the key from the driver's summary and point to the exclusions table. With (a), note that a format holding only single-digit spans has no summary group. Tests: RUND-06 (fake model) and E2E-03 (real model). Both accept (a) or (b). |

### Non-blocking
| # | Branch | Where | Finding |
|---|---|---|---|
| N1 | eval-build | `metrics.py:404`, `run.py:401` | When a label group is empty, `prior_check` gives `flag = None`, and the driver treats an undefined check as a STOP (and FLEURS as not reportable). That is conservative and sensible, but 0002 ch. 6 does not say it. The catalog records it as built. No test asserts the undefined case (open question 2). |
| N2 | eval-build | `run.py:413-430` | The FLEURS gate checks the TVSpeech flag and that the run was full. It does not check that the TVSpeech run used the same ε, ε_dec and leak threshold as the FLEURS run, or the same code commit. 0001 §6 fixes ε before FLEURS. `summary.json` already holds `eps` and `eps_dec`, so a mismatch could make the run not reportable cheaply. |
| N3 | eval-build | `bootstrap.py:22` | `__all__` omits `count_skipped` and `percentile_ci`, which `metrics` imports and the brief lists as public. Add them. |
| N4 | eval-build | `run.py:422` | A TVSpeech run with up to 10 `clip_error` clips counts as "full" for the gate, although those clips were not scored. Consider requiring `n_error == 0`, or carrying the count into the gate. |
| N5 | constants-and-fixtures | `fixtures.py:135-166` | The fixture manifest is not a `Clip` manifest: it has `truth` and `span_*`, and no `split` or `source_revision`. So `eval.run` cannot read it directly; the test and my script convert it with `as_clip()` + `write_manifest`. That works as designed. An optional helper that writes the `Clip` manifest would save each caller doing it. |
| N6 | constants-and-fixtures | `fixtures.py` | No `__all__`. The catalog lists `DATASET`, `READINGS`, `CASES`, `TtsFixture`, `build_tts_manifest` and `load_tts_fixtures` as the public names; the path helpers stay private. |

## Lead decision 1 (EVM-44) and the other test changes
- **EVM-44:** the table repeats its 5 (Δ, ΔDEC) pairs over 10 clips, giving 10 decoder-decided spans. The means (0.10, 2.0) and the CI ranges are unchanged, and all assertions are kept, so the test is corrected, not loosened.
- **New cl. 14 tests:**
  - EVM-45 (×3): with 1, 5 or 9 decoder-decided spans, the CI is `None` and `mean_decoder_delta_ci_defined` is False;
  - EVM-45b: exactly 10 is defined;
  - EVM-45c: a latin_adjacent span does not count toward the 10;
  - EVM-46: resamples without a decoder span are skipped and counted.
- **Tests added:** 56 items; the suite is now 501 items in 23 files. See `docs/quality/catalog.md`:
  - EVM-45/46;
  - BOOT-09 … 11;
  - RUN-07 … 12;
  - RUND-01 … 21: the driver with a fake model, no model or data needed, output only to `tmp_path`;
  - E2E-01 … 03: model-gated, with E2E-01 as PLAN-03;
  - FIX-01 … 12, MAN-W1/2 and DATA-12.
- **PLAN-03 and PLAN-16 are retired.**

## Questions (to research-lead)
1. **PLAN-03 [DECIDE]:** accept the criterion above (combined 6/6; CTC misses only on leak-flagged spans, at most 1), or choose (a) or (b)?
2. **N1:** should an undefined prior check (no digit-spoken or no cardinal-spoken span) count as a STOP, as built? If yes, I will add a test for it.
3. **N2:** should the FLEURS gate also require the TVSpeech run's ε, ε_dec and leak threshold (and code commit) to equal the FLEURS run's?
4. **B1:** which fix: (a) the true counts in each summary group, or (b) no `n_single_digit` in the driver's summary?

Lead answers (2026-11-25): B1 fix (a). N1: an undefined check is a STOP; add the test. N2: compare the settings; add a test for the mismatch path. PLAN-03 waits on the user, so E2E-01 stays the qa proposal.

## Re-check, fix round 1 (2026-11-25)
- **Delivered:** `evaluation-analyst/eval-build` at **5800114**, one commit on top of 68baf0a.
  - `git diff 68baf0a..5800114 --stat`: `eval/run.py` (+68 / −13) and `eval/bootstrap.py` (1 line).
  - `git diff 12cd77a..5800114 -- tests/ docs/` is **empty**.
  - The data branch is unchanged at 74e07da.
- **Method:** as before. A temporary detached checkout of 5800114 with 74e07da merged in using `--no-commit`, never committed and removed afterwards. The qa tests were copied in, the data and models folders were set, and the model tests ran serially.
- **Safety:** unchanged. `git grep` over 5800114 `src/` finds only the existing local `git` `subprocess` call. Nothing was written under the data root.

### Each finding

| # | Fix | Result |
|---|---|---|
| B1 | `_reported_summary` (`run.py`) sets each group's `n_single_digit`, `overall` included, from `exclusions.counts.single_digit`, and adds `n_single_digit_source`. `metrics.summarize` is unchanged. `RunOutcome.summary` stays the plain output; `RunOutcome.reported_summary` is what `summary.json` holds. | **Fixed.** RUND-06 and E2E-03 pass: the first 12 TVSpeech clips now show plain 24 and overall 24. New RUND-27 checks that only `n_single_digit` and its source differ. |
| N1 | Accepted as built (lead): `flag=None` is a STOP. | New RUND-22: `stop` True, `main` returns 3, and FLEURS after it is not reportable. Passes. |
| N2 | The gate compares `eps`, `eps_dec`, `leak_threshold` and `git_commit` with the TVSpeech `summary.json`, which now records them (plus `git_dirty`, recorded but not compared). It reports `settings_match` and `settings_mismatches`. | **Fixed.** New RUND-23 (the settings are recorded), RUND-24 (they match), RUND-25 ×3 (another ε, ε_dec or leak threshold), and RUND-26 (another commit, by editing a copy of the TVSpeech summary). All pass. |
| N3 | `count_skipped` and `percentile_ci` are in `bootstrap.__all__`. | Fixed |
| N4 | The gate still needs `n_selected == n_manifest`, and now shows `tvspeech_n_selected`, `tvspeech_n_manifest` and `tvspeech_n_error`. | Fixed as decided (RUND-24) |

### Test results (merged temporary checkout, 509 items)

| Run | Pass | Fail | Skip |
|---|---|---|---|
| model off | **490** | 0 | 19 (the `model` items) |
| `MASKED_ASR_RUN_MODEL=1`, serial, 31.7 s | **509** | 0 | 0 |

- The builder's 482 / 19 and 501 counts were for the 501-item suite. 482 + 8 new items = 490, so they agree.
- PLAN-03 (E2E-01) still gives combined 6/6, CTC alone 5/6 (the miss is `year2567_cardinal`, leak-flagged) and decoder alone 6/6.

### Verdicts after the re-check

| Branch | Verdict |
|---|---|
| `evaluation-analyst/eval-build` @ 5800114 | **pass with notes** |
| `data-curator/constants-and-fixtures` @ 74e07da | **pass with notes** (unchanged) |

### Remaining notes (non-blocking)
- R1, `run.py` `_report_gate`: `git_commit` is compared, but `git_dirty` is not, as the lead decided. Two runs from the same HEAD with different uncommitted changes would pass the gate. Both summaries record `git_dirty`, so a reader can see it.
- R2: when git is unavailable, both runs record `"unknown"` as the commit, and the comparison then passes.
- N5 and N6 on the data branch stand as notes. PLAN-03 still waits on the user **[DECIDE]**.
