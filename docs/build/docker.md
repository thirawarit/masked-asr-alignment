# Docker image

- Owner: devops-builder
- Decision: 0005 §5 (side task)
- Files: `Dockerfile`, `.dockerignore`, this page

## Status

- **Not built yet.** The Docker CLI (29.8.0) is installed on the dev machine, but the daemon was not running when the files were written. So the image size and the test counts in the container are not measured. The numbers below marked `[ASSUMPTION]` are estimates.
- Checked without building:
  - **Tests.** The test suite was run on the host the way the container sees it: model gate off, and `MASKED_ASR_DATA_DIR` and `MASKED_ASR_MODELS_DIR` pointing at folders that do not exist. Result: **665 passed, 38 skipped, 0 failed**. The container should give the same counts `[ASSUMPTION]`.
  - **`.dockerignore`.** Its rules were checked with a script that mimics Docker's pattern matching. The source tree (including `src/masked_asr_alignment/data/`), `tests/`, `pyproject.toml`, `uv.lock`, `.python-version` and `README.md` are sent to the build. `models/`, `data/`, `media/`, `.venv/`, `.claude/` (and every worktree in it), `.git`, `logs/`, `user_files/`, `external_files/`, credential and token files, and caches are all excluded.
  - **uv settings.** `uv run --frozen` was checked against uv 0.7.8 with `UV_NO_SYNC=1`, `UV_OFFLINE=1` and `UV_FROZEN=1` set: they work together.

## What is in the image, and what is not

| In the image | Not in the image (mounted or passed at run time) |
|---|---|
| Python 3.13 (`python:3.13-slim-trixie`), uv 0.7.8 | model weights, mounted at `/models` |
| the locked environment in `/opt/venv` (`uv sync --frozen`, dev group included for pytest) | data and manifests, mounted at `/data` |
| `src/`, `tests/`, `pyproject.toml`, `uv.lock`, `.python-version` in `/app` | run outputs, at `/runs` |
| cairo, pango, ffmpeg, fontconfig, Thai fonts (`fonts-thai-tlwg`), DejaVu | rendered Manim output, at `/media` |
| a non-root user `app` (uid 1000) | any credential (none is needed for offline runs; use `--env-file` if one ever is) |

- **Two stages.**
  - The **builder** has `build-essential`, `pkg-config`, `libcairo2-dev` and `libpango1.0-dev`. It needs them because `pycairo` and `manimpango` are source-only in `uv.lock` (`docs/manim-setup.md`). On linux/arm64, `moderngl` and `glcontext` are source-only as well.
  - The **runtime** gets only the shared libraries and the finished venv.
- **Set in the image:**
  - `MASKED_ASR_MODELS_DIR=/models`, `MASKED_ASR_DATA_DIR=/data`
  - `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_XET=1`, `TRANSFORMERS_OFFLINE=1`
  - `UV_OFFLINE=1`, `UV_NO_SYNC=1`, `UV_FROZEN=1`: `uv run` never syncs or touches the network.
  - `NUMBA_CACHE_DIR=/tmp/numba-cache`: librosa's numba cache needs a writable folder, because the venv belongs to root.
  - `PYTEST_ADDOPTS=-p no:cacheprovider`: `/app` is read-only for `app`.
- **`/models` and `/data` are not created in the image.** If nothing is mounted they do not exist, so the `model` and `data` tests skip instead of failing on an empty folder. Code that needs them stops with a clear `FileNotFoundError: MASKED_ASR_DATA_DIR does not exist: /data`.
- **A check at the end of the build** imports `cairo`, `manimpango`, `manim`, `torch`, `torchaudio`, `transformers`, `soundfile`, `librosa` and the project, as the `app` user. It also requires `ffmpeg` and a font that covers Thai, and checks that `/models` and `/data` are absent. A missing library fails the build, not a later run.
- **LaTeX is not installed.** Manim's `Text` works, including Thai through Pango. `MathTex` and `Tex` do not. See the open questions.

## Build

Run this from the root of the main checkout, or from a worktree root:

```sh
docker build -t masked-asr-alignment:dev .
```

- BuildKit is required (`RUN --mount=type=cache`). It is the default in current Docker Desktop.
- Docker builds for the host's architecture: linux/arm64 on Apple Silicon. Do not force `--platform linux/amd64` on a Mac. Under emulation the build and the model run very slowly.
- **Build arguments:**
  - `PYTHON_VERSION` (default `3.13`)
  - `DEBIAN_RELEASE` (default `trixie`)
  - `UV_VERSION` (default `0.7.8`, the uv that wrote `uv.lock`)
  - `APP_UID` and `APP_GID` (default `1000`)
