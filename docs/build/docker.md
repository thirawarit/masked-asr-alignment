# Docker image

- Owner: devops-builder
- Decision: 0005 §5 (side task)
- Files: `Dockerfile`, `.dockerignore`, this page. Plus the `[tool.uv.sources]` entry in `pyproject.toml` and `uv.lock`, for the CPU-only torch on Linux.

## Status

- **Not built yet.** The Docker CLI (29.8.0) is installed on the dev machine, but the daemon was not running. So the image size and the test counts in the container are not measured. The numbers below marked `[ASSUMPTION]` are estimates. The verification build waits until Docker Desktop is started.
- Checked without building:
  - **CPU-only torch on Linux.** The lock now resolves Linux `torch` to `2.15.0+cpu` and `torchaudio` to `2.11.1+cpu`, from the PyTorch CPU index. All 18 CUDA packages (`cuda-*`, `nvidia-*`) and `triton` are gone. No other package changed. The macOS entries are unchanged, down to the wheel hashes.
  - **The Mac still uses MPS.** After `uv sync --frozen`: torch 2.15.0, `torch.backends.mps.is_available()` is `True`.
  - **Suite on the Mac:**
    - Model gate off: **684 passed, 19 skipped**.
    - With `MASKED_ASR_RUN_MODEL=1` and the main checkout's data and models: **703 passed**.
    - Model gate off, with `MASKED_ASR_DATA_DIR` and `MASKED_ASR_MODELS_DIR` pointing at folders that do not exist (what the container sees with no mounts): **665 passed, 38 skipped**. The container should give the same `[ASSUMPTION]`.
  - **`.dockerignore`.** Its rules were checked with a script that mimics Docker's pattern matching:
    - Sent to the build: every tracked file under `src/` (including `src/masked_asr_alignment/data/`), `tests/` and `animations/`, plus `pyproject.toml`, `uv.lock`, `.python-version` and `README.md`.
    - Excluded: `models/`, `data/`, `media/`, `.venv/`, `.claude/` (and every worktree in it), `.git`, `logs/`, `user_files/`, `external_files/`, credential and token files, caches, and weight, audio, video and dataset files anywhere.
  - **uv settings.** `uv run --frozen` works with `UV_NO_SYNC=1`, `UV_OFFLINE=1` and `UV_FROZEN=1` set (checked with uv 0.7.8).

## What is in the image, and what is not

| In the image | Not in the image (mounted or passed at run time) |
|---|---|
| Python 3.13 (`python:3.13-slim-trixie`), uv 0.7.8 | model weights, mounted at `/models` |
| the locked environment in `/opt/venv` (`uv sync --frozen`, dev group included for pytest), with the **CPU-only** torch | data, manifests and recorded runs, mounted at `/data` |
| `src/`, `tests/`, `pyproject.toml`, `uv.lock`, `.python-version` in `/app` | run outputs, at `/runs` |
| cairo, pango, ffmpeg, fontconfig, Thai fonts (`fonts-thai-tlwg`), DejaVu | the scenes (`animations/`), the extracted animation data and the rendered output, at `/app/animations` and `/media` |
| a non-root user `app` (uid 1000) | any credential (none is needed for offline runs; use `--env-file` if one ever is) |

- **Two stages.**
  - The **builder** has `build-essential`, `pkg-config`, `libcairo2-dev` and `libpango1.0-dev`. It needs them because `pycairo` and `manimpango` are source-only in `uv.lock` (`docs/manim-setup.md`). On linux/arm64, `moderngl` and `glcontext` are source-only as well.
  - The **runtime** gets only the shared libraries and the finished venv.
