# Phase B report: `evaluation-analyst/listening-check` (Listening check, FLEURS report final)

- Reviewer: qa-reviewer
- Date: 2026-12-02
- Branch under review: `evaluation-analyst/listening-check` at 0bfd270 (commits b5dfbe3, f80483e, 0bfd270 on base main 27b5dfa). Builder worktree: `.claude/worktrees/agent-a1a7e68a8f22b7aa6`. Its two report files hash to the same blobs as 0bfd270 (`27c317c0…` FLEURS, `3aa1483e…` TVSpeech), so the suite run and my string checks used exactly the committed text.
- qa branch: `qa-reviewer/phase-b-listening-check`. It changes only this report. No test was added or changed, and the catalog is unchanged (893 items).
- Source of the user's notes: the main checkout's uncommitted `docs/reports/2026-11-26-listening-list.md`. I only read it. `git hash-object` gives `8bbfb45abe6c3e5158d3566d2e9a94c130a28465`, sha256 `7fb69ec0…9da4e`, 52,188 bytes, mtime 2026-12-02 14:26:48. All four values match the brief and the reports' Provenance.
- Spec: 0005 §1 (and §4, §6.5 for RPT); the lead's decisions of 2026-12-02 (blob id as the anchor, sha256 not printed, RPT-16 unchanged); the user's clarifications as given in the brief.
- Round: 1. No earlier qa round reviewed this branch, so no finding repeats an earlier failure. (0bfd270 is a fix round after the lead's review, not after a qa round.)

## Verdict: **pass** (no blocking finding; 6 notes, N1 to N3 recommended before the user merges)

All 19 Heard values and all 19 Notes values match the list character for character. Every `______` is shown as *no note*. Both clarifications are quoted exactly and kept apart from the notes. No figure changed, and the tallies are correct. The FLEURS report is marked Final with no Draft wording left. The suite passes with the model off: 874 passed, 19 skipped, 0 failed, including all 40 items of RPT-00 to RPT-16.

## Builder's claims

| Claim | Result |
|---|---|
| Only the two reports changed | **Confirmed.** `git diff 27b5dfa..evaluation-analyst/listening-check --stat`: 2 files (+128 / −7). Nothing under `tests/`, `src/` or `docs/quality/`. |
| Notes quoted verbatim | **Confirmed** (check 1). |
| No figure changed | **Confirmed** (check 2). |
| Provenance: blob id, 52,188 bytes, mtime, "only the 19 Heard and 6 Notes lines differ" from the copy at 27b5dfa | **Confirmed.** `git diff --no-index` of `git show 27b5dfa:…listening-list.md` against the working copy: 25 lines, exactly 19 `**Heard:**` and 6 `**Notes:**` lines. |
| sha256 not printed; RPT-16 unchanged | **Confirmed.** The 40-hex blob id is not a sha256 pattern, and no test file changed. |

## Check 1: Heard and Notes against the list

Method: a script in the session scratchpad (`check_listening.py`, read-only) parses every `### n.` item of the list (its `**Heard:**` and `**Notes:**` lines) and the list's item table. It then parses the §10 table of each report and compares the cells as Python strings, with no normalisation (the list is NFC-stable).

| Items | Heard | Notes | Other columns (clip, span, span text, time, scorer, pick, silver) |
|---|---|---|---|
| FLEURS 1 to 5, 7 to 13 | `digit` = list | list `______` → *no note* | equal to the list's table |
| FLEURS 6 | `cardinal_jud` = list | `The output text is "สิบสองจุดศูนย์ศูนย์นาฬิกา".` = list | equal; the pick cell adds "(`variant_best`)" (N5) |
| TVSpeech 14 | `cardinal` = list | list `______` → *no note* | equal; pick + silver = the list's "digit (silver: cardinal)" |
| TVSpeech 15 to 19 | `cardinal` = list | `The span in the transcript is already the answer.` = list | equal |

- The Thai text in item 6's note is exactly the list's `cardinal_jud` reading (string comparison), as FLEURS §10 says.
- **Clarifications.** `"What the speaker said"` appears once, in FLEURS §10 (line 577). `"Item was unnecessary"` appears once, in TVSpeech §10 (line 399). Each sits in its own paragraph after the tally and is labelled as the user's answer of 2026-12-02. Neither appears in a Notes cell, and both reports say the notes "are left as written". The "option the user chose read: …" sentences cannot be checked against the brief, which gives only the answers (N6).

## Check 2: changed lines against 27b5dfa

Every removed line is either kept with additions, or it is a version, status or title line. No removed line carries a rate, Δ, CI or count. Line numbers below refer to 0bfd270.

| File | Lines | Category | Allowed? |
|---|---|---|---|
| FLEURS | 1 (title "(Draft)" → "(final)"), 3 to 5 (status, v4 and v3 bullets) | title, status, version | yes |
| FLEURS | 25 ("v4 also reads one file that is not a run …") | Provenance intro, a pointer to the new subsection | yes, as a pointer (listed) |
| FLEURS | 67 to 73 | Provenance listening-list subsection | yes |
| FLEURS | 414 (§6.1 G), 469 (§7), 521 (§8: pointer added to the unchanged sentence) | pointers | yes |
| FLEURS | 539 (§9, "v4 changes text only") | version note | listed; text only, no figure |
| FLEURS | 540 (§9, "No listening." rewritten as "No listening by evaluation-analyst. …") | **caveat rewritten** | listed; no figure, but one claim is inaccurate (N2) |
| FLEURS | 542 to end | §10 | yes |
| TVSpeech | 3 to 5 | status, version | yes |
| TVSpeech | 18 ("v4 also reads one file …") | Provenance intro pointer | yes, as a pointer (listed) |
| TVSpeech | 55 to 61 | Provenance listening-list subsection | yes |
| TVSpeech | 199 (§4), 262 (§6.1 B) | pointers | yes |
| TVSpeech | 366 (§9, "v4 changes text only") | version note | listed; text only, no figure |
| TVSpeech | 368 to end | §10 | yes |

## Check 3: tallies and framing

Each number in the tallies was checked against the list and against the report's own sections.

- **FLEURS.** Digit picked on 13/13 (list table). Heard `digit` on 12, items 1 to 5 and 7 to 13 (list). Item 6 `cardinal_jud`, decoder summed span CE 2.00 against cardinal 10.98 and digit 10.22 (list lines 190 and 193; report §6.1 A, line 316). CTC prefers the main cardinal (§6.1 A, line 320). No `cardinal`, no `unclear`, and `cardinal_mong` is not named. 1 of 13 has a note. "13 digit wins and 3 ties" and "352 main spans" match §3 (lines 177 and 181). 352 − 13 = 339. The same-sentence pairs 2/3, 7/8 and 11/12 match the list's sentence ids (test/1705, test/1749, test/1805).
- **TVSpeech.** Heard `cardinal` 6/6; silver cardinal 6/6; pick digit 6/6, all CTC-decided. Decoder ΔDEC +8.97 to +21.59 matches §6.1 B (lines 255 to 260). 463 main spans matches §3 (line 130). Items 16 to 19 come from `pE1Dza6ezMU`. Item 15 is s3, the second occurrence of 7,224, and s2 is not on the list (list line 369).
- **Framing.** Both §10s say "Listening is evidence on a small set, not a relabelling" (0005 §1). Both state that no figure changed, call the set "not a random sample", and give limitations: small and selected, one listener, not blind, clustered or same sentences, and union-window times. No accuracy is recomputed from the heard values. FLEURS item 6 still counts as a digit win. **Meets check 3**, with N1 on how the TVSpeech 6/6 reads.

## Check 4: FLEURS report final

The title is "(final)" and the status is "**Final** (v4, 2026-12-02), after the user's listening notes (0005 §1)". `grep -i draft` finds no remaining hit in the FLEURS report. The one hit elsewhere is the list's own historical "Based on: … (Draft v2)" line, which is correct as history. **Met.**

## Check 5: test suite (model off)

`uv --directory <builder-worktree> run --frozen pytest -q -rs`: **874 passed, 19 skipped, 0 failed** (18 s). All 19 skips are `model tests are off (set MASKED_ASR_RUN_MODEL=1)`.

`tests/test_report_format.py` on its own: **40 passed, 0 skipped**, so RPT-00 to RPT-16 all ran, including the `data` items (RPT-06, 07, 08, 09, 11, 13, 15, 16) on both reports.

| Test | Result |
|---|---|
| RPT-00, RPT-00b | pass |
| RPT-01 to RPT-04 (×2 each) | pass |
| RPT-05 (×9 caveat sentences) | pass |
| RPT-06 to RPT-08 (×2 each), RPT-09 | pass |
| RPT-10 to RPT-16 (×2 each) | pass |
| all other files (834 items) | pass or model-skip |

## Findings

### Blocking

None.

### Non-blocking

- **N1 (recommended before merge; wording; TVSpeech §10, lines 390 to 399).** Per the user's clarification, listening "wasn't needed, because the transcript already writes the reading out in words" for items 15 to 19. The silver label *is* the transcript's reading. So for 15 to 19, the Heard value `cardinal` may come from the transcript rather than from the audio, and "Against the silver label: the same on 6 of 6" may not be independent of the silver label. The report states the clarification and uses the careful term "Heard field", and "Not blind" (line 408) mentions the transcript. But it does not draw the conclusion, so a reader can take 6/6 as audio confirmation of the silver label. Suggested addition: one sentence saying that, given the clarification, the agreement on items 15 to 19 is not evidence independent of the silver label, and that only item 14 is outside that clarification. No figure is involved. This also raises a spec question for the lead (open question 1).
- **N2 (recommended; factual; FLEURS §9, line 540).** "No other clip in §6.1 was on the listening list (0005 §1), so C, D, E and F have no listening notes." Item 6's span (test/14078229348975221602.wav s0) is listed in §6.1 C (line 347) as well as in A (line 313) and G (line 403). So one row of C does have a listening note. Fix: "… so D, E and F, and C apart from item 6's span, have no listening notes" or similar.
- **N3 (merge procedure; FLEURS Provenance line 70, TVSpeech line 58).** Both reports say that the committed list "then has this blob id" (`8bbfb45a…`). The list's Status line (line 3, still "for the user to fill in") is known to be pending with the user. If the user changes that line in the same commit as the notes, the committed blob will not be `8bbfb45a…`, and the statement becomes false. To keep it true, commit the list exactly as it is now, and make any Status edit in a later, separate commit. Before merging this branch, check that `git rev-parse <that-commit>:docs/reports/2026-11-26-listening-list.md` prints `8bbfb45abe6c3e5158d3566d2e9a94c130a28465`.
- **N4 (wording; FLEURS §10 "Not blind", line 587).** It lists the pick, the scores and the readings, but not the transcript. The list shows a transcript for all 19 items, and the FLEURS transcripts write the numbers in digits (e.g. "12.00 น." for item 6). The TVSpeech counterpart (line 408) does name the transcript.
- **N5 (information; FLEURS §10, lines 550 and 561).** "How to read the table" says the method's pick is copied from the list, but item 6's cell adds "(`variant_best`)", which the list does not have. Harmless: the same line 550 says that for item 6 the cell also gives the variant result of §7.
- **N6 (information; not checkable by qa).** The sentences "The option the user chose read: …" (FLEURS line 577, TVSpeech line 399) quote dialog option text that is not in my brief. The answers themselves are verbatim. The lead holds the dialog.

Information only, pre-existing and not introduced by this branch: TVSpeech Scope (line 8) and §9 (line 363) still say that FLEURS was not run (§9: "It runs next …"). v4 edits §9 but keeps these lines. The FLEURS report exists, so they are stale.

## Open questions for research-lead

1. 0005 §1 says "The user listens". For items 15 to 19, the user's answer says listening was not needed. Should these five count as listened to, or should TVSpeech §10 say they rest on the transcript (N1)? This is a framing decision; no figure depends on it.
2. N3: will the user commit the listening list unchanged first (blob `8bbfb45a…`), with the Status-line update in a separate commit? If not, the Provenance anchor sentence in both reports needs an update.
3. Should N1, N2 and N4 be fixed in a short text round before the merge, or carried as notes? None is blocking.