- **What the build downloads.** This is the only time anything is downloaded, and no model or dataset is among it:
  - base images: `python:3.13-slim-trixie` (about 45 MB compressed, about 130 MB unpacked) and `ghcr.io/astral-sh/uv:0.7.8` (about 20 MB) `[ASSUMPTION]`;
  - Debian packages for the two stages: a few hundred MB;
  - Python wheels from `uv.lock`: **3.52 GB compressed for linux/arm64** (3.35 GB for linux/amd64). This is summed from the wheel sizes in `uv.lock`. **2.70 GB of it is CUDA** (`nvidia-*`, `cuda-*`, `triton`). The lock resolves `torch` 2.15.0 on Linux to the CUDA build.
  - `hatchling`, to build the project.
- **Expected image size: about 7–9 GB `[ASSUMPTION]`**, mostly the unpacked CUDA libraries. Check it after a build with `docker image ls masked-asr-alignment:dev`.
- **Docker Desktop resources.** Compiling `pycairo` and the others needs little. Running the model needs at least **8 GB** of VM memory: fp32 weights are about 3 GB, and the pipeline peaked at about 4.4–5.1 GB on MPS. Give the VM as many CPUs as you can.
- **Never push this image to a registry.**

## Run the test suite (model gate off)

```sh
docker run --rm --network none masked-asr-alignment:dev uv run --frozen pytest -q
```

- `MASKED_ASR_RUN_MODEL` is not set, so the `model` tests skip (0002 cl. 11).
- Nothing is mounted, so the `data` and `synthetic` tests skip too.
- `--network none` proves the suite runs offline. `tests/conftest.py` blocks sockets anyway.
- Expected: `665 passed, 38 skipped` `[ASSUMPTION]`. This is the host run under the same conditions. The container has not been run yet.

To include the data tests, mount the data read-only:

```sh
docker run --rm --network none \
  -v <main>/data:/data:ro \
  masked-asr-alignment:dev uv run --frozen pytest -q
```

With the model as well. This loads about 3 GB, runs on the CPU and is slow:

```sh
docker run --rm --network none \
  -e MASKED_ASR_RUN_MODEL=1 \
  -v <main>/models:/models:ro \
  -v <main>/data:/data:ro \
  masked-asr-alignment:dev uv run --frozen pytest -q
```

`<main>` is the absolute path of the main checkout. `models/` and `data/` live only there (0000, "Conditions on the downloads").

## Run an evaluation on a manifest

```sh
docker run --rm --network none \
  -v <main>/models:/models:ro \
  -v <main>/data:/data:ro \
  -v <main>/data/runs:/runs \
  masked-asr-alignment:dev \
  python -m masked_asr_alignment.eval.run \
    --manifest /data/interim/manifests/tvspeech.jsonl \
    --out /runs/<YYYYMMDD>-tvspeech-full-<commit>-docker-cpu
```

- **Mounts:**
  - Models and data are read-only. The model loader checks the pinned revisions from `models/<repo>/.cache/huggingface/download/*.metadata`, which come in with the `/models` mount.
  - Manifests store audio paths relative to the data root, so `MASKED_ASR_DATA_DIR=/data` is enough.
  - Only `/runs` is writable. The driver writes to `--out` only, and refuses an `--out` that already holds a run, unless you pass `--overwrite`.
  - Building manifests from raw data writes under `data/`. That step is not meant to run against this read-only mount.
- **Smoke test first:** add `--limit 5`, or `--clip-id <id>` (repeatable).
- **FLEURS with the prior check against a TVSpeech run** (0004). The TVSpeech summary is read through the read-only `/data` mount:

  ```sh
  ... python -m masked_asr_alignment.eval.run \
    --manifest /data/interim/manifests/fleurs_th_th.jsonl \
    --out /runs/<YYYYMMDD>-fleurs-full-<commit>-docker-cpu \
    --prior-check-summary /data/runs/<tvspeech-run-id>/summary.json
  ```

- **Name container runs with a `-docker-cpu` suffix.** They run on the CPU, so they are new runs, not re-runs of the recorded MPS runs (see "MPS and CPU" below).
- **File ownership.** With Docker Desktop on macOS, files written to `/runs` show up owned by your host user. On a Linux host, the container user (uid 1000) must be able to write the host folder. Either add `--user "$(id -u):$(id -g)"`, or build with `--build-arg APP_UID=$(id -u) --build-arg APP_GID=$(id -g)`.

## Render a Manim scene

```sh
docker run --rm --network none \
  -v <scenes-dir>:/scenes:ro \
  -v <main>/data:/data:ro \
  -v <main>/media:/media \
  masked-asr-alignment:dev \
  manim render -ql --media_dir /media /scenes/<scene_file>.py <SceneName>
```