- **Set in the image:**
  - `MASKED_ASR_MODELS_DIR=/models`, `MASKED_ASR_DATA_DIR=/data`
  - `MASKED_ASR_ANIM_DATA=/media/animation_data`: where the scenes read the extracted JSON. This is the animator's variable (`animations/clips.py`).
  - `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_XET=1`, `TRANSFORMERS_OFFLINE=1`
  - `UV_OFFLINE=1`, `UV_NO_SYNC=1`, `UV_FROZEN=1`: `uv run` never syncs or touches the network.
  - `NUMBA_CACHE_DIR=/tmp/numba-cache`: librosa's numba cache needs a writable folder, because the venv belongs to root.
  - `PYTEST_ADDOPTS=-p no:cacheprovider`: `/app` is read-only for `app`.
- **`/models` and `/data` are not created in the image.** If nothing is mounted they do not exist, so the `model` and `data` tests skip instead of failing on an empty folder. Code that needs them stops with a clear `FileNotFoundError: MASKED_ASR_DATA_DIR does not exist: /data`.
- **A check at the end of the build** imports `cairo`, `manimpango`, `manim`, `torch`, `torchaudio`, `transformers`, `soundfile`, `librosa` and the project, as the `app` user. It also:
  - asserts that `torch` is the CPU-only build (`torch.version.cuda is None`);
  - requires `ffmpeg` and a font that covers Thai;
  - checks that `/models` and `/data` are absent.

  A missing library fails the build, not a later run.
- **No LaTeX, and none is needed.**
  - No scene uses `MathTex` or `Tex`. The one indirect use was the numeric labels of `NumberLine(include_numbers=True)`, which Manim draws with LaTeX. manim-animator is switching those labels to `Text` (qa N5, fix a).
  - The image stays LaTeX-free. A scene that adds `MathTex`, `Tex` or LaTeX-drawn number labels will fail in the container.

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
  - Python wheels from `uv.lock`: **about 0.51 GB compressed for linux/arm64** (about 0.57 GB for linux/amd64), down from 3.52 GB (3.35 GB) with the CUDA build. Of this, `torch 2.15.0+cpu` is 171 MB on arm64 and 210 MB on amd64. Those sizes are from the index's Content-Length headers, because the CPU index gives no size in the lock. The other wheels are summed from `uv.lock`.
  - `hatchling`, to build the project.
- **Expected image size: about 2–3 GB `[ASSUMPTION]`**, down from 7–9 GB with CUDA.
  - The venv: about 1.5–2 GB unpacked.
  - ffmpeg and the cairo/pango libraries: a few hundred MB.
  - The base image: about 130 MB.
  - Check it after a build with `docker image ls masked-asr-alignment:dev`.
- **Docker Desktop resources.** Compiling `pycairo` and the others needs little. Running the model needs at least **8 GB** of VM memory: fp32 weights are about 3 GB, and the pipeline peaked at about 4.4–5.1 GB on MPS. Give the VM as many CPUs as you can.
- **Never push this image to a registry.**

## Run the test suite (model gate off)

```sh
docker run --rm --network none masked-asr-alignment:dev uv run --frozen pytest -q
```

- `MASKED_ASR_RUN_MODEL` is not set, so the `model` tests skip (0002 cl. 11).
- Nothing is mounted, so the `data` and `synthetic` tests skip too.
- `--network none` proves the suite runs offline. `tests/conftest.py` blocks sockets anyway.
- Expected: `665 passed, 38 skipped` `[ASSUMPTION]`. This is the Mac run under the same conditions. The container has not been run yet.

To include the data tests, mount the data read-only. On the Mac this gives `684 passed, 19 skipped`:

```sh
docker run --rm --network none \
  -v <main>/data:/data:ro \
  masked-asr-alignment:dev uv run --frozen pytest -q
```

With the model as well. This loads about 3 GB and runs on the CPU, so it is slow. On the Mac (MPS) this gives `703 passed`:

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

## Render the method animations

**Extraction runs on the host, rendering in the container.** The scenes live in `animations/` (manim-animator, `animations/README.md`).

**Step 1: extract on the host, on MPS.** `animations/extract_alignment.py` loads model A, recomputes the frame-level paths for the chosen clips, and checks them against the recorded run's `scores.jsonl` before it writes anything. The recorded runs were made on MPS, and the check expects bit-identical values. So extract on the Mac, not in the container: a CPU run in the container could differ in the last bits and fail the check (see "MPS and CPU"). From the repo root:

