# 0009: CUDA GPU support for a Linux (H100) server (amends 0005 §7; takes up 0005 §8 "Future GPU use")

- Status: **Accepted** on 2026-12-09 (draft v3 as written). The user's words, verbatim: "approve 0009 as written"
  - Q1 (server facts) is still open. The CUDA version (decision 6) and the CUDA base image (decision 7) are fixed only when the user supplies `nvidia-smi` and `uname -m`. devops-builder does not pick them before that.
- Draft v3 (2026-12-09) adds decision 9. The user's words, verbatim: "yes, add the server smoke check to 0009"
- Date: 2026-12-09
- The user's answers at the gate (draft v1), verbatim:
  - Install: "Opt-in cuda extra (Recommended)"
  - Numerics: "Exact fp32, TF32 off (Recommended)"
  - Equivalence check: "Skip the check"
  - GPU Docker: "Include a CUDA image"
- Still open: Q1 (server facts from `nvidia-smi` and `uname -m`)
- Author: research-lead
- The user's words, verbatim:
  - "How to use GPUs for run a model in this project."
  - "Draft 0009 now (Recommended)"
  - Earlier (0005 §8): "In the future, might use on h100. (a Linux server)"

## Where things stand (checked in the code on 2026-12-09)
1. **Device choice.** `align/model.py:66` picks `"mps" if torch.backends.mps.is_available() else "cpu"`. There is no CUDA path.
2. **Linux torch is CPU-only.** In `pyproject.toml:46-51`, torch and torchaudio come from the `pytorch-cpu` index on Linux, per 0005 §7. On a Linux server, `uv sync` installs `torch 2.15.0+cpu`.
3. **Where the GPU would help.** These parts already run on the model's device:
   - the Whisper encoder;
   - the CTC head;
   - the decoder's teacher-forced scorer (0002).

   The forced alignment and the span loss run on the CPU (`align/ctc.py:32`, `scoring/span_score.py:57`, `scoring/decoder_score.py:207`).
4. **Precision and recording.** Everything runs in fp32 (0000 decision 1). `run_manifest.json` already records `device` (`eval/run.py:664`).
5. **The Docker image** is CPU-only and pinned by digest (0005 §7, §8).

## Proposed decisions (each one is open for the user)
1. **How CUDA torch is installed.** Choose one:
   - **(a) Recommended: an opt-in `cuda` extra.** Linux stays on CPU torch by default. `uv sync --frozen --extra cuda` takes torch and torchaudio from a PyTorch CUDA index. uv's `conflicts` setting keeps the CPU and CUDA sources apart in one `uv.lock`.
     - The Docker image and the Mac are unchanged.
     - The CUDA version is chosen in decision 6.
     - `[ASSUMPTION]` uv 0.7.8 supports index selection by extra together with `conflicts`. devops-builder verifies this first and stops if it doesn't.
   - (b) Linux default becomes CUDA, and the Docker image opts into CPU. Plain `uv sync` on any Linux machine then downloads about 2.7 GB of CUDA wheels, which reverses 0005 §7.
2. **Device selection.**
   - `device()` becomes, in order:
     - `MASKED_ASR_DEVICE` if it is set (`cuda`, `cuda:N`, `mps` or `cpu`);
     - else `cuda` if `torch.cuda.is_available()`;
     - else `mps` if available;
     - else `cpu`.
   - If a requested device is unavailable, the run stops with an error. It never falls back silently.
   - One GPU per process. Clips are processed one at a time, as now; no batching change.
   - Where `emissions.py:37` synchronizes for MPS, CUDA does the same.
3. **Numerics: exact fp32.**
   - TF32 is turned off: `torch.backends.cuda.matmul.allow_tf32 = False` and `torch.backends.cudnn.allow_tf32 = False`, set when the model loads.
   - No bf16 or fp16.

   This keeps the scores comparable with the MPS runs that the reports rest on. It costs some speed on an H100. The alternative, allowing TF32 for speed, is open (Q3).
