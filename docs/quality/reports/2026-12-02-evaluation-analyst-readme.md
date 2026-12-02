# QA Phase B: `evaluation-analyst/readme` @ 2b67f6c

- Date: 2026-12-02
- Reviewer: qa-reviewer (branch `qa-reviewer/phase-b-readme`)
- Delivery: `evaluation-analyst/readme` @ `2b67f6c`, worktree `.claude/worktrees/agent-acca573976f8542a8`. The user's request, verbatim: "Update README.md and commit".
- Base: main @ `20b0a24`. There is no local ref named `main` in this repository (`git rev-parse main` fails), so every diff below uses the commit id.
- Sources checked (all on 20b0a24): TVSpeech report v4 and FLEURS report v4 (§§1–10, Provenance, Caveats), decisions 0000–0005, `docs/research/asr-models.md`, `docs/research/datasets.md` §9, `docs/research/datasets-downloaded.md`, `docs/reports/2026-11-26-listening-list.md`, `docs/quality/catalog.md`, `docs/build/docker.md`, `Dockerfile`, `pyproject.toml`, `.gitignore`, `animations/README.md`, `docs/team/roster.md`, and the `src/` modules the README describes.

## Verdict

**Blocking failure (B1, wording only).** Every figure matches its source, the suite passes with the expected counts, every command runs, and the caveat and licence sentences are verbatim. One claim in "Listening check" goes beyond the sources: it says the user listened to all 19 spans and that all 6 TVSpeech spans "were heard". 0005 §8 says that for items 15–19 listening was unnecessary.

## 1. Diff and test changes

- `git diff 20b0a24..2b67f6c --stat`: `README.md | 231 +` (1 file). The base README was empty (blob `e69de29`).
- No file under `tests/` changed: **no violation**.
- The README in the builder's worktree is the committed one: blob `527c87c5…` for both `git hash-object` and `2b67f6c:README.md`.
- No `src/` change, so the project limits (no `trust_remote_code`, no network inference) are not affected. Their tests pass (§5).

## 2. Figures (check 1)

Every number was compared with its source cell. All match exactly.

| README section | Source | Result |
|---|---|---|
| TVSpeech win-rate table (5 rows + overall: n, clips, rate, clip CI, group CI, g, "undefined (4)", "undefined (3)", "no data") | TVSpeech §3 table 1 | match |
| Digit rate 0.140; mean Δ 3.472 [2.874, 3.989] [2.712, 4.502] (14), n 282; mean ΔDEC 16.08 [12.01, 20.04] [9.72, 21.77] (16), n 181 | TVSpeech §3 table 2 | match |
| Silver: 455/461 = 98.7 %, clip [97.7, 99.6], group [96.7, 100] (16); CTC 441/462 = 95.5 %; decoder 462/462 = 100 %, upper bound | TVSpeech §4, §8 | match |
| 460/461; 275/281; prior gap 0.00 passed; `variant_best` 0 of 463; date group CI on exactly 10 videos | TVSpeech §6, §5, §3 | match |
| FLEURS win-rate table (incl. "undefined (2)", "undefined (4)") | FLEURS §3 table 1 | match |
| Digit rate 0.041; mean Δ 2.439 [2.041, 2.857] [1.832, 3.030] (49), n 157; mean ΔDEC 15.07 [13.85, 16.30] [13.43, 16.96] (57), n 195 | FLEURS §3 table 2 | match |
| 348/349; 154/154; 13 digit winners and 3 ties (10 date decoder years, 1 time decoder, 2 plain CTC "403") | FLEURS §6, §3, §6.1 G | match |
| `variant_best` 1 of 352 (0.003), 12.00 นาฬิกา / `cardinal_jud`; 2 of 23 `latin_adjacent` | FLEURS §7 | match |
| 570 clips; 1,447 kept, 13 > 30 s dropped | TVSpeech §1; FLEURS §1, Dropped clips | match |
| ε 0.02, ε_dec 0.5, leak threshold 0.5, 1,000 resamples, seed 20261121, < 10 groups undefined | 0001 §6–8, 0002 C, 0004 d. 1–3, §5.1 | match |
| FLEURS listening: 12 of 13 digit, item 6 `cardinal_jud` | FLEURS §10 | match (see N1 for wording) |
| 913 items; 884 passed, 29 skipped (19 `model`, 10 font cases) | catalog "Tests" (lines 212–219) | match, and reproduced (§5) |
| Docker: CPU-only Linux torch, digests for python:3.13-slim-trixie, uv 0.7.8 and the frontend, `/models` `/data` read-only, `/runs`, MPS not in container, H100 future only | docker.md; `Dockerfile` lines 1, 22, 28, 68; 0005 §8 | match |