```sh
MASKED_ASR_DATA_DIR=<main>/data MASKED_ASR_MODELS_DIR=<main>/models \
  MASKED_ASR_ANIM_DATA=<main>/media/animation_data \
  uv run --frozen python animations/extract_alignment.py
```

- This writes one JSON per clip to `<main>/media/animation_data/`, which is git-ignored.
- Without `MASKED_ASR_ANIM_DATA`, the script writes to `<repo>/media/animation_data/` of the checkout it runs from. Setting the variable puts the files where the container step will look.

**Step 2: render in the container.** The scenes read the extracted JSON and need no model:

```sh
docker run --rm --network none \
  -v <repo>/animations:/app/animations:ro \
  -v <main>/data:/data:ro \
  -v <main>/media:/media \
  masked-asr-alignment:dev \
  manim render -ql --media_dir /media animations/alignment_path.py AlignmentPathDigitYear AlignmentPathCardinalYear
```

- `<repo>` is the checkout that holds `animations/`: the main checkout once the animator's branch is merged, or its worktree before that.
- **The scene files are mounted at `/app/animations`.** They import their sibling modules (`clips`, `style`, `scene_data`, `trellis`) and `masked_asr_alignment.eval.metrics`, which the image already has. Mounting them means a scene change needs no rebuild.
- **The extracted JSON comes in through `/media`.** The image sets `MASKED_ASR_ANIM_DATA=/media/animation_data`, so the scenes read it from there.
- **Rendered videos** go to `<main>/media/videos/<file>/480p15/<Scene>.mp4`. `/app` is read-only, so always pass `--media_dir /media`.
- **`/data:ro` is optional.** The scenes use it only to check that the run's `scores.jsonl` still has the sha256 recorded at extraction (from `/data/runs/<run-id>/`). Without it, they use the records copied into the JSON, and say so in the footer.
- **The other scenes** render the same way: `animations/span_mask.py SpanMaskWindow`, and `animations/comparison.py CandidateComparison DigitLeakDecoder`. Use `-qh` for 1080p, and `-s` for a still of the last frame.
- **Fonts differ from the Mac.**
  - `animations/style.py` picks the first of Sukhumvit Set, Thonburi, Noto Sans Thai or Tahoma that is installed. None of them is in the image, so Thai text falls back through fontconfig to the TLWG fonts (Garuda, Loma, Norasi, and others).
  - The text still shapes correctly, but the glyphs look different from a Mac render.
  - The monospace font resolves to DejaVu Sans Mono, which is in the image.
  - List the Thai fonts with `docker run --rm masked-asr-alignment:dev fc-list :lang=th family`.
- `pydub` prints `SyntaxWarning: invalid escape sequence` on Python 3.13. It is harmless (`docs/manim-setup.md`).

## MPS and CPU

- **MPS is not available inside a Linux container.**
  - Docker on Apple Silicon runs a Linux VM, and Metal is not passed through. `torch.backends.mps.is_available()` is `False`, so `align/model.py::device()` returns `"cpu"`, and the whole model runs on the CPU in fp32.
  - The CTC forced alignment ran on the CPU already.
- **No CUDA either.** `device()` picks only MPS or the CPU, and the Linux lock now installs the CPU-only torch. A GPU passed in with `--gpus all` is not used.
- **Expected slowdown: about 3–10× per clip compared with MPS `[ASSUMPTION]`.**
  - Not measured.
  - Reference figures on MPS, from the runtime rows of `docs/reports/2026-11-26-fleurs-run.md`: TVSpeech gate run 265 s of driver time (198 aligned clips, mean 1.27 s per clip); FLEURS 340 s (264 aligned clips, mean 1.27 s per clip).
  - At 3–10×, that would be roughly 15–45 min for TVSpeech and 20–60 min for FLEURS on a Docker Desktop VM given all CPU cores.
  - The basis for the estimate: the Whisper-medium encoder runs over one padded 30 s window per clip in fp32, and on CPU cores it takes seconds rather than a fraction of a second. The decoder passes add less.
  - Measure on the first real container run, and replace this estimate.
