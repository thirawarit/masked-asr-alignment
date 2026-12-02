# 0005: Gate 4, results review: listening, more data, variant rule and flag, side tasks (amends 0001 §4 and §8)

- Status: **Accepted**
- Date: 2026-11-26
- Decided by: the user, at Gate 4. The answers, verbatim:
  - FLEURS report: "Final after listening (Recommended)"
  - More data: "Plan it, no download yet (Recommended)"
  - Variants: "Accept, and add a flag (Recommended)"
  - Side tasks: "Manim animations, Docker image, Report-format checks"
- Author: research-lead
- Based on:
  - `docs/reports/2026-11-25-tvspeech-run.md` (final, v2)
  - `docs/reports/2026-11-26-fleurs-run.md` (Draft v2)
  - the qa reports of 2026-11-26
  - runs `20261126-tvspeech-full-10b351a` and `20261126-fleurs-full-10b351a` (commit 10b351a)

## 1. FLEURS report: final after listening
- evaluation-analyst prepares a listening list. For each item it gives the clip id, the audio path, the span's start and end time in seconds, the transcript, both main candidates, any variant, and the scores. The list covers:
  - the 13 FLEURS digit winners;
  - the 1 FLEURS main time span where a variant is preferred by the deciding scorer (test/14078229348975221602 s0);
  - the 6 TVSpeech spans where the combined scorer disagrees with the silver label.
- **The user listens** and records, for each item, what was heard: digit, cardinal, variant, or unclear.
- evaluation-analyst adds those notes to the FLEURS report (and to the TVSpeech report for its 6 spans) as a separate "Listening check" section, quoting the user's notes verbatim. Only then is the FLEURS report marked final.
- **Listening is evidence on a small set, not a relabelling.** No reported figure changes because of it.

## 2. More data: plan only
- data-curator writes a concrete **Stage A plan** for Porjai Central (CC-BY-SA-4.0) and nothing else. It is research only: no download.
- The plan gives:
  - exact files and sizes from the Hub file listing, checked by a dry run (metadata only);
  - licence terms and attribution;
  - expected span counts for phone, price and time;
  - how the read prompts map to the manifests;
  - the number-reading questions these data raise: ทุ่ม and ตี clock times, phone groupings, and the ศูนย์/โอ variants.
- The 1.92 GB download needs a **separate** approval from the user.
- The ทุ่ม/ตี span rules are decided only if the data is approved (they would amend 0003).

## 3. Variant comparison rule and the `variant_best` flag (amends 0001 §4 and §8)
1. **Comparison rule.** This adopts evaluation-analyst's rule from the FLEURS report §7 (formerly [ASSUMPTION]).
   - Each variant is compared with **one** main reading:
     - cardinal-family variants (e.g. `cardinal_mong`, `cardinal_jud`, `cardinal_nalika`) with the main cardinal;
     - `digit_o` with the main digit.
   - The comparison uses the span's **deciding scorer** (0002 change 1) and its measure and tie rule:
     - CTC uses the mean per frame over the main pair's W (0002 cl. 5), with ε = 0.02.
     - The decoder uses the summed span CE with ε_dec = 0.5, or the sentence CE if a token crosses the span edge in **either** the variant or the main reading it is compared with.
   - No CIs for variant comparisons.
2. **The `variant_best` flag.** A scored span is flagged `variant_best` when at least one variant scores better than **both** main readings by more than the deciding scorer's tie threshold, under that scorer's measure from rule 1. The variant has to beat the better of the two main readings by more than ε (CTC) or ε_dec (decoder).
   - The flag does **not** change the main win rate, mean Δ or any CI.
   - It is reported per format and overall as a count and share. `latin_adjacent` spans are counted separately.
   - The report lists every flagged span with its clip id, for listening.
3. **Interfaces and names** are for qa-reviewer to propose in the catalog, and then for evaluation-analyst to build.

## 4. Report-format checks (PLAN-10 / PROP-10)
Every run report under `docs/reports/` contains the following literal markers, so qa-reviewer can test for them.
- **A `## Provenance` section.** For each run used, it has a line `Run id: <run-id>`, a line `Commit: <git commit>` and the settings: eps, eps_dec, leak threshold, resamples, seed.
- **A `## Dropped clips` section** listing every dropped clip id. It says "none" if there are none.
- **A line that starts with `Prior check:`** and gives the gap in points and the verdict.
- **These exact caveat sentences, where they apply:**
  - TVSpeech credit: "TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated."
  - Every report: "TVSpeech and FLEURS results are never pooled."
  - FLEURS: "FLEURS results are reported without ground truth."
  - FLEURS: "Sentence-id grouping does not cover shared speakers or articles."
  - FLEURS: "Whether the model was trained on FLEURS is not stated."
  - TVSpeech: "Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech cannot be ruled out."
