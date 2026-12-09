# Phase B (short): `evaluation-analyst/readme-model-cuda` @ 778388b

- Date: 2026-12-09
- Reviewer: qa-reviewer
- Base: `claude-opus-5-5/masked-asr-alignment` @ 98f5e47
- Builder worktree: `.claude/worktrees/agent-a610a16b61b0e8aef`
- Scope: a README-only side task. The user's request, verbatim: "modify README make sure that we add some steps for downloading a model and using cuda when run this project." The user asked for a short QA, then a merge.
- **Verdict: PASS.** No blocking findings.

## Checks

| # | Check | Result |
|---|---|---|
| 1 | `git diff 98f5e47 778388b --stat` | `README.md` only, +130/−5. No `tests/` change |
| 2a | Model A pins | Encoder `945a87c38a2a6390e43dbca1d09c060fd4c00bc2` and head `da0a5a6988bc2f5fad6435632efba487e79e986c` match 0000 decision 1 and `constants.py:11,13` |
| 2b | Model A file lists | Positional, after the repo id. They cover every file the loader checks: `_load_head` (`align/model.py:180`): `config.json`, `ctc_vocab.json`, `head.safetensors`; `_load_whisper` (`:214`): `config.json`, `model.safetensors`, `preprocessor_config.json`, `tokenizer.json`; `_load_tokenizer` (`:250`): `tokenizer.json`, `tokenizer_config.json`, `added_tokens.json`, `special_tokens_map.json`. The extra `vocab.json`, `merges.txt` and `normalizer.json` are tokenizer files under 0000 decision 1's "tokenizer files". `adapter/` and `standalone_align.py` are left out, as 0000 requires |
| 2c | Target folders | `models/typhoon-whisper-medium` and `models/typhoon-whisper-medium-ctc` = `ENCODER_DIRNAME` and `HEAD_DIRNAME` (`align/model.py:49-50`) |
| 2d | Dry run (head command, hf 2.4.0, to a scratch dir) | `Will download 3 files (out of 3) totalling 116.8M`: `config.json`, `ctc_vocab.json`, `head.safetensors`. As the README says |
| 3 | `--include` warning | Confirmed with `--include config.json ctc_vocab.json head.safetensors --dry-run`: `UserWarning: Ignoring --include since filenames have been explicitly set.`, and only 2 files (`ctc_vocab.json`, `head.safetensors`) are listed. `config.json` is dropped. The README text is accurate |
| 4a | Edge revision | `da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8`, as asr-models §8.1 and 0010 have it |
| 4b | Edge file list | It matches the §8.4 "minimum" rows (in 3f8cb20): the `.nemo`, the three `tokenizer/` files, `training_config.json` and `README.md`. A dry run lists all 6 files (133.4M). The 4 `eval/*.jsonl` files are a separate, optional command, labelled as the decision 6 approval, which they are |
| 4c | `keyword_boosting/` | Skipped, and the README says why (a pickle) |
| 4d | Not usable / `.nemo` never loaded | Both stated: "Not usable yet. This tree has no edge loader", and "The `.nemo` is never loaded by the project". The conversion description matches 0010 decision 3 (isolated, offline, no NeMo, `model.safetensors` + `model_config.json`) |
| 5a | Device order and errors | Matches 0009 decision 2 and clarifications 2 and 6: the exact match, `cuda:N` with no leading zero, empty counts as unset, `ValueError` for a bad value, `RuntimeError` for a missing device, no fallback (`align/model.py:73-105`) |
| 5b | TF32 | Off for matmul and cuDNN, no bf16/fp16 (decision 3, `configure_fp32_numerics`) |
| 5c | `--extra cuda` | Marked "not available yet". The quoted error is the real one: `uv sync --frozen --extra cuda --dry-run` gives ``error: Extra `cuda` is not defined in the project's `optional-dependencies` table``. The command is not in a fenced block, so CDOC-01 still fails on purpose (see below) |
| 5d | Smoke-check steps | Decision 9 steps 1–3, with **0 failed AND 0 skipped** (clarification 1) and `-rs`. It uses the Markers command (`MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 … pytest -m model -rs`). Step 3 is the Quick start command plus `MASKED_ASR_DEVICE=cuda` |
| 5e | `run_manifest` one-liner | Keys `device`, `torch_version`, `cuda_version`, `gpu_name`, `tf32` match `torch_provenance` (`align/model.py:130-138`) and `eval/run.py:664-666`. The expected `tf32` value `{'cuda_matmul': False, 'cudnn': False}` matches the field names. The `cuda_version` wording ("torch's build, not the driver's") matches clarification 3 |
| 5f | CUDA image | Marked "planned, not built yet" (decision 7). Defers the commands to devops in docker.md |
| 6a | CDOC tests (`tests/test_cuda_docs.py`) | 1 failed (CDOC-01, expected), 2 passed, 2 skipped (CDOC-04/05, devops step 5). Same as the 0009 Phase B report |
| 6b | Full suite, builder worktree, `uv sync --frozen --extra animations`, model tests off | **1078 passed, 14 failed, 55 skipped** (1147). Unchanged from the base. The 14 failures are CDOC-01 and PKG-01, 02, 03 ×2, 04, 05 ×2, 07, 08 ×2, 10 ×2 and 11[cuda]. All of them are devops-builder step 2 |
| 6c | Relative links | 83 relative links and anchors outside code blocks, 0 broken, including the new `#download-the-model` and `#run-on-an-nvidia-gpu-cuda` |

The project limits hold: no `src/` change, and no `trust_remote_code`. Every download needs approval, and the README says so.

## Findings

### Blocking
None.

### Non-blocking
- **N1. Update when 0010 lands on the base, and again when the 0010 build lands.** These lines are true at 98f5e47 but will go stale:
  - README:93 "Decision record 0010 (accepted on 2026-12-09, not yet in the repository)". 0010 is being committed to the base (3f8cb20), so this goes stale as soon as that merges. It should then link to `docs/decisions/0010-model-typhoon-asr-edge.md`.
  - README:155 "There is no conversion command in this repository." The user has decided that the 0010 build adds a conversion command. Replace this line with that command when the build lands.
  - The heading "Model A (the current default)" (README:101), and the edge section's "Not usable yet". Under 0010 clarification 6b, edge becomes the default and model A becomes opt-in (`--model model_a`).
  - README:155 also cites `docs/research/models-downloaded.md` §2 as "arrives with the 0010 work". Correctly, it is not a link yet. Make it a link once the file exists.
- **N2. Edge file count wording.** README:148 calls the 6 files "model files", but one of them is the card's `README.md`. §8.4's sixth row also has `.gitattributes` (1,635 bytes, provenance only), and the command leaves it out. This is harmless, since it is not needed for loading. Mention it only if the 0010 download record lists it.

## Earlier rounds
This is the first round for this branch. CDOC-01 and the 13 PKG failures are the same failures recorded in `2026-12-09-alignment-engineer-cuda-device.md`. They are owned by devops-builder step 2, not by this build.
