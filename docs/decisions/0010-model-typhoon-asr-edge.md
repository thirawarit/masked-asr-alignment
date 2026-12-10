# 0010: Replace model A with `typhoon-ai/typhoon-asr-edge` (amends 0000 decision 1 and its download conditions; 0001 §3, §5, §6, §7; 0002; 0004 decision 2)

- Status: **Accepted** on 2026-12-09 (draft v1 with the options chosen). The user's answers at the gate, verbatim:
  - Loader check (decision 6): "Published outputs (Recommended)". This approves the download of the 4 `eval/*.jsonl` files (2 `ctc_greedy`, 2 `tdt_greedy`; 1,323,646 bytes, text only). The option said "1.3 MB" and that it was a separate download approval. The lead's message to data-curator wrongly said "4 `*.ctc_greedy`" files; there are only 2. The approved size covers all 4, and all 4 were downloaded. The loader check uses `eval/tvspeech.ctc_greedy.jsonl`.
  - Pieces across the span edge (decision 9): "Widen W, flag it (Recommended)", so option (a)
  - FLEURS (decision 13): "Test split main (Recommended)", so option (a)
  - The whole: "Approve 0010"
- Date: 2026-12-09
- Author: research-lead
- Based on:
  - docs/research/asr-models.md §8 (asr-model-scout, v3, 2026-12-09);
  - the code in src/masked_asr_alignment/align/.
- The user's words, verbatim:
  - Request: "I want to change a model to `typhoon-ai/typhoon-asr-edge`."
  - Role: "Replace model A"
  - Download: "Approve, convert once". The question read: "Do you approve downloading it (about 0.133 GB, the .nemo file plus tokenizer files, skipping the pickle in keyword_boosting/) and a one-time conversion to .safetensors in an isolated, offline setup, recording both hashes?"
  - Loader: "Write our own loader"
  - Scorer: "Edge CTC only"

## What the model is (from §8; V = verified there)
- **Repo and revision:** `typhoon-ai/typhoon-asr-edge` @ `da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8`. The weights file is `typhoon_asr_edge.nemo` (133,335,040 bytes, sha256 `5a66e44b…aa3b9`), last changed in `e45f5c9`.
- **Licence:** CC-BY-SA-4.0 weights, Apache-2.0 code; not gated. V
- **Architecture** (V):
  - 33.1M parameters, FastConformer encoder (16 layers, d_model 256, 8× subsampling), trained from scratch;
  - a TDT main head plus an auxiliary CTC head over 2,048 SentencePiece pieces plus blank;
  - **80 ms frames (12.5 fps)**;
  - no attention decoder.
- **Vocabulary:** Arabic digits appear only as single pieces; there are no Thai digits; ๆ is present. The published greedy outputs contain no Arabic digits. V
- **Training data:** 4,219 h, labels made by agreement of three teacher models; how they wrote numbers is not stated. FLEURS Thai train is included. MPS support is not stated.

## Decisions taken by the user (recorded)
1. **Edge replaces model A** as the project's model. Model A (`typhoon-whisper-medium-ctc` on `typhoon-whisper-medium`) is **retired**. Its runs and reports stay as history, labelled "model A", and are never pooled with edge results.
2. **Download (approved, ≈ 0.133 GB):** the files in §8.4's "minimum" rows at `da33d5b`, skipping `keyword_boosting/` and `eval/`. data-curator downloads them to `models/typhoon-asr-edge/` with `hf download`, so the revision records exist. The `.nemo` is not opened during the download.
3. **A one-time pickle exception, for conversion only (amends 0000 "Conditions on the downloads"):**
   - Done once, by alignment-engineer, in an **isolated environment**:
     - a scratch venv outside the repo;
     - **network off**;
     - no NeMo import.
   - Steps:
     1. List the `.nemo` tar first. Extract only the weights checkpoint, the model config YAML and the tokenizer files, and reject any path that escapes the extraction folder.
     2. Load the checkpoint with `torch.load(..., weights_only=True)` only. **If `weights_only=True` refuses the file, stop and ask the user; `weights_only=False` is never used.**
     3. Read the config with `yaml.safe_load` only.
     4. Save the state dict as `models/typhoon-asr-edge/model.safetensors`, plus `model_config.json`, the parsed YAML as plain data.
   - Record the sha256 of the `.nemo`, of the inner checkpoint and of the output `.safetensors`, in docs/research/models-downloaded.md.
   - Check that the tokenizer inside the archive is byte-identical to the downloaded `tokenizer/tokenizer.model`.
   - From then on, **project code loads only the `.safetensors` file**, and the rule ".safetensors only, nothing unpickled" applies again in full.