- qa-reviewer turns PROP-10a–e into tests against these markers. evaluation-analyst updates both existing reports to contain them, without changing any figure.

## 5. Side tasks (after Gate 2, allowed any time)
- **manim-animator:** animations of the CTC alignment path for both candidates, the span mask over W, and the candidate comparison. They use real clips from the runs above, read-only. Rendered output goes to the git-ignored `media/`.
- **devops-builder:** a uv-based Dockerfile (`uv sync --frozen`, Python 3.13) with the Manim system libraries. It runs offline, with model weights and data mounted rather than baked in, and has a `.dockerignore` that keeps credentials and data out.
- Each one goes through QUALITY_CHECK (qa Phase B) and the user's merge.

## 6. Clarifications after qa Phase A (`qa-reviewer/phase-a-0005` @ 8ff33aa)
These are lead decisions, within the accepted text.
1. **Crossing tokens (PLAN-21).** If **any** of the three readings (the variant, the main cardinal or the main digit) has a token crossing the span edge, every comparison for that variant uses the sentence CE. This follows 0002 cl. 16: all readings are judged with the same measure.
2. **Exactly at the threshold (PLAN-22).** A margin equal to ε (CTC) or ε_dec (decoder) is a tie, not a variant win, because §3.2 says "by more than". A variant with no decoder score on a decoder-decided span is skipped and counted.
3. **Share denominator.** `variant_best_share` is computed over `n_main`, all main spans in the row. Shares for `latin_adjacent` spans are computed over the `latin_adjacent` count.
4. **Caveats in the FLEURS report.** It also carries the TVSpeech credit sentence and the decoder-alone upper-bound sentence, because it relies on the TVSpeech gate run.
5. **Literal formats (PLAN-23).** qa's proposal is adopted:
   - a line `Settings: eps=…, eps_dec=…, leak_threshold=…, n_resamples=…, seed=…`;
   - on the `Prior check:` line, a verdict word that is one of `passed`, `flagged` or `undefined`;
   - file hashes as `sha256 <file>: <hex>` lines.

## 7. Follow-up decisions by the user (2026-11-26)
The answers, verbatim:
- Merges: "Tests + plan now (Recommended)". This merges `qa-reviewer/phase-a-0005` and `data-curator/stage-a-plan`. The listening list merges after its excerpt paths are fixed.
- Porjai Stage A: "Not now (Recommended)". **No download.** Phone stays "no data", and price and time stay thin. The plan stays on file in `docs/research/datasets.md` §9. BOTNOI is not downloaded either.
- Listening excerpts: "Helper copies them (Recommended)".
- Docker: "Verification build, CPU-only torch on Linux".
  - Linux torch is pointed at the PyTorch CPU wheel index, which changes `pyproject.toml` and `uv.lock`. macOS keeps the default build with MPS.
  - The user starts Docker Desktop, and devops-builder builds the image, runs the suite in the container and records the base-image digests.

## 8. Follow-up decisions by the user (2026-12-02)
The answers, verbatim:
- **Listening:**
  - The notes are filled in: "I just updated @docs/reports/2026-11-26-listening-list.md with my answers."
  - Commit the filled list with the merge: "Sure."
  - Item 6 note: "What the speaker said".
  - Items 15–19 note: "Item was unnecessary". Those items therefore rest on the transcript's written reading and are not independent evidence against the silver label.
  - The list's Status line: "I'll edit it myself (Recommended)".
- **Docker verification build:**
  - "Docker is running."
  - Base images: "Pin to digests (Recommended)". The Dockerfile pins python:3.13-slim-trixie and uv 0.7.8 by digest, and a digest bump is a deliberate, recorded change.
  - Container font: "Font fallback in style.py (Recommended)". manim-animator adds a fallback chain and fixes N11; no new package.
  - Container evaluation run: "Not now (Recommended)". The CPU slowdown stays [ASSUMPTION].
- **Future GPU use:**
  - The user's words: "In the future, might use on h100. (a Linux server)".
  - The decision: "Note it for later (Recommended)".
  - This is a future direction only. The image stays CPU-only (§7) and no code changes.
  - A GPU variant would need a CUDA torch build, a separate lock or build target, CUDA device selection in `align/`, and the NVIDIA Container Toolkit, and would amend §7 by a new decision.

## Order of work
1. In parallel:
   - evaluation-analyst prepares the listening list (§1);
   - data-curator writes the Stage A plan (§2);
   - qa-reviewer Phase A writes the tests for §3 and §4;
   - manim-animator and devops-builder start their side tasks (§5).
2. After the qa tests are merged, evaluation-analyst builds §3 and updates both reports for §4. Then qa Phase B, and the user merges.
3. After the user's listening notes, the FLEURS report is marked final.
