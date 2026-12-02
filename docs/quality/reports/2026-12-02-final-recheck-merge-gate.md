# Final re-check before the merge gate (2026-12-02)

- Reviewer: qa-reviewer, on `qa-reviewer/phase-b-container-font`, the branch that merges last. Base: main at 27b5dfa.
- Stage: QUALITY_CHECK. This is a re-check of the deltas since my last passes, plus a merge rehearsal.
- No builder file was changed. I only read the user's listening list in the main checkout. All merges were rehearsed in a scratch clone, except the catalog reconcile on this branch (C2).

| # | Item | Verdict |
|---|---|---|
| A | `evaluation-analyst/listening-check` 0bfd270..59a0ea1 (2533930, 59a0ea1) | **pass** |
| B | `devops-builder/verification-build` 65a9e0d..64ee01c (a167382, 9b8d96d, 64ee01c), and the ANIM recipe in the image | **pass**: the recipe works as written |
| C | Merge rehearsal: list commit + branches 1–6 with `--no-ff`; catalog reconcile; merged suite | **pass** after the reconcile at eb3a633 |

No blocking finding. No finding of an earlier round recurs.

## A. Listening check, the commits since 0bfd270

- **Scope.** `git diff 0bfd270 59a0ea1 --stat`: only the two run reports changed (+11 −8). Nothing changed under `tests/`, `src/` or `docs/quality/` (`git diff 27b5dfa 59a0ea1 -- tests src docs/quality` is empty). The builder worktree's files hash to the 59a0ea1 blobs (`5237e0eb…` TVSpeech, `646b0cc9…` FLEURS). There are no attribution lines.
- **N1 resolved.** TVSpeech §10, line 399: on items 15–19, Heard "rests on the transcript's written reading, which is the silver label itself", and "the same on 6 of 6" is "not independent evidence for those five items. Only item 14 is outside the clarification."
- **N2 resolved.** FLEURS §9, line 541 now says that item 6's span is also "the one span of §6.1 A and one of the 39 rows of §6.1 C", and that "the other 38 rows of C, and D, E and F, have no listening notes".
  - §6.1 C has 39 table rows (lines 333–371), and item 6's clip is at line 348.
  - None of the other 12 listened clips is in C, D, E or F.
- **N4 resolved.** FLEURS "Not blind" (line 588) names the transcript and says that FLEURS writes these numbers in digits.
- **Stale "FLEURS not run" text fixed.** TVSpeech Scope (line 8) and §9 (line 364) now say FLEURS was not run in this step and point to the FLEURS report.
- **No figure changed.** The only numbers on changed lines are provenance and counts:
  - blob ids, 52,198 / 52,188 bytes and 26 lines;
  - 39 and 38 rows, both checked above;
  - the text "6 of 6" and "items 15–19", already in §10.
- **N3, the re-anchor (59a0ea1).** Each fact was checked as follows:
  - `git hash-object` on the main-checkout `docs/reports/2026-11-26-listening-list.md` gives `e47799105ec1b6234fa612821cd5139a12280402`, 52,198 bytes, as both reports say (FLEURS line 70, TVSpeech line 58).
  - Restoring line 3 of the 27b5dfa version ("- Status: **for the user to fill in** (0005 §1)") in that content gives blob `8bbfb45abe6c3e5158d3566d2e9a94c130a28465`, 52,188 bytes, exactly. 8bbfb45 is not in the object store, so it was recomputed, not looked up. The only difference is line 3, now "- Status: **filled in by the user, 2026-12-02** (0005 §1)".
  - Against 27b5dfa there are 26 differing lines: line 3, the 19 `**Heard:**` lines and the 6 `**Notes:**` lines, as both reports say (line count unchanged at 509).
  - In the rehearsal (C), committing the copy gave `HEAD:docs/reports/2026-11-26-listening-list.md` = `e4779910…`, and the merged tree keeps that blob.
- **Heard and Notes values, character for character.** I parsed all 19 `### n.` items of the list and the two §10 tables at 59a0ea1 and compared them as raw strings, with no normalisation. All 19 Heard and 19 Notes cells match, with `______` shown as *no note*. 0 mismatches.
- **RPT-00..16.** `uv --directory <builder worktree> run --frozen pytest tests/test_report_format.py`: **40 passed, 0 skipped**, so the `data` items ran on both reports.

## B. docker.md, a167382..64ee01c, and the ANIM recipe

Only `docs/build/docker.md` changed. No attribution lines.

**Counts and statements against my reports:**

| docker.md statement | My record | Match |
|---|---|---|
| runs 1–3 with the tests of 9ff642c: 871 items 747/124/0; 893 items 872/21 (19 `model`, CTC-11, RUND-09)/0; 893 items 891/2/0; about 125 s | verification-build report §7 | yes |
| history at 27b5dfa: 747/122/2, 872/20/1, 891/1/1 | §2 | yes |
| 40 report items become 18 in run 1 | §2 | yes |
| RPT-00 skips only without `docs/`; RUND-09 asserts `"unknown"`, then skips; still fails in a git checkout without `git` | §7 | yes |
| 913 items in 35 files after the qa merges; 884 / 29 / 0 on the host; the 29 skips are 19 `model` + 10 ANIM-02 font cases | container-font report §2; catalog | yes, and re-measured in C3 |
| in the image Verdana's 5 cases skip | container-font report §5 | yes, and re-measured below |
| qa measured about 45 s for three font configurations in the image | §5 | yes (45.08 s below) |
| Waree in the image; 280 strings unchanged; font chain Sukhumvit Set … Waree, Loma, DejaVu Sans | §3.1, §3.3 | yes |
| N13 clipping kept as history for scenes before ded0d28 | verification-build report N13 | yes |
| user decisions quoted: "P1: RUND-09 git check, P2: RPT-00 reports check, P3: DOCK skip wording"; "Font fallback in style.py (Recommended)" | §7; container-font report header | verbatim |