4. **Our own loader, no NeMo dependency.** alignment-engineer re-implements:
   - the feature front end: 80-bin log-mel, 25 ms window, 10 ms hop, NeMo's normalization;
   - the FastConformer encoder;
   - the CTC output layer.

   They are built from the converted state dict and config, as was done for model A's head. NeMo is never added to `pyproject.toml`.
5. **Scorer: edge's CTC head only.** The Whisper decoder scorer of 0002 is retired with model A, so 0002 changes 1–5 and its decoder clarifications no longer apply to new runs. The 3.06 GB model A files may stay on disk to reproduce old runs.

## Proposed changes (each one needs the user's approval)
6. **Loader check: does our loader match the original?** (Recommended: **(a)**.)
   - (a) **Against the published greedy outputs.** Download the 4 `eval/*.ctc_greedy.jsonl` files (1,323,646 bytes ≈ 1.3 MB, text only; **a separate download approval**). Run our loader's greedy CTC decode on the TVSpeech clips and compare it with `eval/tvspeech.ctc_greedy.jsonl`.
     - Pass: identical text on ≥ 99 % of the 570 clips `[ASSUMPTION]`. Every mismatch is listed.
     - No NeMo is needed.
   - (b) Also run NeMo itself once in a second isolated venv and compare log-probs (max |Δ| ≤ 1e-4 `[ASSUMPTION]`). This needs downloading NeMo and about 23 packages into that venv, and NeMo builds the model from the archive's config. Only if (a) is not decisive.
7. **Frame rate and limits (amends 0001 §5.1):**
   - 80 ms frames; `base_frames_per_sec` becomes 12.5; `frames_to_seconds` and W are recomputed. Clips stay ≤ 30 s (the training range is 0.3–30 s).
   - `forced_align` needs enough frames for the target pieces. A candidate that cannot be aligned is **skipped and logged**, never forced. If one candidate of a span fails, the span is excluded as `too_few_frames`.
   - **Known weakness:** a typical number span gets about 6 frames instead of about 25, so per-frame scores are coarser. Ties may become more common; that is reported as is.
8. **Text and pieces (amends 0001 §3.5 and §3.6):**
   - **Spaces:** keep the transcript's own spaces. Inside a candidate reading there are no spaces, and the spaces at the span edges are kept as in the transcript. SentencePiece encodes the text normally, with `▁`. The old "remove all spaces" rule (and 0002 cl. 17 for zero-width characters) is replaced: zero-width characters are still removed, and runs of spaces are collapsed to one.
   - **Vocabulary check:** a candidate must encode with **no `<unk>` piece**. Otherwise the clip is skipped and logged. This replaces the 80-character check.
   - ๆ expansion, Thai-digit conversion, abbreviations and punctuation rules (0001 §3.1–3.4) stay as they are. Edge writes repetition out, so expanding ๆ matches its outputs.
9. **Pieces that cross the span edge (main scorer; replaces 0002 change 4 for CTC).** (Recommended: **(a)**.)
   - (a) **Widen W.** Encode each full candidate normally, the canonical way. W is the union, over both candidates, of the frames of every piece that overlaps the span's characters. A span whose W was widened is flagged `piece_cross` and counted per format. Both readings are still scored on the same frames (0001 §5.3 holds).
   - (b) Encode left context, span and right context separately and join the ids. W then matches the span exactly, but the text is cut into pieces in a way the model never saw in training.
10. **Digit leak (amends 0001 §7 and 0002 change 1).**
    - The detector stays: the maximum Arabic-digit-piece posterior over W from the unconstrained emissions. If it is above the threshold, the span is flagged `digit_leak`.
    - With no decoder, flagged spans are **excluded from the main win rate and reported as a count and share per format** (0001 §7 option (a)).
    - The threshold of 0.5 is re-checked on TVSpeech before FLEURS (decision 11).