## 3. Pooling, caveats, licences (checks 2 and 3)

- **Never pooled:** results are in separate TVSpeech and FLEURS subsections with separate tables. The sentence "TVSpeech and FLEURS results are never pooled." appears at README.md:44 and :109.
- **Six caveat sentences** (README.md:108–113): each matches 0005 §4 character for character.
- **FLEURS licence** (README.md:226): "FLEURS (google/fleurs) is licensed CC-BY-4.0." Exact.
- **TVSpeech licence** (README.md:225): the 0005 §4 sentence. Exact.
- **Model A:** the revisions `da0a5a6988bc2f5fad6435632efba487e79e986c` (head) and `945a87c38a2a6390e43dbca1d09c060fd4c00bc2` (encoder) match 0000 decision 1 and asr-models.md line 24. The licences Apache-2.0 (head) and MIT (encoder), and "No extra terms appear on either card", match asr-models.md line 48 and 0000.
- **Project licence:** "no licence file" is correct. 20b0a24 has no LICENSE, LICENCE or COPYING file, and `pyproject.toml` has no licence field.
- **Listening framing:** the README says "Listening is evidence on a small set, not a relabelling. No reported figure changed because of it." (README.md:103), and it says that 5 of the TVSpeech items are not independent evidence. But see **B1**.

## 4. Commands, paths and links (check 4)

Each command was run with `--help` through `uv --directory <builder worktree> run --frozen`:

| Command | Result | Flags in the README present in `--help` |
|---|---|---|
| `python -m masked_asr_alignment.data.build` | ok | `--dataset all` |
| `python -m masked_asr_alignment.eval.run` | ok | `--manifest`, `--out`, `--prior-check-summary`, `--limit`, `--clip-id` (repeatable), `--overwrite` |
| `python -m masked_asr_alignment.eval.resummarize` | ok | `--run`, `--manifest`, `--out` |
| `python -m masked_asr_alignment.data.fixtures` | ok | none |
| `pytest` | ok | `-m` |

- The behaviour claims match the code. `eval/resummarize.py` refuses an `out` inside the run folder (lines 81–92) and a manifest whose sha256 differs (lines 195–201), and it loads no model (docstring line 7). `data/fixtures.py` requires the wavs (lines 115–118). The console script prints only a greeting (`src/masked_asr_alignment/__init__.py:2`).
- Every relative link and tracked path in the README exists at 20b0a24. That covers decisions 0000–0005, both run reports, the listening list, `datasets.md`, `datasets-downloaded.md`, `asr-models.md`, `docker.md`, `catalog.md`, `docs/quality/reports/`, `animations/README.md`, `docs/manim-setup.md`, `docs/team/README.md`, `docs/team/roster.md`, `docs/decisions/`, `.python-version` (3.13), `uv.lock`, `tests/conftest.py`, `Dockerfile`, `.dockerignore`, `pyproject.toml`, `src/masked_asr_alignment/{data,numbers,align,scoring,eval}/` and `constants.py`.
- Some paths do not resolve by design: `data/…`, `models/…` and `media/` are runtime locations, each labelled git-ignored in the README. `user_files/requirements.md` also does not resolve (N4).

## 5. Suite (check 6)

`uv --directory .claude/worktrees/agent-acca573976f8542a8 run --frozen pytest -q -rs`, with `MASKED_ASR_RUN_MODEL` unset:

**884 passed, 29 skipped, 0 failed (913 items)**, 40.7 s.
- 19 skips: "model tests are off (set MASKED_ASR_RUN_MODEL=1)": `test_align_emissions` 8, `test_align_model` 3, `test_align_vocab` 3, `test_eval_run_model` 3, `test_scoring_decoder_score` 2.
- 10 skips: ANIM-02, `font 'Waree' is not installed here` ×5 and `font 'DejaVu Serif' is not installed here` ×5.