- `<scenes-dir>` is wherever manim-animator puts its scene files. That is not decided here `[ASSUMPTION]`. Scenes are not baked into the image. Mounting them means a change to a scene needs no rebuild.
- The scenes use real clips and run files read-only (0005 §5), hence `/data:ro`. If a scene loads the model, also mount `/models:ro`.
- The output goes to the git-ignored `media/` of the main checkout. `/app` is read-only, so always pass `--media_dir /media`.
- **Fonts differ from macOS.**
  - The container has the TLWG Thai fonts (Garuda, Loma, Norasi, and others) and DejaVu.
  - A font name that exists only on macOS falls back through fontconfig. The text still shapes correctly, but the glyphs look different. For identical output on both, name a TLWG font in the scene, or install the same font on both.
  - List the Thai fonts with `docker run --rm masked-asr-alignment:dev fc-list :lang=th family`.
- `MathTex` and `Tex` fail without LaTeX (see "What is in the image").
- `pydub` prints `SyntaxWarning: invalid escape sequence` on Python 3.13. It is harmless (`docs/manim-setup.md`).

## MPS and CPU

- **MPS is not available inside a Linux container.**
  - Docker on Apple Silicon runs a Linux VM, and Metal is not passed through. `torch.backends.mps.is_available()` is `False`, so `align/model.py::device()` returns `"cpu"`, and the whole model runs on the CPU in fp32.
  - The CTC forced alignment ran on the CPU already.
- **CUDA is not used either.** `device()` picks only MPS or the CPU. Even on a Linux host with an NVIDIA GPU and `--gpus all`, the model runs on the CPU. The CUDA libraries in the image come from the lock, and the code does not use them.
- **Expected slowdown: about 3–10× per clip compared with MPS `[ASSUMPTION]`.**
  - Not measured.
  - Reference figures on MPS, from the runtime rows of `docs/reports/2026-11-26-fleurs-run.md`: TVSpeech gate run 265 s of driver time (198 aligned clips, mean 1.27 s per clip); FLEURS 340 s (264 aligned clips, mean 1.27 s per clip).
  - At 3–10×, that would be roughly 15–45 min for TVSpeech and 20–60 min for FLEURS on a Docker Desktop VM given all CPU cores.
  - The basis for the estimate: the Whisper-medium encoder runs over one padded 30 s window per clip in fp32, and on CPU cores it takes seconds rather than a fraction of a second. The decoder passes add less.
  - Measure on the first real container run, and replace this estimate.
- **Results may differ slightly.**
  - CPU and MPS fp32 kernels round differently. Scores can differ in the last digits, and a span whose margin is very close to ε or ε_dec could change sides.
  - A container run is a separate run. It is not evidence that a recorded MPS run reproduces.
  - Report it with its own run id. Use the TVSpeech prior check (0004) before reading any FLEURS figure from it.

## Keeping secrets and data out

- **The `Dockerfile` copies only an allowlist:** `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, `src/` and `tests/`. `.dockerignore` is a second layer. It keeps everything else listed above out of the build context, so it never reaches the daemon. Its data, models and media rules match only at the root. A `**/data/` rule would also drop `src/masked_asr_alignment/data/`.
- **No `ARG` or `ENV` holds a secret.** If one is ever needed at run time, pass it with `--env-file <file>`, and keep that file out of git and out of the build context (`.env*` is ignored by both).
- **To check an image:**
  - `docker history --no-trunc masked-asr-alignment:dev` lists every layer command.
  - `docker run --rm masked-asr-alignment:dev sh -c 'test ! -e /models && test ! -e /data && echo clean'` confirms nothing is under the mount points.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `pycairo` or `manimpango` fails to build | The builder stage is missing `pkg-config` or the cairo/pango `-dev` packages. They are in the `Dockerfile`, so check that the apt step ran. |
| `FileNotFoundError: MASKED_ASR_MODELS_DIR does not exist: /models` | `-v <main>/models:/models:ro` is missing. |
| `no download record for ...; cannot verify revision` | The mounted folder is not the original `models/` from the main checkout. The `.cache/huggingface/download/*.metadata` files are missing. |
| `Permission denied` under `/runs` or `/media` | On a Linux host, use `--user "$(id -u):$(id -g)"` or the `APP_UID` and `APP_GID` build arguments. |
| The process is killed while the model loads | The Docker Desktop VM has too little memory. Give it at least 8 GB. |
| Thai text renders as boxes | The scene names a font that is missing and no fallback covers Thai. Use a TLWG font name (see "Render a Manim scene"). |

## Open questions

1. **CPU-only torch on Linux.** About 2.7 GB of compressed CUDA wheels ship in an image that only ever uses the CPU. Locking Linux `torch` to the PyTorch CPU index (a `[tool.uv.sources]` marker for `sys_platform == 'linux'`) would probably cut the image by several GB. It changes `pyproject.toml` and `uv.lock`, so it is a dependency change for research-lead.
2. **LaTeX for Manim.** Do the scenes need `MathTex` or `Tex`? A TeX Live subset adds roughly 0.5–1 GB `[ASSUMPTION]`. It could go in a separate build target, so the default image stays as it is.
3. **Base image pinning.** The base images are pinned by tag, not by digest. Pinning by digest (`@sha256:...`) makes builds repeatable, but the digests have to be recorded after the first pull.