11. **Thresholds are set again before FLEURS (amends 0004 decision 2).**
    - ε, in nats per frame at 80 ms frames, and the leak threshold are fixed again on the TTS and TVSpeech sets, by the 0004 procedure, **before any edge FLEURS run**, and are not changed afterwards.
    - Model A's ε = 0.02 is not carried over. ε_dec no longer applies.
12. **Scores and report (0001 §6 and §8):**
    - The span score is unchanged: the mean best-path log-prob per frame over the shared W.
    - The per-character sensitivity check stays, and a per-piece one is added.
    - The sentence-level cross-check uses edge's full CTC loss.
    - Every report states the model, revision and frame rate. "TVSpeech and FLEURS results are never pooled" stays, and model A and edge results are never pooled either.
13. **FLEURS training overlap.** Edge's training includes FLEURS Thai train, and FLEURS keeps only **test** speakers apart from train. (Recommended: **(a)**.)
    - (a) **The main FLEURS edge result uses the test split only.** The validation split is reported separately, with the caveat "edge's training data includes FLEURS Thai train; validation speakers may overlap with it."
    - (b) Both splits together, with that caveat.
14. **Number style of the training labels.** Unknown (§8.3). Every edge report carries the caveat: "How edge's training labels wrote numbers is not stated; a preference for one reading may reflect the label convention rather than the audio."
15. **Devices:** 0009 applies unchanged: `MASKED_ASR_DEVICE`, CUDA, MPS, CPU, fp32 with TF32 off. MPS is not stated for edge. The smoke test checks it; if MPS fails, edge runs on the CPU, where a 33M model is fast enough `[ASSUMPTION]`.
16. **Model tests:** the 3 GB memory note in 0002 cl. 11 no longer applies, since edge is about 0.13 GB. The `MASKED_ASR_RUN_MODEL=1` gate stays.

## What stays the same
- the research question (0001 §1);
- data and clip rules (§2);
- spans and candidates (§4);
- the shared window W (§5.3, with decision 9);
- the tie rule's form;
- the bootstrap and group CIs (0004 §3);
- report formats (0005 §4);
- winners files (0007/0008);
- TSV input (0006).

## Clarifications after the conversion (`alignment-engineer/edge-conversion` @ db7fe0b)
The conversion passed: `weights_only=True` loaded a plain OrderedDict of 667 tensors, nothing was dropped, and the round trip is exact. The hashes are recorded in docs/research/models-downloaded.md §2.

These are lead decisions within the accepted text:
1. **Front-end defaults the YAML does not state.** The loader uses:
   - NeMo's usual defaults: pre-emphasis 0.97, log guard 2^-24, power 2, centered STFT, std + 1e-5, no dither at inference;
   - the stored `window` and `fb` tensors.

   These are `[ASSUMPTION]`. They are named constants in the code, and the decision 6 check against the published greedy outputs validates them. qa pins them as constants, not as truth.
2. **The 16 int64 `num_batches_tracked` counters stay int64.** They are not used at inference. All weights are fp32, which is what "fp32" in decision 3 meant.
3. **Blank id 2048 is provisional** until the decision 6 loader check passes. It rests on the head shape (2,049 = 2,048 + 1) and NeMo's layout. qa's tests treat it as a named constant, and the decision 6 check confirms it.
5. **Tokenizer (decided by the user, 2026-12-09).** The answer, verbatim: "Add sentencepiece (Recommended)".
   - `sentencepiece` is added to `pyproject.toml` and `uv.lock` by devops-builder. The lock diff may touch only that package.
   - Candidates are encoded with the downloaded `tokenizer/tokenizer.model` (sha256 `583a8eff…f1f9`).
   - No pure-Python re-implementation.
6. **FLEURS gate (decided by the user, 2026-12-09; replaces the 0002 prior check for edge).** The answer, verbatim: "TVSpeech run + review (Recommended)".
   - Edge first runs on TVSpeech to fix ε and the leak threshold (decision 11).
   - The user then sees edge's accuracy against TVSpeech's silver labels and approves.
   - Only then may an edge FLEURS run start. There is no fixed pass mark.
   - In code, an edge FLEURS run refuses unless:
     - the edge constants are fixed;
     - it is given the run id of a finished edge TVSpeech run made with those same constants;
     - that run id is the one the user approved, as recorded in the decision log.
