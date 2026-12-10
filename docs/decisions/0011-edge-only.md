# 0011: Edge only; model A code removed; no version pins; simple README (2026-12-10)

Amends 0010: decision 1, which kept model A for old runs; decision 3, the revision and hash pins; and clarification 6b.

**The user's words, verbatim:**
- "clear all model. use only typhoon-ai/typhoon-asr-edge. no need to fix version. do it quickly save my credit. youcan not check cuda remember. do not watse the time please."
- "celan README's content and write it to a new version which should not be complicate."
- "When someone use it they just follow those steps and be able to run this project.okay?"
- "go"

**What changes:**
1. **Model A code is removed:** the Whisper encoder and CTC-head loader, the decoder scorer, and their constants and tests. Old model A reports stay in `docs/reports/` as history, but they can no longer be reproduced. No model files are deleted from disk.
2. **The run uses `typhoon-ai/typhoon-asr-edge` only**, with its CTC head.
3. **No pins:** the edge revision and file-hash checks are removed. The loader uses whatever is in `models/typhoon-asr-edge/`.
4. **Thresholds** `[ASSUMPTION]`: while `EDGE_EPS` and `EDGE_LEAK_THRESHOLD` are unset, runs use eps = 0 and no leak flag, and the manifest marks both as "unset".
5. **README** is rewritten short: copy-paste steps from clone to a 5-clip run, checked in a fresh clone on the Mac. CUDA is not tested here; the user tests it on the server.

**Clarifications (the user, 2026-12-10, after the short qa review of `alignment-engineer/edge-only`):**
6. **The edge FLEURS gate is retired.** This amends 0010 clarification 6 and decision 11. FLEURS may run at any time; while the thresholds are unset, the manifest says "unset". The answer, verbatim: "Remove gate (Recommended)".
7. **A difference of exactly 0 is a tie** (`eval/metrics.py`). The old strict |d| < eps rule would have counted it as a digit win when eps = 0. The answer, verbatim: "Keep, record it (Recommended)".
8. **Model A leftovers are kept for now and listed here.** The answer, verbatim: "Leave for now, but comment something to know what happened." None of them load or run model A; they are read paths for old runs, or dead text:
   - `eval/metrics.py`: `MODEL_A`, `DECODER`, `decoder_delta`, `prior_check`, and the `dec_*` fields of `SpanResult`. `eval/run.py` writes the `dec_*` fields as null.
   - `constants.py`: `PRIOR_GAP_POINTS`.
   - `eval/winners.py`: `MODEL_A_FRAME_SECONDS = 0.02` is the default (edge runs pass 0.08), and there is a decoder branch.
   - `pyproject.toml`: `transformers`. `src/` no longer uses it, but removing it changes the lock file.
   - Stale docstrings: `data/clips.py`, `data/tvspeech.py` (`clip_log_probs`), and `numbers/__init__.py` (`align.vocab`).
   - `animations/extract_alignment.py` still calls model A code and fails if run.
   - `docs/` pages still describe model A.
   - On FLEURS, `variant_best` and the exclusion counts pool the test and dev splits, while `summary` covers test only. `main_split` puts every clip whose split isn't "test", including clips with no split, into `validation_summary`.
   - The history tests (`test_report_format.py`, `test_edge_report_format.py`) skip when the old run folders are missing.
   - An edge window can end up to 80 ms past the clip end (0010 decision 7), so the winners file's start + duration can be longer than the clip.

**Process:**
- One alignment-engineer branch, `alignment-engineer/edge-only`. The user authorized it to also edit `eval/run.py`, `tests/` and `README.md`.
- The full qa round is skipped at the user's request for speed.
- The team delivers a PR, and the user merges it.