- **Results may differ slightly.**
  - CPU and MPS fp32 kernels round differently, and the Linux CPU torch build is a different binary from the macOS one. Scores can differ in the last digits, and a span whose margin is very close to ε or ε_dec could change sides.
  - A container run is a separate run. It is not evidence that a recorded MPS run reproduces.
  - Report it with its own run id. Use the TVSpeech prior check (0004) before reading any FLEURS figure from it.

## Keeping secrets and data out

- **The `Dockerfile` copies only an allowlist:** `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, `src/` and `tests/`. `.dockerignore` is a second layer, so excluded files never reach the daemon:
  - **Folders:** `models/`, `data/` and `media/` at the root; `.venv/`, `.claude/`, `.git`, `logs/`, `user_files/` and `external_files/`.
  - **Credentials:** every credential pattern in `.gitignore`, and common token files.
  - **Caches.**
  - **File types anywhere** (qa N6), in case one lands outside those folders: weights (`*.safetensors`, `*.bin`, `*.pt`, `*.pth`, `*.ckpt`, `*.onnx`, `*.gguf`, `*.npy`, `*.npz`), audio and video (`*.wav`, `*.flac`, `*.mp3`, `*.ogg`, `*.opus`, `*.m4a`, `*.mp4`, `*.mov`, `*.webm`), and datasets and archives (`*.parquet`, `*.arrow`, `*.tar`, `*.tar.gz`, `*.tgz`, `*.zip`). No tracked file has these types, and nothing the build copies does either.
  - **Root-only rules.** The `data/`, `models/` and `media/` rules match only at the root. A `**/data/` rule would also drop `src/masked_asr_alignment/data/`.
- **No `ARG` or `ENV` holds a secret.** If one is ever needed at run time, pass it with `--env-file <file>`, and keep that file out of git and out of the build context (`.env*` is ignored by both).
- **To check an image:**
  - `docker history --no-trunc masked-asr-alignment:dev` lists every layer command.
  - `docker run --rm masked-asr-alignment:dev sh -c 'test ! -e /models && test ! -e /data && echo clean'` confirms nothing is under the mount points.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `pycairo` or `manimpango` fails to build | The builder stage is missing `pkg-config` or the cairo/pango `-dev` packages. They are in the `Dockerfile`, so check that the apt step ran. |
| The build stops at `expected the CPU-only torch build on Linux` | `uv.lock` no longer resolves Linux torch from the CPU index. Check `[tool.uv.sources]` in `pyproject.toml`, then re-lock. |
| `FileNotFoundError: MASKED_ASR_MODELS_DIR does not exist: /models` | `-v <main>/models:/models:ro` is missing. |
| `no download record for ...; cannot verify revision` | The mounted folder is not the original `models/` from the main checkout. The `.cache/huggingface/download/*.metadata` files are missing. |
| A scene cannot find its extracted JSON | Step 1 wrote it to a different `media/animation_data/`. Re-run the extraction with `MASKED_ASR_ANIM_DATA=<main>/media/animation_data`, or mount the folder that holds it at `/media/animation_data`. |
| `Permission denied` under `/runs` or `/media` | On a Linux host, use `--user "$(id -u):$(id -g)"` or the `APP_UID` and `APP_GID` build arguments. |
| The process is killed while the model loads | The Docker Desktop VM has too little memory. Give it at least 8 GB. |
| Thai text renders as boxes | No installed font covers Thai. `fc-list :lang=th family` should list the TLWG fonts. |

## Open questions

1. **Base image pinning.** The base images are pinned by tag, not by digest. Pinning by digest (`@sha256:...`) makes builds repeatable. The digests can be recorded at the verification build.

Closed:
- CPU-only torch on Linux: done (`[tool.uv.sources]`, re-locked).
- LaTeX: not needed (qa N5, see "What is in the image").