6b. **Model A code (decided by the user, 2026-12-09).** The answer, verbatim: "Keep, opt-in (Recommended)".
   - Edge is the default model.
   - Model A stays available with `model="model_a"` / `--model model_a`, so old runs can be reproduced.
   - All existing model A tests stay (qa option K).
   - `conftest.models_dir()` must not depend on model A's files being present for edge tests.
7. **Literal report forms (lead):** qa's proposals are adopted:
   - the `*-edge-*-run.md` naming;
   - a `Model:` line;
   - a `Settings:` line without eps_dec;
   - the sentence "Model A and edge results are never pooled.";
   - a `## Validation split` heading.

   The existing model A reports are final history and are **not edited**; their file names already identify them.
8. **qa's readings (lead):**
   - (a) a piece that reaches outside the span only by its leading `▁` does not trigger `piece_cross`: confirmed;
   - (b) U+200B, U+200C, U+200D and U+FEFF are **removed**, not turned into spaces, as decision 8 says;
   - (c) the frame formula n//160+1 followed by three halvings: confirmed, and the loader check (decision 6) is the final test;
   - (d) `make_candidates(..., spaced=...)` as the switch: confirmed.
9. **Denominators (lead):** `digit_leak_share` and `piece_cross_share` are over all spans of the row. The per-piece score is the sum over W divided by the number of span pieces. A **variant** that cannot be aligned is skipped and counted; the main span is not excluded for it. Variants are secondary (0005 §3).
10. **FLEURS gate mechanism (lead, after qa Phase A round 2 @ 0a03eb6).** qa's proposal is adopted:
    - The approved run id lives in the constant `constants.EDGE_TVSPEECH_APPROVED_RUN_ID`, None until approved. A constant rather than a docs file, because the code and the Docker image cannot rely on docs/.
    - After the user approves a TVSpeech run, a builder sets the constant on the lead's instruction. The same id is recorded here in 0010, with the user's words.
    - The edge FLEURS run takes `--tvspeech-run DIR` and refuses unless the gate conditions hold.
    - A "finished" TVSpeech run must cover the whole manifest, so a `--limit` run doesn't count.
    - The git commits of the two runs are not compared.
    - Zero-width removal for edge goes through `prenormalize(..., zwsp_as_space=False)`. Model A's default is unchanged, so old runs reproduce.
11. **A conversion command is committed (decided by the user, 2026-12-09; extends decision 3).** The answer, verbatim: "Commit a convert command (Recommended)".
    - alignment-engineer adds a command to the 0010 build that turns `typhoon_asr_edge.nemo` into `model.safetensors` and `model_config.json`, so a server can download the `.nemo` and convert it itself. The command:
      - verifies the `.nemo` sha256 (`5a66e44b…aa3b9`) first;
      - lists the tar, rejects unsafe members, and extracts only the checkpoint, config and tokenizer;
      - loads with `torch.load(weights_only=True)` only, and stops if that refuses;
      - reads the config with `yaml.safe_load`;
      - makes no network calls and imports no NeMo;
      - writes its outputs and checks their sha256 against the Mac's: `model.safetensors` `b1d44889…7a30`, `model_config.json` `37df1e8a…f1f9`.
    - It is the **only** place in the project allowed to unpickle anything, and only with `weights_only=True`.
    - qa's SAFE-E tests must allow exactly this module and nothing else. qa adjusts them before or with the build.
    - The edge loader itself still loads only `model.safetensors`.
    - The README replaces "There is no conversion command in this repository" with the command.
12. **Spaced candidates (lead, after thai-number-builder d5971fd).**
    - For edge, every whitespace character in the transcript counts as a space: ASCII space, NBSP, tab and newline each become one " " before runs are collapsed. Zero-width characters are removed (clarification 8 (b)).
    - A removed Latin word leaves its surrounding spaces behind, collapsed to one. Punctuation is still removed, not spaced (0001 §3.4).
    - Collapsing happens only when the candidate text is assembled, never in `prenormalize`, so span offsets don't move.
    - Edge callers own the wiring: the run driver (evaluation-analyst) and any align/ entry point (alignment-engineer) must call `prenormalize(..., zwsp_as_space=False)` and `make_candidates(..., spaced=True)`. numbers/ does not switch automatically on the model.