This equals the catalog's last recorded run.

| Test group | Result |
|---|---|
| All 35 files, model off | pass (884) / skip (29) / fail (0) |

## 6. Credentials and claims beyond the sources (check 5)

- No `/Users/…` path, user name, token, password, key or login in the README (grep).
- No download instruction. The README says "Every download needs the user's approval first." (README.md:128), and it says Porjai was not downloaded (0005 §7).
- `khammoon` is not mentioned. GPU is "a future direction only … not supported now". Phone is "no data" in both tables and in its own subsection.
- One claim beyond the sources: B1.

## Findings

### Blocking

- **B1. Listening is overstated for items 15–19** (README.md:99 and README.md:101).
  - README.md:99 says "The user listened to 19 selected spans".
  - README.md:101 says "all 6 spans where the method disagrees with the silver label were heard as cardinal".
  - What the sources say:
    - 0005 §8: for items 15–19 the user's answer is "Item was unnecessary", and "Those items therefore rest on the transcript's written reading and are not independent evidence against the silver label."
    - TVSpeech §10 (lines 392 and 398): it counts only the **Heard field** ("The Heard field is 'cardinal' on all 6"), and it says the note on items 15–19 "is not a statement about what was heard. It says that listening was not needed."
  - So the README claims listening on five spans where the user said listening was not needed. Its next sentence then contradicts this.
  - Same issue in an earlier round: yes, related. The listening-check review (`2026-12-02-evaluation-analyst-listening-check.md`, N1 and open question 1) raised the same framing for the TVSpeech report. The lead resolved it in 0005 §8. This README does not follow that resolution.
  - Suggested wording (no figure involved):
    - "The listening list has 19 selected spans, and the user filled in a Heard field for each."
    - "TVSpeech: on all 6 spans where the method disagrees with the silver label, the Heard field is cardinal, as the silver label says. On 5 of them (items 15–19) the user noted that listening was not needed, because the transcript already spells the reading out. Those 5 rest on the transcript's reading and are not independent evidence. Only item 14 is."

### Non-blocking

- **N1** (README.md:100). "The 13th was heard as the variant `cardinal_jud`" can be read as listening item 13, which was heard as digit. The span is item 6 (FLEURS §10). Suggested: "The remaining one, item 6 (12.00 นาฬิกา), was heard as the variant `cardinal_jud`."
- **N2** (README.md:125–128). The paragraph covers model weights and data, then says "What was downloaded, and how, is recorded in docs/research/datasets-downloaded.md". That file records the datasets only; no model download appears in it. The model files and revisions are in 0000 decision 1 and in the local download records. Suggested: "The dataset downloads are recorded in …; the model files and pinned revisions are in 0000."
- **N3** (README.md:129). "The code finds the folders through `MASKED_ASR_MODELS_DIR` and `MASKED_ASR_DATA_DIR`. The tests also search upwards" suggests that only the tests search upwards. The code does too: `align/model.py:53` ("`$MASKED_ASR_MODELS_DIR`, else `<repo>/models` found upwards") and `data/paths.py:19`.
- **N4** (README.md:7). `user_files/requirements.md` is in the `/user_files/` folder that `.gitignore` lists as "Local-only folders", so the path does not resolve on main. It leaks nothing, but a public README points to a file readers cannot get. Suggested: drop the pointer, or say the requirements are kept locally and not published.
- **N5** (README.md:197). "They use real clips from the recorded TVSpeech run." But `animations/README.md:3` names the gate-consistent run `20261126-tvspeech-full-10b351a`, while the README's Results section names `20261125-tvspeech-full-b69f3be` as the TVSpeech run (README.md:50). The scores are byte-identical (TVSpeech report, Provenance), so no figure is affected. Naming the 10b351a run would avoid confusion.

## Open questions for research-lead

1. B1 is blocking because it is a claim beyond the sources in the section the brief singled out. Do you want it treated as non-blocking wording instead? No figure is involved. (Answered: the lead kept B1 blocking.)

## Re-check round 1: `evaluation-analyst/readme` @ 7a37258

- Delivery: 7a37258, one commit on top of 2b67f6c ("README fix round 1 (qa Phase B) …").
- `git diff 2b67f6c..7a37258 --stat`: `README.md | 14 +++++++-------`. Nothing under `tests/` changed: **no violation**.
- The README in the builder's worktree is the committed one: blob `a81ff3e0…` for both `git hash-object` and `7a37258:README.md`.

