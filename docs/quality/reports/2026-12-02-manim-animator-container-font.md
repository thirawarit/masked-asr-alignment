# Phase B: manim-animator/container-font (font fallback and fit-to-frame layout)

- Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-container-font` (base main 27b5dfa)
- Date: 2026-12-02
- Delivery: `manim-animator/container-font` @ ded0d28 (commits 350d673, ded0d28), worktree `.claude/worktrees/agent-a84df8ac9dc4879af`
- The user's choice, verbatim: "Font fallback in style.py (Recommended)". The option: manim-animator adds a fallback font the image already has (Loma, Waree or DejaVu Sans) and fixes the earlier cosmetic note N11 in the same round; no new package or download.
- Lead decisions in the brief: add the builder's frame-overflow check as a test (§5 below); a matching layout is enough, Waree's Latin glyphs may differ from the Mac's, no font package (builder's question 1).
- Spec: 0005 §5 (the image renders the animations); the side-task review `2026-11-26-side-tasks-manim-docker.md` (N1, N11).

**Verdict: pass.** No blocking finding. N11 is fixed. No finding of an earlier round recurs.

## 1. Scope, tests, limits

| Check | Result |
|---|---|
| `git diff 27b5dfa..ded0d28 --stat` | 5 files, all under `animations/`: README.md, alignment_path.py, comparison.py, span_mask.py, style.py (+133 −21) |
| changes to `tests/` | none |
| builder worktree `animations/` vs ded0d28 | identical (`diff -r`, `__pycache__` excluded) |
| attribution lines | none in either commit |
| `trust_remote_code`, network calls, new packages | none; `pyproject.toml` and `uv.lock` unchanged |
| LaTeX | no `MathTex`/`Tex`/`include_numbers=True` in `animations/`; every label is `Text` through `style.txt`; DOCK-07 passes |
| writes | no new write in `animations/`; `extract_alignment.py` is unchanged |

## 2. Suite (model off)

| Tree | Passed | Failed | Skipped |
|---|---|---|---|
| builder worktree, `uv --directory <wt> run --frozen pytest` (893 items, before ANIM) | 874 | 0 | 19 (`model`) |
| base 27b5dfa + ANIM (this branch, git checkout) | 879 | 5 (ANIM-02 Verdana) | 29 |
| merged extract ded0d28 + ANIM | 884 | 0 | 29 (19 `model`, 10 ANIM-02 fonts not installed) |

All 65 DOCK items pass on the builder's tree, DOCK-07 included. Collected total with ANIM: 913.

## 3. Checks asked for

### 3.1 Shown numbers unchanged, data read-only
- I dry-ran all five scenes with my own runner (`tests/_anim_frame_runner.py`, which records every string passed to `Text`), against the real extracted JSON (main checkout `media/animation_data`, read-only) and the run's `scores.jsonl` hash check.
- 280 strings in all six runs, identical in order and content: 27b5dfa and ded0d28 on the Mac (Sukhumvit Set), both with Verdana forced on the Mac, and both in the image (`''` = Pango default at 27b5dfa, Waree at ded0d28). DejaVu Serif forced in the image at ded0d28: also identical.
- Spot check on my renders (Mac and image): digit −0.962, cardinal −0.089, Δ +0.873, leak 0.008 ≤ 0.5, W = 92; leak 0.972 > 0.5, CTC −0.509 / −0.997, Δ −0.488 struck out, CE 15.42 / 0.10, ΔDEC +15.32. They match the records in the side-task report §2.
- No file under the main checkout's `data/` or `media/animation_data/` is newer than 2026-11-28 (so neither the builder nor I wrote there). All my output went to the session scratchpad and `tmp_path`.
- N1 still holds: `extract_alignment.py` at ded0d28 with `MASKED_ASR_DATA_DIR=<scratch fake root>` and `MASKED_ASR_ANIM_DATA=<fake root>/anim` exits with "refusing to write under the data folder …", and creates no folder.

### 3.2 N11 (fixed)
- `_tie_band` (comparison.py:106–117) now stops 0.05 above the tallest tick label and sits at z_index −1.
- My stills at ded0d28 (`-s -qm`), Mac and image: on the Δ axis of CandidateComparison and the ΔDEC axis of DigitLeakDecoder the band ends above the "0.0" / "0" label, and the 0 tick shows through the band. The label is fully visible in all four stills.
- On the Mac, the stills differ from 27b5dfa only around the band: mean |pixel diff| 0.00087 (CandidateComparison), 0.00037 (DigitLeakDecoder), 0 (AlignmentPathCardinalYear).

### 3.3 Text inside the frame (Mac and image)
Dry run, every visible Text after each `play` and at the end. The image runs used `masked-asr-alignment:dev` (e9b2268a…) with `--network none`, read-only mounts of the scenes, `media/animation_data` and `data/`, and a writable scratch folder; nothing was built or pulled.

| Tree | Mac, Sukhumvit Set | Mac, Verdana forced | Image, default | Image, Waree forced | Image, DejaVu Serif forced |
|---|---|---|---|---|---|
| 27b5dfa | 0 | 13 Text objects out | 13 out (Pango default) | 13 out | 13 out |
| ded0d28 | 0 | 0 | 0 (Waree) | 0 | 0 |

The 13 at 27b5dfa in the image: the title of CandidateComparison and DigitLeakDecoder, the subtitles of AlignmentPathCardinalYear and DigitLeakDecoder, the footers of SpanMaskWindow and CandidateComparison, the closing note of both AlignmentPath scenes, four "best-path log-prob over W" stats lines, and the DigitLeakDecoder result line. Widest overrun: right edge at x = 8.94 against 7.11.

I also looked at the last-frame stills of all five scenes rendered in the image. No text overlaps another text or an axis. The one exception is cosmetic: a floating tone mark in the AlignmentPath trellis names (N18).

### 3.4 Lead decision on question 1
Waree's Latin glyphs (DejaVu-derived) differ from Sukhumvit Set's. The layout matches, and every string is identical. That meets the lead's bar, and no font package was added.

## 4. Findings

### Blocking
None.

### Non-blocking (numbering continues from the side-task report)
- **N13. The builder's "12 before" is 13 (information).** At 27b5dfa in the image, the builder's own probe (`textprobe.py`, run by me in the image) and my runner both list the same 13 Text objects. All 13 are inside the frame at ded0d28.
- **N14. The font chain alone would not have fixed the image (information).** At 27b5dfa with Waree forced, the same 13 overflow. The fit helpers (`fit_width`, `fit_right`, `fit_frame`) are what bring them inside, so both parts of the change are needed. The helpers only shrink, as the builder says: `fit_width` scales only when `width > max_width > 0`. `fit_frame` also shifts, but does not change the size.
- **N15. The builder's frames predate ded0d28 (information).** `media/frames/*.png` are from 15:34; ded0d28 (the wider gap left of the ΔDEC axis) is from 15:36. So the DigitLeakDecoder frames there do not show the last commit. I rendered my own stills at ded0d28 (§3.2, §3.3).
- **N16. `_tie_band` edge case (information).** If an axis's tick labels ever reached above `y + height/2`, the band's computed height would be ≤ 0 (comparison.py:113–114). This cannot happen with the current axes, because the labels sit below the line.
- **N18. A dangling tone mark in the trellis names (cosmetic, from before this round, seen in the image).**
  - `alignment_path.py:140` builds the panel name from `c.left[-self.CONTEXT:]`. In AlignmentPathDigitYear that slice starts on a combining tone mark, so both names read "…่า | …".
  - On the Mac, Sukhumvit Set does not show the lone mark. Waree in the image draws it floating above the ellipsis. In the lower panel, it reaches up into the row of the upper trellis's frame-tick labels, next to "420".
  - The string is unchanged, and the mark is inside the frame.
  - Suggest starting the slice on a base character, or putting the dim carrier อ under a leading mark, as the row labels already do.
- **N17. My side effects.** I ran pytest in the builder's worktree with `-p no:cacheprovider`. Git-ignored `__pycache__` files may have been written; no tracked file changed. Every render and dry run wrote only to the session scratchpad or `tmp_path`.

## 5. New tests: ANIM-01, ANIM-02 (`tests/test_animation_frame.py`, helper `tests/_anim_frame_runner.py`)
Lead decision: the builder's proposed frame-overflow check becomes a test.
- **Design.**
  - It is a data test: marked `data`, and it skips without the extracted animation JSON or without `animations/`.
  - Each font configuration runs once, in a subprocess, as a Manim dry run with media in `tmp_path`. Network is refused there too.
  - ANIM-01 (×5) uses the font that `style.py` picks. ANIM-02 (×15) forces Waree, DejaVu Serif and Verdana; each font case skips where that font is not installed.
- **Would it have caught the 27b5dfa container overflow?** Yes:

  | Where | 27b5dfa | ded0d28 |
  |---|---|---|
  | image: ANIM-01 (Pango default) | 5 fail | 5 pass |
  | image: ANIM-02, Waree and DejaVu Serif | 10 fail | 10 pass |
  | Mac: ANIM-01 (Sukhumvit Set) | 5 pass | 5 pass |
  | Mac: ANIM-02, Verdana | 5 fail | 5 pass |

  - On a Mac, ANIM-01 alone does not show the overflow; the Verdana case does.
  - Without the animation JSON, all 20 skip.
- **Runtime.** About 27 s per font configuration on the Mac (two configurations there), and about 45 s for three in the image.
- **Catalog:** 913 items in 35 files; see the new "method animations, frame check" section.

## 6. Open questions for research-lead
1. ANIM-02's Verdana and DejaVu Serif cases go beyond "a matching layout is enough" for the image font. They pin the README claim that the layout does not depend on one font's widths, and Verdana is the only way to see the image's failure on a Mac. Keep them, or keep only Waree (which skips on the Mac)?
2. In the image, the default suite does not run ANIM, because the image has no `animations/` and no animation JSON. Should docker.md show how to run `tests/test_animation_frame.py` in the container, with `animations/` and `media/animation_data` mounted? qa used `--rootdir` on a read-only mounted tree.