13. **Convert command details (decided by the user, 2026-12-10; extends clarification 11, after qa `qa-reviewer/edge-convert-tests` @ 122c4f5).**
    - The module is `masked_asr_alignment.align.edge_convert`, run as `python -m masked_asr_alignment.align.edge_convert --nemo <path> --out <dir>`.
    - **(a) Hash check: the metadata key order is pinned.**
      - The user's answer, verbatim: "Pin the key order (Recommended)".
      - Why: safetensors 0.8.0 writes the `__metadata__` keys in a random order on every save, so a plain `save_file` matches `b1d44889…7a30` only about 1 time in 5,040.
      - The command writes the keys in the Mac file's order and keeps the exact sha256 check. qa's stand-in reproduced both hashes this way.
    - **(b) Safety behaviors.** The user's answer, verbatim: "Check tokenizer hash, Refuse unsafe archives".
      - The command refuses the whole `.nemo` if any member is unsafe (absolute path, `..`, link, FIFO), even one it would not extract. The tests already require this.
      - The command checks the tokenizer inside the archive against `EDGE_TOKENIZER_SHA256` and refuses on a mismatch. qa adds a test for this.
      - Not chosen, so not required:
        - refusing an out folder that already holds outputs;
        - deleting an output whose hash does not match.
    - **(c) pyyaml becomes a direct dependency.**
      - The user's answer, verbatim: "Yes, add it (Recommended)".
      - devops-builder adds pyyaml to `pyproject.toml` and the lock; qa runs a short check.
    - **(d)** The README edit that replaces "There is no conversion command in this repository" (CONV-12) belongs to alignment-engineer's delivery.
14. **Tokenizer check details (decided by the user, 2026-12-10; extends clarification 13 (b), after qa `qa-reviewer/edge-convert-tokenizer` @ 5ac0695).**
    - **Order.** The tokenizer member's sha256 is checked after the member listing and the unsafe-member check, and before `torch.load`. This is CONV-14…17.
    - **Hash identity.** `EDGE_TOKENIZER_SHA256` (583a8eff…f1f9) is the hash of the downloaded `tokenizer/tokenizer.model`. The `.nemo` member `*_tokenizer.model` is byte-identical to it (docs/research/models-downloaded.md §2), so one constant serves both.
    - **(a) CLI refusal.** The user's answer, verbatim: "Either is fine (Recommended)". `main` may let the `RuntimeError` through, or print the error and return non-zero. CONV-09 and CONV-14 are unchanged.
    - **(b) Missing tokenizer member.** The user's answer, verbatim: "Yes, refuse (Recommended)". An archive without `*_tokenizer.model` is refused, as CONV-16 requires.
    - **(c) Other tokenizer files.** The user's answer, verbatim: "Leave unchecked (Recommended)". `*_tokenizer.vocab` and `*_vocab.txt` are not hash-checked. [ASSUMPTION] Decoding uses only `tokenizer.model`.