4. **Equivalence check: dropped by the user ("Skip the check").** GPU results can be used without a CUDA-vs-MPS comparison. What remains:
   - TF32 stays off (decision 3);
   - every run records its device (decision 5);
   - a report that uses a CUDA run says, in its Provenance section: "This run was made on CUDA and was not compared with the MPS runs."
   - `[ASSUMPTION]` Small fp32 differences between devices can flip spans whose margin is close to ε = 0.02. Those spans are already reported as ties or close calls, so the user is told and nothing is hidden.

   *Superseded text (draft v1), kept for the record:*

   4. **Equivalence check before any GPU result is used.**
   - Re-score a fixed TVSpeech subset on CUDA and compare it with the recorded MPS run `20261126-tvspeech-full-10b351a`.
   - Compare:
     - the per-frame log-prob emissions;
     - the span scores;
     - the winner of every span.
   - Tolerance `[ASSUMPTION]`: |Δ score| ≤ 1e-3 per span, and **no winner or tie flips**.

   qa-reviewer turns this into `model`-marked tests that skip without CUDA. alignment-engineer runs them on the server. If they fail, the GPU results are not used, and the user decides what happens next.
5. **Provenance.** `run_manifest.json` also records:
   - the torch version;
   - the CUDA version;
   - the GPU name;
   - the TF32 setting.

   A report must never pool runs made on different devices without saying so.
6. **CUDA version.** Pick the PyTorch CUDA build that the server's NVIDIA driver supports. The user supplies the driver and CUDA version from `nvidia-smi` (Q1).
7. **Docker on the GPU: a CUDA image is included** (the user: "Include a CUDA image").
   - The CPU image stays exactly as it is: same Dockerfile target, same digests, CUDA guard still passing.
   - A second build target or Dockerfile produces the CUDA image:
     - a CUDA runtime base image, pinned by digest like the others (0005 §8);
     - `uv sync --frozen --extra cuda --extra animations`, or without animations, as devops proposes;
     - offline, with weights and data mounted, non-root, and the same `.dockerignore`;
     - instead of the CUDA guard, a check that `torch.version.cuda` is set.
   - On the server, running it needs the NVIDIA driver plus the NVIDIA Container Toolkit (`docker run --gpus all …`). devops documents this in docs/build/docker.md.
   - The base image's CUDA version must fit the server's driver (Q1).
   - The image can be built without a GPU, but it can only be run on the server.
8. **No method change.** The scoring method (0001, 0002, 0004) is unchanged: same model, same pinned revisions, same thresholds ε = 0.02 and ε_dec = 0.5. 0009 only changes where the forward passes run.
9. **Server smoke check, required before the first real GPU run.** This checks that the model runs on CUDA. It does not compare scores with the MPS runs; that comparison stays dropped (decision 4).
   - **Install path:**
     1. `uv sync --frozen --extra cuda`
     2. `MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model` must pass with 0 failed.
     3. A 5-clip smoke run as in the README Running section. Its `run_manifest.json` must record:
        - `device` = `cuda`, or `cuda:N`;
        - the CUDA version and GPU name;
        - TF32 off.
   - **CUDA image path:** the same two checks inside the container with `docker run --gpus all …`. The models and data are mounted; devops gives the exact command in docker.md.
   - **Who runs it:** the user runs it on the server. The Mac and CI have no NVIDIA GPU, so this is the only real test of the GPU path.
   - **Where the result goes:** pasted back to research-lead and recorded in pipeline-state. A failure stops GPU use until the user decides what to do.
   - **The Mac suite** covers the rest with fakes and static checks: device choice, the TF32 flags, the provenance fields, the lock structure, and the CUDA image showing `torch.version.cuda` without a GPU.
   - **qa-reviewer** makes sure the `model` tests run on the device that `MASKED_ASR_DEVICE` selects and skip cleanly when CUDA is requested but missing.