**Verdict: PASS.** B1 and N1–N5 are resolved. No figure changed. The item 6 span text is byte-equal to the source. The suite passes.

### Findings from round 1

| Id | Status | Evidence (README @ 7a37258) |
|---|---|---|
| B1 | **resolved** | Line 99: "The listening list has 19 selected spans, and the user filled in a Heard field for each". Line 101: "the Heard field is cardinal on all 6". It quotes "Item was unnecessary" verbatim (0005 §8) and says the 5 items "rest on the transcript's written reading and are not independent evidence against the silver label. Only item 14 is", which matches 0005 §8 and TVSpeech §10 lines 398–399. The added "One listener; the list was not blind." matches the §10 limitations of both reports. |
| N1 | resolved | Line 100 names "item 6 (test/14078229348975221602.wav, "12.00 นาฬิกา")". "Heard field is digit on 12" matches FLEURS §10. "was heard as the variant `cardinal_jud`" is supported by the user's clarification "What the speaker said" (0005 §8; FLEURS §10). "also the `variant_best` span" matches FLEURS §7. |
| N2 | resolved | Line 128 gives the dataset downloads as `datasets-downloaded.md` and the model files as 0000 decision 1, which lists them. |
| N3 | resolved | Line 129: "the code (`align/model.py`, `data/paths.py`) and the tests search upwards", which matches `align/model.py:53` and `data/paths.py:19`. |
| N4 | resolved | Line 7 gives the path as plain text, not a link, and says the file "is kept locally (git-ignored) and is not part of the repository". Nothing broken is linked, and nothing private is disclosed. |
| N5 | resolved | Line 197 names `20261126-tvspeech-full-10b351a` and says its scores are byte-identical to `20261125-tvspeech-full-b69f3be`, which matches `animations/README.md:3` and the TVSpeech report Provenance (line 16). |

### No figure changed

`git diff --word-diff=porcelain 2b67f6c..7a37258` touches only lines 7, 99–101, 128–129 and 197. Neither results table, nor any rate, CI, n, g, Δ, silver, cross-check or count bullet, is in a hunk. The numbers that do appear in the changed text are item numbers (1–13, 6, 14–19, 15–19, 14), counts already in the sources (19, 12, 6, 5), the clip id, the run ids and section numbers. All of them match their sources.

### Script check of the Thai text (blocking if it fails)

A short Python script (`unicodedata`, run with `python3 -I` on the builder's README) did four things:
- It listed every character that is neither ASCII nor in the Thai block U+0E00–U+0E7F.
- It flagged any token that mixes Thai with another non-ASCII letter or mark.
- It counted code points in the Bengali block U+0980–U+09FF.
- It checked that every Thai token in the README occurs verbatim in the sources: both run reports, 0001, 0003 and the listening list.

The results:
- **Non-Thai, non-ASCII characters:** only `§` U+00A7 (20), `Δ` U+0394 (6), `ε` U+03B5 (4), `–` U+2013 (8), `…` U+2026 (2) and `−` U+2212 (3). All of them are punctuation or math symbols.
- **Bengali code points:** 0. **Mixed-script tokens:** 0. **Thai tokens not in any source:** 0.
- **"12.00 นาฬิกา"** occurs twice (lines 91 and 100), each as `U+0E19 U+0E32 U+0E2C U+0E34 U+0E01 U+0E32` (น า ฬ ิ ก า). That is byte-equal to the source string, which occurs in the FLEURS report and the listening list. There is no U+09BF, U+0995 or U+09BE anywhere.
- The same scan of this QA report also finds 0 Bengali code points and 0 mixed-script tokens.

### Suite

`uv --directory .claude/worktrees/agent-acca573976f8542a8 run --frozen pytest -q -rs`, with `MASKED_ASR_RUN_MODEL` unset:

**913 items: 884 passed, 29 skipped, 0 failed** (40.1 s).
- 19 skips: "model tests are off".
- 10 skips: ANIM-02 with fonts that are not installed (Waree ×5, DejaVu Serif ×5).

These counts equal round 1 and the catalog.

### Open findings after round 1

None, blocking or non-blocking.