**The ANIM recipe, run exactly as written** (docker.md:194–201). The run used:
- the local image `masked-asr-alignment:dev`, ID `sha256:e9b2268ad4a04d048350d783a10822f02ec7edd2fa627bec91faa2b89873c02d`, created 2026-12-02T07:39:02Z, not rebuilt and not pulled;
- `<main>` = the main checkout;
- `<repo>` = a scratch folder holding `git archive 9d71c1b tests` and `git archive ded0d28 animations`.

Every mount was `:ro`, as in the recipe, with `--network none`.

```
docker run --rm --network none \
  -v <main>/data:/data:ro \
  -v <main>/media/animation_data:/media/animation_data:ro \
  -v <repo>/animations:/app/animations:ro \
  -v <repo>/tests:/app/tests:ro \
  masked-asr-alignment:dev uv run --frozen pytest -q tests/test_animation_frame.py
```

Result: **15 passed, 5 skipped in 45.08 s.** The skips fall on every third ANIM-02 item, i.e. one font across all five scenes: Verdana, which the image lacks. **It works as written; no correction is needed.**

## C. Merge rehearsal (scratch clone, `git clone --shared` of the repo)

### C1. Order and conflicts
Starting at 27b5dfa:
1. I committed a copy of the user's list, so the committed blob is `e4779910…`.
2. I merged each branch with `--no-ff`:

| Step | Branch @ head | Result |
|---|---|---|
| 0 | the user's list (blob e4779910…) | committed |
| 1 | `evaluation-analyst/listening-check` @ 59a0ea1 | clean |
| 2 | `qa-reviewer/phase-b-listening-check` @ e8af7f0 | clean |
| 3 | `devops-builder/verification-build` @ 64ee01c | clean |
| 4 | `qa-reviewer/phase-b-verification-build` @ 9ff642c | clean |
| 5 | `manim-animator/container-font` @ ded0d28 | clean |
| 6 | `qa-reviewer/phase-b-container-font` @ 9d71c1b | **conflict in `docs/quality/catalog.md`** (aborted) |
| 6' | same branch @ eb3a633 (after C2) | clean |

The two conflicting hunks:
- the catalog's "Branch:" line, where both qa branches append their own entry;
- the count history, where 9ff642c adds "893, unchanged …" and 9d71c1b rewords "893 now" and adds "913 now".

### C2. Reconcile (on this branch)
I merged `qa-reviewer/phase-b-verification-build` @ 9ff642c into this branch, as was done before with 0c05269. The merge commit is **eb3a633**.
- Both sides are kept: one "Branch:" line with both entries, and the history lines "893 on main at 27b5dfa", then "893, unchanged" (P1–P3), then "913 now" (ANIM).
- The stale "The 34 file rows below sum to 893" is dropped.
- The table has 35 file rows summing to **913**.
- The non-conflicting parts of 9ff642c came in unchanged: the RUND-09 and RPT-00 rows, the DOCK intro, and the three test files.

### C3. The fully merged tree
- **Tree checks.**
  - The reports equal 59a0ea1, except for the user's list.
  - `Dockerfile` and `docs/build/docker.md` equal 64ee01c.
  - `animations/` and `src/` equal ded0d28.
  - `tests/` and `docs/quality/catalog.md` equal eb3a633.
  - The whole gate touches 19 files, none under `docs/decisions/` or `docs/team/`.
- **Host suite, model off.** I ran `uv --directory <clone> run --frozen pytest -q -rs -p no:cacheprovider`, with `MASKED_ASR_DATA_DIR`, `MASKED_ASR_MODELS_DIR` and `MASKED_ASR_ANIM_DATA` pointing at the main checkout's git-ignored folders. The clone sits outside the main checkout, so upward discovery cannot find them.
  - Result: **913 items, 884 passed, 0 failed, 29 skipped** in 73 s.
  - The skips are the 19 `model` items and 10 ANIM-02 items (Waree and DejaVu Serif are not installed on the Mac).
  - The clone is a git checkout, so RUND-09 ran and passed.

## Findings

### Blocking
None.

### Non-blocking (numbering continues from N18)
- **N19 (merge procedure).** Merge `qa-reviewer/phase-b-container-font` at its **new head** (this report's commit, which contains eb3a633), not at 9d71c1b. At 9d71c1b, step 6 conflicts in the catalog.
- **N20 (merge procedure).** The main checkout also has uncommitted edits to `docs/decisions/0005-gate-4-results-review.md` and `docs/team/pipeline-state.md`. The list commit must stage only `docs/reports/2026-11-26-listening-list.md`. Before merging branch 1, check that `git rev-parse HEAD:docs/reports/2026-11-26-listening-list.md` prints `e47799105ec1b6234fa612821cd5139a12280402`. None of the six branches touches those two files, so they do not block the merges.
- **N21 (docker.md:210, information).** "devops-builder has not run it" remains true, but qa has now run the recipe as written: 15 passed, 5 skipped, 45 s. This can be recorded in a later docs round. docker.md:189 cites the tests at 9d71c1b, and the test files are unchanged at eb3a633, so the citation stays accurate.
- **N22 (both run reports, information).** The version bullets (lines 3–5) do not mention the second text round (2533930) or the re-anchor (59a0ea1). Both are text-only, and the existing "v4 changes text only" note covers them.

## Open questions for research-lead
1. N22: should the v4 version bullets name the text round and the re-anchor, or is the commit history enough?