15. **The loader check criterion and piece ranges (decided by the user, 2026-12-10; amends decision 6 (a) and extends decision 9 (a), after the edge core build @ 67baa53 and qa @ e744f06).**
    - **Evidence.**
      - Our fp32, one-clip-at-a-time loader matches `eval/tvspeech.ctc_greedy.jsonl` exactly on 304 of 570 clips, with a corpus CER of 0.728 % (1,119 edits in 153,744 characters); 551 clips are within 10 edits.
      - qa confirmed these numbers.
      - alignment-engineer's diagnosis: the publisher's inference conditions (bf16, batched padding) each change about a quarter of 30 s clips, while wrong front-end constants make the match worse.
      - Details are in docs/build/edge-core.md.
    - **(a) The new pass mark for LOAD-E11.**
      - The user's answer, verbatim: "CER ≤ 1.0 % (Recommended)".
      - The corpus character error rate of our greedy CTC decode against the published text, over all 570 TVSpeech clips, must be ≤ 1.0 %. This replaces "identical text on ≥ 99 % (≥ 565 of 570)".
      - Every mismatch is still listed.
      - The bound is adopted only after qa shows that each wrong front-end setting from alignment-engineer's experiments fails it, so the check can still catch a broken front end. If any wrong setting passes, qa reports back before the test changes.
    - **(b) The test fixes are approved.**
      - The user's answer, verbatim: "Approve both (Recommended)".
      - PCE-02's 4th assertion uses span (3, 6), as its comment means.
      - PIECE-E02 allows a leading dummy-prefix piece `▁` (id 1880) with range (0, 0).
    - **(c) The dummy prefix is left context.**
      - The user's answer, verbatim: "Yes, left context (Recommended)".
      - A standalone dummy-prefix `▁` covers no characters, gets the range (0, 0), and never counts as a span piece.
      - The canonical encoding (decision 9 (a)) keeps it.
    - **(d) The discrimination check failed for 1.0 %, so (a) is superseded (qa `qa-reviewer/edge-load-cer` @ 3dbd579).**
      - **CER definition:** character Levenshtein edits summed over the 570 clips, unit cost, Unicode code points, spaces counted, no normalization, divided by 153,744 reference characters.
      - **Results.** Our settings give 0.728 % (304 identical). Two wrong settings pass 1.0 %:
        - log guard by clamp at 2^-24: 0.869 %;
        - pre-emphasis 0.95: 0.863 %.
      - Equivalent settings give 0.723–0.762 %. CPU and MPS give identical results.
      - The user's answer, verbatim: "≤ 0.80 % + settings test (Recommended)". The option read: "Bound of 0.80 %: passes our settings and the equivalent ones, fails every wrong setting tested (margin 0.07 pt). Plus a new test that checks the front end directly: log guard added (not clamped) and pre-emphasis 0.97."
      - **LOAD-E11 becomes:** corpus CER ≤ 0.80 % over all 570 clips, with every mismatch listed.
      - **A new front-end test** pins the log guard as added (not clamped) and pre-emphasis 0.97.
    - **(e) CUDA first.**
      - The user's answer, verbatim: "Wait for the server". The option read: "Don't fix the bound until the CUDA error rate has been measured on the server. The edge work waits too."
      - The 0.80 % bound is not put into the test until the CUDA CER (fp32, TF32 off) has been measured on the server and presented to the user. Until then LOAD-E11 keeps "≥ 565 of 570 identical" and fails.
      - The edge work that depends on an accepted loader (calibration runs, decision 11) waits.
4. **The offline install workaround is accepted.** Exact lock pins with `--no-deps`, including torch's runtime dependencies, all from the local cache; nothing was fetched.

## Open questions for the user (at the gate)
1. Loader check: (a) against the published greedy outputs, which needs the 1.3 MB `eval/` download approved (Recommended), or (a) + (b) NeMo once?
2. Pieces crossing the span edge: (a) widen W and flag `piece_cross` (Recommended), or (b) encode the segments separately?
3. FLEURS: (a) test split as the main result, with validation separate and caveated (Recommended), or (b) both splits with a caveat?
4. Approve 0010 as a whole (decisions 6–16)?

## Order of work, after approval
1. data-curator finishes the approved download (decision 2) and, if approved, the `eval/` files.
2. alignment-engineer does the one-time conversion (decision 3) and reports the hashes. If `weights_only=True` refuses, stop and go to the user.
3. qa-reviewer Phase A writes tests for decisions 3–13:
   - conversion records;
   - the loader contract;
   - frame rate and W;
   - spacing and `<unk>`;
   - `piece_cross`;
   - leak exclusion;
   - the threshold-fixing order;
   - report labels and caveats;
   - the FLEURS split rule.
4. Build:
   - alignment-engineer: loader, emissions, tokenization, alignment and W, and the loader check (decision 6);
   - thai-number-builder: only if span offsets need to change for the spacing rule;
   - evaluation-analyst: run labels, report caveats, the FLEURS split.

   Each build is followed by qa Phase B and the user's merge.
5. Calibration on TTS and TVSpeech fixes ε and the leak threshold (decision 11). Then the edge FLEURS run, and new reports, presented at Gate 4.
6. 0009 continues independently, with devops still waiting for the server facts.
