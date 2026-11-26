# Phase B report: `evaluation-analyst/n1-n3-fix` (hardening N1–N3)

- Reviewer: qa-reviewer
- Date: 2026-11-26
- Branch under review: `evaluation-analyst/n1-n3-fix` at dccb66e, one commit on main be1e70d (also the merge base). Builder worktree: `.claude/worktrees/agent-a7e7458c21cb11142`, clean, identical to dccb66e.
- qa branch: `qa-reviewer/phase-b-n1-n3-fix`. It adds `tests/test_eval_resummarize_paths.py` (RGRP-32 … 34, 13 items) and updates `docs/quality/catalog.md` (678 items; PLAN-19, PLAN-20).
- Definition of done: RGRP-24 … 31 and GRP-12 (`tests/test_eval_resummarize_hardening.py`, `tests/test_eval_groups.py`), and the lead decisions in `docs/team/pipeline-state.md` (N1: `out` equal to or inside run_dir refused, checked first in every case; N2: the five settings recorded non-null and equal in both files, a missing one refused in either file; N3: ASCII digits only). Spec: 0004 consequences, step 4 ("changes nothing in run_dir"), §5.2.
- Round: 1 for this fix. B1 is new. It is a gap in the N1 fix, not a repeat of an earlier failure. On the base the write path is the same code (lines 194-197 are untouched by the diff), and there is no N1 check at all.

## Verdict: **fail** (one blocking finding, B1)

The builder's claims all hold, and every definition-of-done test passes. But the builder's open question about ancestor `out` paths led to a real hole. The containment check looks at `out.resolve()`, while the existence check, the `mkdir`, the tmp file and the rename all use the unresolved `out`. So an `out` written through the run folder (`<run>/..`, `<run>/new/../..`) passes the check and then adds a stray file and/or an empty folder **inside the run folder**. One of these cases needs only `overwrite=False`. Nothing in the run folder is deleted, replaced or moved, but 0004 step 4 and N1 ("nothing is written") are broken. The fix is about four lines. A scratch version passes all 678 items.

## Builder's claims

| Claim | Result |
|---|---|
| Only `eval/groups.py` and `eval/resummarize.py` changed, +74 / −9 | **Confirmed.** `git diff be1e70d..dccb66e --stat`: 2 files, 74 insertions, 9 deletions. Nothing under `tests/`, `docs/` or `data/` changed. |
| 665 pass with `MASKED_ASR_RUN_MODEL=1`; 646 pass / 19 skip without | **Confirmed** in the builder's worktree: 665 passed (27 s); 646 passed, 19 skipped (8 s). |
| RGRP-14 still gives [0.754, 0.960] | **Confirmed.** RGRP-14 passes. A direct re-summary of `data/runs/20261125-tvspeech-full-b69f3be` gives a group CI of [0.754, 0.960] over 16 groups and a clip CI of (0.81669…, 0.90157…). |
| `data/runs/` untouched | **Confirmed.** The sha256 of all four run files and of `data/interim/manifests/tvspeech.jsonl` match the earlier reports. The mtimes are still 2026-11-25 23:16:36, before and after every run in this review. |
| No tests changed | **Confirmed.** `git diff be1e70d..dccb66e -- tests/` is empty, and `diff -rq` of the builder worktree's `tests/` against be1e70d is empty. |
| No attribution lines | **Confirmed.** The commit message has none. |

## Method
1. Ran the suite in the builder's worktree with `uv --directory <builder-worktree> run --frozen pytest`, with and without the model.
2. **Merged temporary checkout.** `git merge-tree --write-tree evaluation-analyst/n1-n3-fix qa-reviewer/phase-b-n1-n3-fix` gave tree 9586dd5 with no conflicts. I extracted it with `git archive` into the session scratchpad and ran the suite there with `MASKED_ASR_DATA_DIR` and `MASKED_ASR_MODELS_DIR` set to the main checkout's folders. No git worktree was created.
3. **Output document.** I ran `resummarize` on the recorded TVSpeech run with the base code (be1e70d, my worktree) and with the branch code (builder worktree), writing both outputs to the scratchpad.
4. **Ancestor question.** I wrote an exploration test (scratch, not committed) with the layout `<tmp>/area/runs/out_tv` (the run), a sibling run `out_tv_other` and a sibling file `note.txt`. It snapshots the whole tree (files by sha256, folders, links) before and after each `out`. The findings became RGRP-32 … 34.
5. **Test checks.** I ran a scratch reference fix and two mutants as pytest plugins (session scratchpad, not on any branch).

