# Phase B: 0009 CUDA device selection, exact fp32, provenance (alignment-engineer)

- Date: 2026-12-09. Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-cuda-device` (base a4520e0, the 0009 Phase A tests).
- Branch reviewed: `alignment-engineer/cuda-device` @ cb5a3d7, base a4520e0.
  - d447b5a: `align/model.py`, `align/emissions.py`, `eval/run.py` (0009 dec. 2, 3, 5)
  - cb5a3d7: `README.md` (dec. 9; CDOC-02, CDOC-03)
- Spec: `docs/decisions/0009-cuda-gpu-support.md` (Accepted), decisions 2, 3, 5, 8, 9 and Clarifications 1–5; catalog section "0009: CUDA GPU support".
- Earlier rounds: none for this branch. The 14 failures below are the same 14 items that failed on the Phase A base for missing packaging work; they belong to devops-builder (step 2), not to this build.

**Verdict: pass.** No blocking findings. The builder's definition of done is met, and the builder's counts reproduce exactly.

## 1. Checks

| # | Check | Result |
|---|---|---|
| 1 | `git diff a4520e0..cb5a3d7 -- tests/` | empty: no builder change to `tests/` |
| 2 | Builder worktree = commit | the four changed files hash to the blobs of cb5a3d7; `tests/` is identical to the base |
| 3 | Diff scope | 4 files (+101/−16): `align/model.py`, `align/emissions.py`, `eval/run.py`, `README.md`. No change to `constants.py`, the pinned revisions, `scoring/`, `numbers/`, `pyproject.toml` or `uv.lock` |
| 4 | Full suite, builder worktree (a git checkout), model off | **1069 passed, 14 failed, 55 skipped** (1138). Failures: PKG-01, 02, 03 ×2, 04, 05 ×2, 07, 08 ×2, 10 ×2, 11[cuda] (13) and CDOC-01, all devops step 2. Skips: 22 `model` (off), 10 ANIM-02 fonts not installed, 23 "definition of done … step 5" (CDK-01 … 12, CDOC-04/05) |
| 5 | `MASKED_ASR_RUN_MODEL=1 pytest -m model -rs` (MPS, the default here) | **22 passed, 0 skipped** |
| 6 | The same with `MASKED_ASR_DEVICE=cpu` | **22 passed** |
| 7 | The same with `MASKED_ASR_DEVICE=cuda` | **22 skipped**, each "MASKED_ASR_DEVICE=cuda requested, but CUDA is not available here (torch 2.15.0, torch.version.cuda=None; …)" |
| 8 | This branch's tests (§3) on a scratch extract of cb5a3d7 (not a git checkout; `models`, `data`, `media` symlinked to the main checkout) | model off: **1077 passed, 14 failed, 56 skipped** (1147). The extra skip is RUND-09 ("not in a git checkout"), so a real merge gives **1078 / 14 / 55**. Model on (MPS): 22 passed. `MASKED_ASR_DEVICE=cuda`: 22 skipped. All 62 DEV-00 … 08 and SELF-05/06 items pass |
| 9 | Collection on this branch | 1147 items (1138 + 9) |

## 2. Pass/fail by definition of done

| Items | Owner | Result on cb5a3d7 |
|---|---|---|
| DEV-00 … 08 (47 with this branch's +6 DEV-05) | alignment-engineer | pass |
| TF32-01 … 03 | alignment-engineer | pass |
| PROV-01 … 06 (11) | alignment-engineer | pass |
| CDOC-02, CDOC-03 | alignment-engineer | pass |
| SMK-02, SMK-03 (model on) | alignment-engineer | pass on MPS and on CPU |
| SMK-01, MOD-06 … 08 (model on) | guards | pass on MPS and on CPU |
| TF32-04 ×10, SELF-05/06 (15 with this branch's +3) | guards | pass |
| All items that passed before 0009 (982 + 29 skipped of the old 1011) | guards | pass (unchanged) |
| PKG-01 … 11 (13 failing), CDOC-01 | devops-builder, step 2 | fail, as expected (not this build) |
| CDK-01 … 12, CDOC-04, CDOC-05 (23) | devops-builder, step 5 | skip, as expected |

## 3. Code against the contract

- **`device()`** (`align/model.py:73-104`):
  - Order: env, then `torch.cuda.is_available()`, then `torch.backends.mps.is_available()`, then `cpu`. Matches dec. 2.
  - `_DEVICE_VALUE.fullmatch` with `cuda(?::(0|[1-9][0-9]*))?|mps|cpu` (`:70`). That is case-sensitive, with no stripping, ASCII digits only, and no trailing newline. Matches cl. 2.
  - An empty value counts as unset (`if want:`).
  - `ValueError` names the variable and the value (`:87`). The `RuntimeError`s name the variable for no CUDA, for an index ≥ `device_count()`, and for no MPS (`:89-98`). None of them falls back to another device.
- **Device first** (`:288-290`): `load_model_a()` calls `device()` first, then `configure_fp32_numerics()`, then `_load(root, dev)`. No model file is read before the device check (DEV-06/07). `_load` no longer calls `device()` itself.
- **`configure_fp32_numerics()`** (`:108-116`): it sets only the two legacy `allow_tf32` flags. It never touches `fp32_precision`, so the flags can still be read on torch 2.15. It is idempotent (TF32-02) and needs no GPU.
- **CUDA sync** (`align/emissions.py:39-40`): `torch.cuda.synchronize(m.device)` for `cuda`/`cuda:N`, beside the MPS branch. The output is still `lp.to("cpu").clone()` from `log_softmax(logits.float())`, so CPU fp32 (DEV-08, EMI).
- **`torch_provenance(dev)`** (`:119-138`):
  - It returns exactly `torch_version`, `cuda_version` (`torch.version.cuda`, the build's version, not the driver's) and `gpu_name`.
  - `gpu_name` uses the index from `torch.device(dev)`, or `current_device()` for a plain `cuda`. It is null for `mps` and `cpu`, even on a CUDA build (PROV-03).
  - `tf32` holds two plain bools, read when called.
- **run manifest** (`eval/run.py:666`): `**torch_provenance(model.device)` sits beside the unchanged `device` and `dtype: "float32"`. No other key in `extra`, `write_run_manifest` or `src/` uses these names, so nothing is overwritten.
- **No method change (dec. 8):**
  - Same model loader.
  - `ENCODER_REVISION`/`HEAD_REVISION` and the revision checks are untouched.
  - `constants.py` is untouched, so ε = 0.02, ε_dec = 0.5 and the leak threshold are unchanged.
  - The `.float()` casts are kept. TF32-04 passes: no bf16/fp16, autocast or reduced matmul precision.
  - The decoder path still moves logits to the CPU with a blocking `.to("cpu")`.
  - LIM items pass: no `trust_remote_code`, no network.

## 4. The builder's own decisions

- **(a) `cuda:01` is a `ValueError`.** Agreed. `torch.device` itself rejects `cuda:01`, `cuda:00`, `cuda:๑`, `cuda:١` and `"cuda\n"` (all `RuntimeError: Invalid device string`, checked on this Mac). Accepting them would only move the failure to `.to(dev)`, after the revision checks. This reading of "matched exactly" (cl. 2) is the strict one.
  - **The Phase A conftest gate was looser:** `^(?:cuda(?::(\d+))?|mps|cpu)$` with `re.match`. Python's `\d` matches Thai and Arabic-Indic digits, `int("๑") == 1`, and `$` accepts a trailing newline. Three wrong values were therefore read as a missing device and **skipped every `model` item**, where `device()` fails loudly:
    - `cuda:01` with 1 GPU;
    - `cuda:๑` with 1 GPU;
    - `cuda\n` without CUDA.

    On this Mac, `MASKED_ASR_DEVICE=cuda:01` would skip, and a skip reads as a non-GPU run (cl. 1), not as a typo.
  - **Changed on this branch (stricter, nothing loosened):**
    - `tests/conftest.py:57-61`: the gate now uses the same pattern with `fullmatch`. A value it rejects is no longer skipped, and `device()`'s `ValueError` fails the run. Checked: with `MASKED_ASR_DEVICE=cuda:01`, MOD-08 now fails with `ValueError: MASKED_ASR_DEVICE='cuda:01' is not one of cuda, cuda:N, mps, cpu`. Every valid value is gated exactly as before.
    - SELF-05 gains 3 cases: `cuda:01` and `cuda:๑` with 1 GPU, and `"cuda\n"` without CUDA; all three must not skip. The Phase A gate, put back as a mutant on the scratch extract, fails exactly these 3.
    - DEV-05 gains 6 values: `cuda:01`, `cuda:00`, `cuda:๑`, `cuda:١`, `"cuda\n"`, `"cpu\n"`. All pass on cb5a3d7. On the base they fail, because `device()` ignores the env there.
    - Catalog: DEV-05 ×23, SELF-05 ×14, file rows 60 and 22, total 1147.
- **(b) TF32 is set on every `load_model_a()` call.** Agreed. Dec. 3 says "set when the model loads", and every forward pass goes through `load_model_a()` (`emissions.py:29`, `decoder_score.py:191`, and `encoder_states` since (c)). So nothing can turn TF32 back on between clips. The `tf32` that the manifest records at the end of a run is also the setting every pass used. The cost is two attribute writes per call.
- **(c) `encoder_states` goes through `load_model_a()`, with the cache keyed by `(root, device, sha256)`.** Agreed. Before this, it called `_load(root)` directly on a cache miss, which would have bypassed the device check and the TF32 call. The device in the key means a cached encoder output is never reused across devices.
  - Side effect: `device()` now runs on every call, including cache hits. That is an env read and an availability query, which is negligible.
  - A change of `MASKED_ASR_DEVICE` mid-process makes `_load` (`maxsize=1`) reload the 3 GB on the new device. Before, the model silently stayed on the old one, so the new behaviour is the correct one.
  - Minor: `cuda` and `cuda:0` are different cache keys for the same GPU. This only matters if both spellings are used in one process.
- **(d) README states `22 passed` as the expected server count.** Acceptable. It is dated ("on 2026-12-09 … on MPS"), I reproduced it, and it is the full `model` set (22 = 19 + SMK-01 … 03). See N2 for what the server needs so that 22 run.

## 5. Findings

Blocking: none.

Non-blocking:
- **N1 `README.md:162` (unchanged line, now stale).** "It runs in fp32 on MPS or the CPU." contradicts the new `README.md:38` and 0009. Proposed fix, by alignment-engineer on this branch before the merge (one line, no test impact): "in fp32 on the device `MASKED_ASR_DEVICE` selects: CUDA, MPS or the CPU (0009)". CDOC-03 does not catch it, because it only bans "no CUDA support" and "It is not supported now".
- **N2 `README.md:337-343`, server prerequisites.** "with `models/` and `data/` in place" is correct, but 4 of the 22 items need specific data folders:
  - E2E-01, E2E-02 and SMK-03 need `data/synthetic/` (`synthetic`);
  - E2E-03 needs `data/raw/` and `data/interim/manifests/tvspeech.jsonl` (`data`);
  - the other 18 (VOC-08 … 10, EMI ×8, DEC-12/13, MOD-06 … 08, SMK-01/02) need only `models/`.

  If those folders are not copied to the server, those items skip and, by cl. 1, the smoke check fails for a reason unrelated to the GPU. Suggestion: name `data/raw/`, `data/interim/` and `data/synthetic/` in that line. Owner: alignment-engineer now, or devops-builder with its README pass.
- **N3 `align/model.py:92`, README:38: the `--extra cuda` hint.** The `RuntimeError` text and the README point to `uv sync --frozen --extra cuda`, which does not exist until devops step 2 (PKG-01). This is correct once step 2 lands, and README:38 already says "not in `pyproject.toml` yet". No action.
- **N4 README lines owned by devops (as the brief notes).** README:38 ("the opt-in `cuda` extra … is not in `pyproject.toml` yet") and README:356 ("A CUDA image … is not built yet") are true today. devops-builder updates them in steps 2 and 5, and CDOC-01/04/05 enforce the commands.
- **N5 `README.md:334`, the Tests line: "1011 items … 982 passed, 29 skipped".**
  - **The problem:** this is stale since the 0009 Phase A merge. Main now has 1138 items, this branch 1147. The numbers will move twice more: at devops step 2 (PKG and CDOC-01 pass) and at step 5 (the 23 CDK/CDOC skips run).
  - **Proposal:** update it once, at the end of devops step 5. devops-builder makes the edit in the same README pass that rewrites README:38 and :356, and takes the numbers from qa's Phase B report of step 5. For a Mac with `--extra animations` and the model off, the expected numbers are 1147 items, **1115 passed, 32 skipped** (22 `model`, 10 fonts), 0 failed, assuming no new items.
  - **Until then:** if research-lead wants the line correct sooner, change only the item count and the date, after step 2: 1147 items, **1092 passed, 55 skipped**.
  - **Owner:** qa supplies the numbers; it does not edit the README.

## 6. Commands run

- `git diff a4520e0..cb5a3d7 --stat` and `-- tests/` (empty).
- `uv --directory <builder worktree> run --frozen pytest -q -rfs`; the same with `MASKED_ASR_RUN_MODEL=1 … -m model -rs`, with `MASKED_ASR_DEVICE=cpu`, and with `MASKED_ASR_DEVICE=cuda`.
- DEV/SELF items from this branch run in the builder's environment, against its `src`: 62 passed.
- Scratch extract of cb5a3d7 (`git archive`), with this branch's three test files copied over and `uv sync --frozen --extra animations`: the full suite, `-m model` on MPS and with `cuda`, `cuda:01` on `test_align_model.py`, and the old-gate mutant on SELF-05.
- `torch.device` probe of `cuda:01`, `cuda:00`, `cuda:๑`, `cuda:١`, `cuda\n` and `cpu\n` (all rejected by torch 2.15.0).

## 7. Open questions for research-lead

1. Confirm that `cuda:N` means a canonical decimal (no leading zero, ASCII digits) and that `cuda:01` is a `ValueError`. That is what the build does, and what DEV-05 and the conftest gate now pin. If `cuda:01` should be accepted as `cuda:1` instead, the build would have to normalise it before `.to()`, because torch rejects it.
2. N1: fix README:162 on this branch before the merge (recommended), or fold it into devops' README pass?
3. N5: is updating the README test counts once, at the end of devops step 5, acceptable, with the numbers taken from qa's Phase B report?

## Addendum (2026-12-09): re-check of 3569733 (README fix for N1, N2)

**Verdict: pass.** Blocking: none.

- **Scope.** `git diff cb5a3d7 3569733 --stat` shows `README.md` only (+9 −2). Nothing under `tests/` or `src/` changed.
- **N1 fixed (`README.md:162`).** The line now reads "exact fp32 (TF32 off) on CUDA, MPS or the CPU: the device `MASKED_ASR_DEVICE` names, else the first one available in that order (0009)". This matches `align/model.py:73-105` (env first, then CUDA, then MPS, then CPU) and `:114-115` (both `allow_tf32` flags off).
- **N2 fixed (`README.md:345-350`).** The data list matches the markers and fixtures:
  - All 22 items need `models/`.
  - `synthetic` covers E2E-01, E2E-02 (`test_eval_run_model.py:61,90`) and SMK-03 (`test_cuda_model_smoke.py:60`).
  - `data` covers E2E-03 (`test_eval_run_model.py:115`).
  - The builder's E2E-03 wording is correct. With `data/raw/` present the `data` marker does not skip, and `run_dataset` calls `read_manifest` (`eval/run.py:531`) on the missing `tvspeech.jsonl`, which raises. So the item fails rather than skips, as the README says. Either way the smoke check does not pass (cl. 1).
- **Nuance (no action).** Unless `MASKED_ASR_DATA_DIR` is set, the conftest finds the data root through `data/raw/` (`tests/conftest.py:92,113`). So `data/synthetic/` without `data/raw/` also skips the three `synthetic` items. The smoke check needs `data/raw/` for E2E-03 anyway, so the README guidance gives the right outcome.
- **CDOC-02/03:** 2 passed.
- **Scratch merge.** 3569733 merged into 424f139 (`--no-commit`, detached, then aborted) without conflicts. Full suite with `uv sync --frozen --extra animations`, model tests off: **1147 items, 1078 passed, 14 failed, 55 skipped**, as expected.
  - The 14 failures are PKG-01…05/07/08/10/11 ×13 and CDOC-01, all owned by devops step 2. They are unchanged from the main report.
  - A first run without `--extra animations` gave 1068/14/65. The difference is 20 manim-not-installed skips in place of 10 font skips. That comes from the environment, not from the code.
- N3, N4 and N5 are unchanged.