## Clarifications after qa Phase A (`qa-reviewer/phase-a-0009-cuda` @ f87e0d6)
These are lead decisions within the accepted text. The user can overrule any of them.
1. **A smoke check that skips is a failure (decision 9).** "0 failed" alone could pass even if every `model` item skipped because the server's torch has no CUDA. The server smoke check therefore requires **0 failed AND 0 skipped**. The commands use `-rs`, and the docs give the expected counts. Inside the test suite, a missing CUDA still skips with its clear reason.
2. **Device API (decision 2):** adopted as qa proposed.
   - An empty `MASKED_ASR_DEVICE` counts as unset.
   - Values are matched exactly: `cuda`, `cuda:N`, `mps` or `cpu`. Any other spelling, such as `CUDA` or `" cuda"`, raises `ValueError`.
   - The device is checked before any model file is read.
   - An invalid value raises `ValueError`; a requested device that is missing raises `RuntimeError`.
3. **Provenance (decision 5):** adopted.
   - The fields are `torch_version`, `cuda_version`, `gpu_name` and `tf32` {`cuda_matmul`, `cudnn`}.
   - `cuda_version` is torch's build CUDA (`torch.version.cuda`), not the driver version.
   - `gpu_name` is null for `mps` and `cpu`.
4. **The CUDA image layout stays flexible (decision 7).** devops-builder may use either `Dockerfile.cuda` or a stage in `Dockerfile`, as long as `runtime` stays the last stage. It may use a `-runtime-` or `-base-` CUDA image, but not `-devel`, and it may include animations or not. devops-builder proposes its choice when Q1 is answered, and records it in docker.md.
5. **One torch release on every device (PKG-06) is kept.** If the CUDA index that fits the server's driver has no build of torch 2.15.0 or torchaudio 2.11.1, devops-builder stops and the user decides. The tests check the result and not how it is built, so a second extra or group to satisfy uv's `conflicts` rule is acceptable.

6. **`cuda:N` (after the alignment-engineer build and qa Phase B):** N is plain ASCII digits with no leading zero, as `torch.device` requires. `cuda:01`, Thai or Arabic-Indic digits, and a trailing newline raise `ValueError`. The conftest gate in the tests uses the same pattern with fullmatch, so these values fail instead of skipping.
7. **README test totals:** devops-builder updates them once, at the end of its step 5, using qa's numbers.

## Questions for the user (at the gate)
1. Server facts: what do `nvidia-smi` and `uname -m` show (driver version, CUDA version, GPU count, x86_64 or aarch64)?
2. Install style: (a) opt-in `cuda` extra (Recommended), or (b) CUDA as the Linux default.
3. Numerics: exact fp32 with TF32 off (Recommended), or allow TF32 for speed.
4. Equivalence check: run it on the server before any GPU result is used (Recommended)?
5. Docker on the GPU: not now (Recommended), or include a CUDA image.

## Order of work, after approval
1. qa-reviewer Phase A writes tests:
   - device selection and errors, with CUDA mocked or skipped;
   - the TF32 flags;
   - the provenance fields;
   - the pyproject/lock structure;
   - static checks for the CUDA Dockerfile target.

   (Draft v1 also had a `model`-marked equivalence test; the user dropped it.)
2. devops-builder makes the pyproject/`uv.lock` change (decision 1). The Mac and the Docker image must be unchanged: the suite stays 982 / 29 / 0, and the lock diff touches only the torch sources.
3. alignment-engineer makes the change in `align/` and in the run manifest (decisions 2, 3, 5).
4. After each build: qa Phase B, then the user merges.
5. devops-builder builds the CUDA Docker image (decision 7). The image is built on a machine with Docker; a GPU run is possible only on the server.
6. On the server, the user installs with `uv sync --frozen --extra cuda` or runs the CUDA image, then runs the smoke check (decision 9) before the first real GPU run. The model files must be there; see the manual download steps. No equivalence check is run (decision 4).