## Test results

| Where | Model off | Model on |
|---|---|---|
| Builder worktree, dccb66e, 665 items | 646 passed, 19 skipped | 665 passed |
| Merged extract (dccb66e + qa tests), 678 items | 651 passed, **7 failed**, 20 skipped | 670 passed, **7 failed**, 1 skipped |
| Expected on a real merge (RUND-09 runs in a git checkout) | 652 passed, 7 failed, 19 skipped | 671 passed, 7 failed |
| Merged extract + scratch B1 fix (`refimpl_resolved_write.py`) | 659 passed, 19 skipped | not run |

The extra skip in the extract is RUND-09 ("the package is not in a git checkout"), as in the last report.

Per test group (merged extract):

| Tests | Result |
|---|---|
| GRP-12 (×19, including the 9 non-ASCII digit ids) | pass |
| RGRP-24 (×10), RGRP-25 (×2), RGRP-26, RGRP-30 (×2) | pass |
| RGRP-27 (×10), RGRP-28 (×10), RGRP-31 (×10) | pass |
| RGRP-29 | pass |
| RGRP-14 (real run folder) | pass |
| RGRP-32 (×4) new: ancestor `out`, `overwrite=False` | pass (pins the safe behaviour) |
| RGRP-33 (×2) new: ancestor `out`, `overwrite=True` | pass (pins the safe behaviour for the runs) |
| RGRP-34 (×7) new: `out` written through the run folder | **fail ×7: B1** |
| everything else (599 items) | pass / skip as before |

## Blocking findings

**B1. The N1 check and the write use different paths, so the run folder can still be written to.** `src/masked_asr_alignment/eval/resummarize.py:132-134, 194-197`.

`_refuse_out_in_run_dir` (`:67-79`) compares `out.resolve()`. After it, `out.exists()` (`:133`), `out.parent.mkdir(parents=True, exist_ok=True)` (`:194`), `out.with_name(out.name + ".tmp")` (`:195`) and `tmp.replace(out)` (`:197`) all use `out` as written. The OS walks that path component by component, so a path that goes through run_dir reaches into it:

| `out` (run = `…/runs/out_tv`) | overwrite | Outcome on dccb66e | Added |
|---|---|---|---|
| `<run>/..` | True | `OSError` EINVAL on the rename | `out_tv/...tmp` (the full document) **in the run folder** |
| `..` with the working directory in the run folder | True | `OSError` EINVAL | `out_tv/...tmp` **in the run folder** |
| `<run>/new/../..` | **False** | `OSError` EINVAL (`exists()` is False because `new` is missing, so the existence check is skipped) | `out_tv/new/` and `out_tv/...tmp` **in the run folder** |
| `<run>/new/../..` | True | same | same |
| `<run>/new/../../x.json` | False | succeeds, writes `runs/x.json` | empty `out_tv/new/` **in the run folder** |
| `<run>/new/../../out_tv_other` | False | `IsADirectoryError` | `out_tv/new/` in the run folder, and `runs/out_tv_other.tmp` |
| `<run>/../..` | True | `OSError` EINVAL | `runs/...tmp` beside the run folders |

In every case nothing existing is deleted, replaced or moved. The four run files keep their bytes. But entries are added inside the run folder, which 0004 consequences step 4 ("changes nothing in run_dir") and the N1 decision ("refused … so nothing is written") forbid. One case needs no `overwrite`. RGRP-34 (×7) pins this. The cases are contrived but cheap to hit by mistake (`--out data/runs/<run>/.. --overwrite`), and this guard is the point of N1. That is why I am marking it blocking, not a note.

Suggested fix, at the builder's discretion: after the check, use the resolved path for every filesystem step, for example `out = out.resolve()` right after `_refuse_out_in_run_dir`. With exactly that change made to `:133`, `:194`, `:195` and `:197` (scratch plugin `refimpl_resolved_write.py`), all 678 items pass or skip. RGRP-24 … 31 still pass, and so do RGRP-32 and 33. One side effect: if `out` is itself a symlink to a file outside the run, the target is replaced instead of the link. That is acceptable for `--out`, but the builder should say so.

## The builder's open question: an `out` that is an ancestor of run_dir

I checked a plain ancestor (the run's parent, as `data/runs/` is for a real run, and the folder above it) with both `overwrite` values:

- **`overwrite=False`:** `FileExistsError` before anything is read. The whole test tree is byte-identical, and no `<out>.tmp` exists anywhere. This is safe, and RGRP-32 (×4) pins it, including `<run>/..` and `<run>/../..`, which exist.
- **`overwrite=True`:** the whole document is computed, written to `<ancestor>.tmp` **beside** the ancestor (for example `data/runs.tmp` for `out=data/runs`), and then `tmp.replace(out)` fails with `IsADirectoryError`. A file cannot replace a folder on POSIX, empty or not. In the run folder, the sibling run and the sibling file, nothing is deleted, replaced, moved or added, and the ancestor is still a folder. RGRP-33 (×2) pins this.
- **What is not safe:** the stray `<ancestor>.tmp` is left behind. If a file of that name already existed, it is overwritten. That spot is outside the run folder and its siblings, so no spec rule covers it (N1 below; PLAN-19 in the catalog).
- **The builder's reasoning is right for a plain ancestor path,** but not for an ancestor written through the run folder (`<run>/..`). That case is B1.

Mutation check of the pins: a mutant with no existence check fails RGRP-32 ×4. A mutant that "helpfully" runs `shutil.rmtree` on an existing folder before the rename fails RGRP-33 ×2. That mutant deletes the whole runs tree.

## Other checks

| Check | Result |
|---|---|
| Settings keys | **OK.** `_SETTINGS` (`resummarize.py:83-89`) maps `seed` in summary.json to `bootstrap_seed` in run_manifest.json. The other four keys keep the same name in both files (`eps`, `eps_dec`, `n_resamples`, `leak_threshold`). It compares only the top-level keys of run_manifest.json, not `constants`, as the tests' docstring requires. `None` and an absent key are both refused, in both files, with `ValueError`. It never raises `KeyError` or `TypeError` (RGRP-28, RGRP-31). Every problem is listed in one message. |
| Order of the checks | **OK.** Containment (`:132`) → existence (`:133`) → read both JSON files → settings (`:138`) → dataset of the manifest (`:145`) → recorded sha256 present (`:150`) → sha256 equal (`:152`) → scored clips in the manifest (`:163`). Containment comes first in every case, as the lead decided (RGRP-30). The settings check comes before any manifest check, and nothing is written before any check. No spec fixes the order among the refusals after the existence check. |
| N3 | **OK.** `_TVSPEECH_ID = ^(.+)_([0-9]+)_([0-9]+)$` with `fullmatch` (`groups.py:40`). The 9 non-ASCII cases of GRP-12 raise, and RGRP-29 stops the run before the model loads. |
| Output document | **Unchanged.** The base (be1e70d) and branch (dccb66e) re-summaries of the recorded TVSpeech run differ in one line only, `git_commit`. Key order, values and formatting are identical. |
| `trust_remote_code`, network | none added; LIM tests pass |
| Attribution lines | none |

## Non-blocking notes

- **N1. Stray `<out>.tmp` when `out` is an existing folder and `overwrite=True`.** `resummarize.py:194-197`. The full bootstrap runs, `<out>.tmp` is written beside the folder (replacing any file of that name), and then the rename fails. The stray file sits outside the run folder, so this is not a spec violation. A plain refusal of an `out` that is an existing folder, before any computation, would close it. That is a lead decision (PLAN-19 in the catalog, `planned`).
- **N2. A pre-existing symlink at `<out>.tmp` is followed by the write.** `resummarize.py:196`. `tmp.write_text` opens through a symlink, so a link at `<out>.tmp` pointing to `<run>/summary.json` makes the re-summary overwrite `summary.json`. I checked this on dccb66e: `summary.json` was replaced. The base has the same write code (by inspection; not run there), so this is not new, and it needs a planted symlink, which is why it is not blocking. Exclusive creation (`open(tmp, "x")`, or a `tempfile` name in the target folder) would close it. Lead decision: PLAN-20, `planned`.
- **N3. The module docstring is slightly stale.** `resummarize.py:3-4` says the code reads summary.json for "dataset, eps, eps_dec, n_resamples, seed" and run_manifest.json for "the clip manifest's sha256". It now also reads `leak_threshold` and the five run_manifest.json settings. The hardening paragraph at `:14-19` says this correctly. This is cosmetic.

## Open questions for research-lead
1. B1: do you agree it is blocking? The run folder gains entries, but nothing in it is deleted, replaced or moved. If you accept it as a note instead, RGRP-34 must go back to `planned` before the qa branch is merged, or main will have 7 failing tests.
2. PLAN-19: should an `out` that resolves to an existing folder be refused up front (and with `ValueError` or `IsADirectoryError`), so that nothing is computed or written beside it?
3. PLAN-20: should the tmp write refuse to follow an existing `<out>.tmp` (exclusive create), and should that be part of this fix round or left for later?

## Re-check: fix round 1 (1a7ea14)

- Branch under review: `evaluation-analyst/n1-n3-fix` at 1a7ea14, one commit on dccb66e. Only `src/masked_asr_alignment/eval/resummarize.py` changed (+60 / −16). Nothing changed under `tests/`, `docs/` or `data/` since be1e70d. The commit message has no attribution lines. The builder's worktree `src/` is identical to 1a7ea14.
- Lead answers applied (2026-11-26):
  - B1 is blocking, and every filesystem step uses the resolved `out`.
  - PLAN-19: an existing folder as `out` raises `ValueError` before any computation, whatever `overwrite` says.
  - PLAN-20: an existing `<out>.tmp` (`os.path.lexists`) raises `ValueError` before any computation, and the tmp file is created with mode "x".
- Tests on qa commit 06d5b91: RGRP-32 and RGRP-33 are now stricter, and RGRP-35 ×8, RGRP-36 ×12 and RGRP-37 ×2 are new. That makes 702 items.
- Round: 2 for this branch. B1 from round 1 is fixed, and no earlier failure repeats.

### Verdict: **pass with notes**

There are no blocking findings. B1 is fixed, and PLAN-19 and PLAN-20 are built as the lead decided. Every item passes on the merged code, except the RUND-09 skip, which comes from the extract.

### Test results

| Where | Model off | Model on |
|---|---|---|
| Builder worktree, 1a7ea14, its own 665 items | 646 passed, 19 skipped | not run |
| Merged extract (`git merge-tree` of 1a7ea14 and qa 06d5b91, tree 2139e28, no conflicts), 702 items | 682 passed, 20 skipped | 701 passed, 1 skipped |
| Expected on a real merge (RUND-09 runs in a git checkout) | 683 passed, 19 skipped | 702 passed |

For comparison, here is what the same 702 items give on earlier code, model off:

| Code | Passed | Failed | Skipped | What fails |
|---|---|---|---|---|
| Base be1e70d | 594 | 89 | 19 | the 52 hardening items and all 37 path items |
| dccb66e (merged extract) | 645 | 37 | 20 | all 37 path items |

| Tests | Round 1 (dccb66e) | Round 2 (1a7ea14) |
|---|---|---|
| RGRP-24 … 31, GRP-12, RGRP-14 | pass | pass |
| RGRP-32 (×4), RGRP-33 (×4), stricter | fail (`FileExistsError`, or `IsADirectoryError` after the computation) | pass |
| RGRP-34 (×7), B1 | fail | pass |
| RGRP-35 (×8), PLAN-19 | fail | pass |
| RGRP-36 (×12), RGRP-37 (×2), PLAN-20 | fail | pass |

### Review of the diff
- **Check order** (`resummarize.py:174-181`):
  1. containment (`_resolved_out`, which returns the resolved path);
  2. existing folder → `ValueError`;
  3. `os.path.lexists(<out_r>.tmp)` → `ValueError`;
  4. `out_r.exists() and not overwrite` → `FileExistsError`;
  5. then the settings and manifest checks, as before.

  The containment check still comes first (RGRP-30). Nothing is computed or written before step 4.
- **Writes** (`_write_atomic`, `:103-117`): `mkdir` of `out_r.parent`, `open(tmp, "x")`, then `tmp.replace(out_r)`. All use the resolved path. A failed `open` (an entry appeared after the pre-check) raises without touching anything (RGRP-37).
- **Output document:** unchanged. A re-summary of the recorded TVSpeech run with 1a7ea14 matches the base be1e70d output in every key except the provenance pair `git_commit` and `git_dirty` (the extract is not a git checkout, so `"unknown"` / `null`). Group CI [0.754, 0.960] over 16 groups; clip CI unchanged.
- **Run folder:** the four files of `data/runs/20261125-tvspeech-full-b69f3be/` and the TVSpeech manifest keep the same sha256 and mtime (2026-11-25 23:16:36) after every run in this re-check.
- **N3 (docstring):** fixed. `resummarize.py:3-9` now lists what is read from both run files.

### The two behaviours the builder flagged

**(a) A symlink `out` to a file outside the run replaces the target, not the link.** This does not conflict with the lead decisions or with "nothing is written". It is the direct consequence of the lead's answer on B1 (every step uses the resolved `out`). The containment check runs on that same resolved path, so a link into the run folder is refused (RGRP-24 `out-via-symlink-to-run`). I checked it on 1a7ea14 with a scratch test:
- with `overwrite=False`, an existing target gives `FileExistsError` and nothing changes;
- with `overwrite=True`, the target gets the document and the link stays a link;
- a dangling link makes its target's missing parent folders and the file, all outside the run folder;
- the run folder is byte-identical in each case.

The only thing written is the requested document, at the place `out` names. One limit is not covered by any decision: the containment check protects only the run being re-summarized. An `out` (link or not) naming a file in *another* run folder, with `overwrite=True`, replaces it. This was already true before this round, and nothing in this fix makes it worse. I record it as note N4.

**(b) After a successful exclusive create, a failed write or rename removes the tmp file.** This does not conflict, and it supports "nothing is written". `unlink` runs only after `open(tmp, "x")` succeeded, so the entry is one this call created. A failed `open`, which is the planted-link case, is outside the `try` and removes nothing. `unlink` does not follow symlinks, so even an entry swapped in after creation would be removed as a link, never through it. Checked on 1a7ea14: a folder created at `out` during the computation makes the rename fail with `IsADirectoryError`, no `<out>.tmp` is left, and the folder and its contents are kept. No spec rule needs this, so it is not pinned by a test; see question 1 below.

### Findings
- **Blocking:** none. B1 (round 1) is fixed.
- **N1 (round 1, stray `<ancestor>.tmp`):** closed by PLAN-19 (RGRP-32, RGRP-33, RGRP-35).
- **N2 (round 1, planted `<out>.tmp` symlink):** closed by PLAN-20 (RGRP-36, RGRP-37).
- **N3 (round 1, docstring):** fixed.
- **N4 (new, non-blocking):** `resummarize.py:174`. The containment check covers only `run_dir`. With `overwrite=True`, an `out` that names a file in another run folder (for example `data/runs/<other run>/summary.json`, directly or through a symlink) replaces that file. This is unchanged from the base, and it is the user's explicit request. No decision covers it.
- **N5 (new, cosmetic):** the folder refusal message (`:177`) and the tmp refusal message (`:180`) give the resolved paths but no spec reference, unlike the N1 message. This is cosmetic.

### Open questions for research-lead
1. Should (b), no `<out>.tmp` left after a failed write or rename, be pinned by a test? It holds on 1a7ea14, but no decision requires it.
2. N4: should `resummarize` also refuse an `out` inside any folder under `data/runs/`, not only the run being re-summarized, or does `overwrite=True` stay the user's responsibility?
