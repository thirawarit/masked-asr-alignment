# Docker image

- Owner: devops-builder
- Decision: 0005 §5 (side task) and §7 (verification build, CPU-only torch on Linux)
- Files: `Dockerfile`, `.dockerignore`, this page. Plus, in `pyproject.toml` and `uv.lock`: the `[tool.uv.sources]` entry for the CPU-only torch on Linux, the optional `animations` extra that holds Manim (see "Manim is an optional extra"), and the `sentencepiece` and `pyyaml` dependencies (see "sentencepiece (0010)" and "pyyaml (0010)").

## Status

**Built and verified on 2026-12-02**, from main at `27b5dfa`, on the dev machine:
- Docker Desktop 29.8.0, linux/arm64, VM with 14 CPUs and 7.75 GiB of memory.
- BuildKit build with an empty cache.

| Check | Result |
|---|---|
| Build | passed, **131 s** wall time from an empty cache (builder apt 42.5 s and runtime apt 49.4 s, in parallel; first `uv sync` 58 s, with the five source builds `srt`, `glcontext`, `moderngl`, `pycairo` and `manimpango` done within its first 24 s, alongside the downloads) |
| Image | `masked-asr-alignment:dev`, image ID `sha256:e9b2268ad4a0…`, **2.64 GB** (2,638,077,020 bytes), linux/arm64 |
| Base images | resolved digests in "Base images" below, and the `Dockerfile` is pinned to them |
| Rebuild after pinning | same image ID `sha256:e9b2268ad4a0…`, every step `CACHED`, no layer downloaded, 5.7 s; CUDA guard passed again |
| CUDA guard (build and `docker run`) | `torch 2.15.0+cpu`, `torchaudio 2.11.1+cpu`; `torch.version.cuda` is `None`; `torch.cuda.is_available()` and `torch.backends.mps.is_available()` are `False`; no `nvidia-*`, `cuda-*` or `triton` among the 96 installed distributions; `align.model.device()` returns `"cpu"` |
| No LaTeX | `latex`, `pdflatex`, `xelatex`, `lualatex`, `dvisvgm` and `tex` are absent, and there is no `texmf`/`texlive` tree |
| Test suite | 0 failures in the container with the tests of `qa-reviewer/phase-b-verification-build` @ `9ff642c`; counts and history in "Run the test suite" |
| Manim render | `AlignmentPathDigitYear` at `-ql` in 7.8 s, offline, scene and data read-only, no `Tex/` cache written. With the scenes at `27b5dfa`, text was clipped on the right; fixed on `manim-animator/container-font` @ `ded0d28` (Waree, text fitted to the frame). See "Render the method animations" |

**Not rebuilt since `pyyaml` became a direct dependency (2026-12-10).** No package changed; the only `Dockerfile` change is `yaml` in the final import check. See "pyyaml (0010)".

**Not rebuilt since `sentencepiece` was added (2026-12-09).** The image picks it up from `uv.lock` with no `Dockerfile` change; see "sentencepiece (0010)".

**Not rebuilt since Manim became an optional extra (2026-12-08).** The `Dockerfile` now runs `uv sync --frozen --extra animations`, so the image should hold the same packages as above; that is checked statically and on the Mac, not by a build. See "Manim is an optional extra".

Checked on the host before the build (the Mac items were not re-run on 2026-12-02):
- **CPU-only torch on Linux.** The lock resolves Linux `torch` to `2.15.0+cpu` and `torchaudio` to `2.11.1+cpu`, from the PyTorch CPU index. The 18 CUDA packages (`cuda-*`, `nvidia-*`) and `triton` are not in the lock. The macOS entries are unchanged, down to the wheel hashes.
- **The Mac still uses MPS.** After `uv sync --frozen`: torch 2.15.0, `torch.backends.mps.is_available()` is `True`.
- **`.dockerignore`.** Its rules were checked with a script that mimics Docker's pattern matching, and `tests/test_docker_static.py` (DOCK-01 … DOCK-07) checks them in the suite:
  - Sent to the build: every tracked file under `src/` (including `src/masked_asr_alignment/data/`), `tests/` and `animations/`, plus `pyproject.toml`, `uv.lock`, `.python-version` and `README.md`.
  - Excluded: `models/`, `data/`, `media/`, `.venv/`, `.claude/` (and every worktree in it), `.git`, `logs/`, `user_files/`, `external_files/`, credential and token files, caches, and weight, audio, video and dataset files anywhere.
- **uv settings.** `uv run --frozen` works with `UV_NO_SYNC=1`, `UV_OFFLINE=1` and `UV_FROZEN=1` set, both on the host (uv 0.7.8) and in the container.

## What is in the image, and what is not

| In the image | Not in the image (mounted or passed at run time) |
|---|---|
| Python 3.13 (`python:3.13-slim-trixie`), uv 0.7.8 | model weights, mounted at `/models` |
| the locked environment in `/opt/venv` (`uv sync --frozen --extra animations`: Manim included, dev group included for pytest), with the **CPU-only** torch | data, manifests and recorded runs, mounted at `/data` |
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
- **A check at the end of the build** imports `cairo`, `manimpango`, `manim`, `torch`, `torchaudio`, `transformers`, `soundfile`, `librosa`, `sentencepiece`, `yaml` and the project, as the `app` user. It also:
  - asserts that `torch` is the CPU-only build (`torch.version.cuda is None`);
  - requires `ffmpeg` and a font that covers Thai;
  - checks that `/models` and `/data` are absent.

  A missing library fails the build, not a later run.
- **No LaTeX, and none is needed.**
  - No scene uses `MathTex` or `Tex`. The one indirect use was the numeric labels of `NumberLine(include_numbers=True)`, which Manim draws with LaTeX. manim-animator is switching those labels to `Text` (qa N5, fix a).
  - The image stays LaTeX-free. A scene that adds `MathTex`, `Tex` or LaTeX-drawn number labels will fail in the container.

## Manim is an optional extra

**Since 2026-12-08, `manim` is in `[project.optional-dependencies].animations`, not in `[project].dependencies`.** User's decision, 2026-12-08: "Make manim optional (Recommended)".

- **Why.** On a Linux server without the Pango headers, a plain `uv sync` stopped with `RequiredDependencyException: pangocairo >= 1.30.0 is required`. `manimpango` and `pycairo` (pulled in by `manim`) have no Linux wheel in `uv.lock` and build from source against the system Pango and Cairo. The scoring pipeline never imports them: nothing under `src/` imports `manim`, `manimpango` or `cairo`.
- **The two installs** (outside Docker):

  | Command | What it installs | System libraries needed |
  |---|---|---|
  | `uv sync --frozen` | the scoring pipeline: build manifests, score, re-summarize, export winners. 74 packages on macOS. | none |
  | `uv sync --frozen --extra animations` | the above plus Manim (`animations/`), and what the full test suite needs. 99 packages on macOS. | `pkg-config`, Cairo and Pango headers: Debian/Ubuntu `sudo apt install libpango1.0-dev libcairo2-dev pkg-config`; macOS `brew install pango cairo pkg-config`. Rendering also needs `ffmpeg` (`docs/manim-setup.md`). |

- **`pyproject.toml` and `uv.lock` are the only install source.** The unpinned `requirements.txt`, which listed `manim` as a plain requirement, was deleted (user's decision, 2026-12-08: "Delete it (Recommended)"). Install with `uv sync`, not `pip install -r`.
- **`uv sync` is exact.** A plain `uv sync` removes Manim from an environment that had it. `uv run` does not remove packages, so after `uv sync --frozen --extra animations`, `uv run --frozen …` keeps Manim (checked: `manim 0.22.1` still installed after a full `uv run --frozen pytest`).
- **The image installs the extra.** Both `uv sync` steps in the builder pass `--extra animations` (the second must as well, or it would uninstall Manim again). The system libraries, the runtime libraries and the final import check (`import cairo, manimpango, manim, …`) are unchanged.
- **`uv.lock` (uv 0.7.8).** Only the project's own entry changed: `manim` moved from `dependencies` to `[package.optional-dependencies] animations`, its `requires-dist` line gained `marker = "extra == 'animations'"`, and `provides-extras = ["animations"]` was added. No package was added, removed or moved to another version; torch stays `2.15.0+cpu` on Linux (CPU index) and `2.15.0` on macOS, with the same hashes.
- **Checked on 2026-12-08** (dev Mac, not in Docker: the Docker daemon was not running):
  - `uv sync --frozen --extra animations`, then `uv run --frozen pytest`: **982 passed, 29 skipped, 0 failed** (1011 items), the same counts as before the change.
  - `uv sync --frozen` into a scratch copy of the project (no extra): 74 packages; `manim`, `manimpango`, `pycairo`, `moderngl`, `glcontext` and `skia-pathops` absent; `manim`, `manimpango` and `cairo` not importable; all 35 modules of `masked_asr_alignment` import, and none of them pulls in the Manim stack; torch 2.15.0 with MPS available.
  - The same tests run in that environment: 971 passed, 35 skipped, **5 failed**. The 5 failures are ANIM-01 (`tests/test_animation_frame.py::test_anim01_text_inside_frame_default_font[*]`): its runner imports `manim` and the test does not skip without it. 5 more ANIM-02 cases (Verdana) skip, because without `manimpango` no font is reported installed, and RUND-09 skipped only because the scratch copy is not a git checkout. So run the full suite with the extra.
  - **Linux, from the lock** (not an install): `uv export --frozen --no-dev` without the extra lists 70 packages for Linux, none of the Manim stack, and every one has a cp313 manylinux wheel for both x86_64 and aarch64 in `uv.lock`. With the extra, the packages that build from source on Linux are `manimpango`, `pycairo` and `srt`, plus `glcontext` and `moderngl` on aarch64, the same as in "Build". So a Linux install without the extra builds nothing but the project itself.
  - **Not done:** the image was not rebuilt, and no install was tried in a `python:3.13-slim` container without Pango. Both need the Docker daemon (see "Build" and the commands below).

To check the Linux install without the extra in a clean container (no Pango, no compiler), from the repo root:

```sh
docker run --rm \
  -v "$PWD/pyproject.toml":/src/pyproject.toml:ro \
  -v "$PWD/uv.lock":/src/uv.lock:ro \
  -v "$PWD/.python-version":/src/.python-version:ro \
  -v "$PWD/README.md":/src/README.md:ro \
  -v "$PWD/src":/src/src:ro \
  python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 \
  sh -ec '
    pip install -q uv==0.7.8
    cp -r /src /tmp/p
    cd /tmp/p
    UV_PYTHON_DOWNLOADS=never uv sync --frozen --no-dev
    .venv/bin/python -c "import importlib.util as u, masked_asr_alignment.eval.run, masked_asr_alignment.eval.winners; assert u.find_spec(\"manim\") is None and u.find_spec(\"manimpango\") is None; print(\"ok: scoring imports, no manim\")"
  '
```

- The slim image has no compiler and no Pango, so this fails if anything outside the extra needs a source build.
- It downloads uv and the locked wheels, so it needs the network. Only the five mounted paths are visible to it; `models/` and `data/` are not mounted.

## sentencepiece (0010)

**Since 2026-12-09, `sentencepiece>=0.2.3` is in `[project].dependencies`.** User's decision, 0010 clarification 5: "Add sentencepiece (Recommended)". The edge model (`typhoon-asr-edge`) encodes candidates with its `tokenizer/tokenizer.model`.

- **`uv.lock` (uv 0.7.8):** the only changes are a new `sentencepiece 0.2.3` entry from PyPI, plus one line in each of the project's `dependencies` and `requires-dist`. Nothing was removed and no other package changed version or hash. `sentencepiece` has no dependencies of its own.
- **Wheels for Python 3.13, so there is no source build.** The lock has cp313 wheels for `macosx_11_0_arm64`, `manylinux_2_27`/`manylinux_2_28` `x86_64` and `manylinux_2_27`/`manylinux_2_28` `aarch64`. The Linux wheels need glibc 2.27 or later. Debian trixie, the image's base, has glibc 2.41.
- **One more package in each install:** a plain `uv sync --frozen` installs one more package than the counts in "Manim is an optional extra", and so does `uv sync --frozen --extra animations`. So does the image's first `uv sync`.
- **Docker:** both `uv sync --frozen` steps install `sentencepiece` from the lock, with no change to them. The build's final import check now includes `import sentencepiece`, so a missing package fails the build. The image was **not rebuilt**, because the Docker daemon was not running.

## pyyaml (0010)

**Since 2026-12-10, `pyyaml>=6.0.3` is in `[project].dependencies`.** User's decision, 0010 clarification 13 (c): "Yes, add it (Recommended)". The edge conversion command (`masked_asr_alignment.align.edge_convert`) imports `yaml`; before this, `pyyaml` was installed only because `transformers` (and `huggingface-hub`) depend on it.

- **`uv.lock` (uv 0.7.8, `uv lock --offline`):** the only changes are one line in each of the project's `dependencies` and `requires-dist`. `pyyaml` stays at **6.0.3**, the version already locked, with the same hashes. No package was added, removed or changed version.
- **Same installs as before:** `pyyaml` was already installed by every `uv sync`, so the package counts do not change.
- **Docker:** the `uv sync --frozen` steps are unchanged. The build's final import check now includes `import yaml`, so a missing package fails the build. The image was **not rebuilt**.

## Build

Run this from the root of the main checkout, or from a worktree root:

```sh
docker build -t masked-asr-alignment:dev .
```

- BuildKit is required (`RUN --mount=type=cache`). It is the default in current Docker Desktop.
- Docker builds for the host's architecture: linux/arm64 on Apple Silicon. Do not force `--platform linux/amd64` on a Mac. Under emulation the build and the model run very slowly.
- **Build arguments:** only `APP_UID` and `APP_GID` (default `1000`).
  - The Python, Debian and uv versions are no longer build arguments. They are fixed by the pinned `FROM` lines (see "Base images"). A pinned digest wins over its tag, so a version build argument could have changed the tag but not the image.
  - To change a version, follow "Updating the base images".
- **What the build downloads.** This is the only time anything is downloaded, and no model or dataset is among it:
  - base images: `python:3.13-slim-trixie` (43.3 MB compressed for linux/arm64, measured) and `ghcr.io/astral-sh/uv:0.7.8` (16.5 MB, measured); BuildKit also fetches the `docker/dockerfile:1.7` frontend (11.2 MB);
  - Debian packages for the two stages: a few hundred MB;
  - Python wheels from `uv.lock`: **about 0.51 GB compressed for linux/arm64** (about 0.57 GB for linux/amd64), down from 3.52 GB (3.35 GB) with the CUDA build. Of this, `torch 2.15.0+cpu` is 171 MB on arm64 and 210 MB on amd64. Those sizes are from the index's Content-Length headers, because the CPU index gives no size in the lock. The other wheels are summed from `uv.lock`. The first `uv sync` installs 95 packages, 5 of them built from source (`srt`, `glcontext`, `moderngl`, `pycairo`, `manimpango`).
  - `hatchling`, to build the project.
- **Image size: 2.64 GB** for linux/arm64 (measured 2026-12-02 at `27b5dfa`), down from an estimated 7–9 GB with CUDA. Check it after a build with `docker image ls masked-asr-alignment:dev`.
- **Build time: 131 s** from an empty cache on the dev machine (measured). A rebuild with nothing changed took **5.7 s**, with every step `CACHED` (measured, 2026-12-02).
- **A rebuild after a change to `src/` or `tests/` was not measured.**
  - It reruns the builder's `COPY src`/`COPY tests` and the last `uv sync`, and the runtime stage's `COPY --from=builder /opt/venv` and `/app`, the final check and the export.
  - The venv is most of the 2.64 GB, so the venv copy and the export dominate.
  - From the per-step times of the first build (`uv sync` 1.8 s, venv copy 4.8 s, final check 1.9 s, export 4.0 s), expect roughly 15 s on the dev machine `[ASSUMPTION]`.
- **Docker Desktop resources.** Compiling `pycairo` and the others needs little. The model-on suite ran in a VM with 7.75 GiB of memory without being killed; fp32 weights are about 3 GB, and the pipeline peaked at about 4.4–5.1 GB on MPS. For full evaluation runs, give the VM **8 GB** or more and as many CPUs as you can.
- **Never push this image to a registry.**

### Base images

The `FROM` lines name the base images by tag. The verification build on 2026-12-02 resolved them to these digests:

| Image (tag in the `Dockerfile`) | Digest resolved by BuildKit |
|---|---|
| `python:3.13-slim-trixie` (`docker.io/library/python`) | `sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7` |
| `ghcr.io/astral-sh/uv:0.7.8` | `sha256:0178a92d156b6f6dbe60e3b52b33b421021f46d634aa9f81f42b91445bb81cdf` |
| `docker/dockerfile:1.7` (BuildKit frontend, from `# syntax=`) | `sha256:a57df69d0ea827fb7266491f2813635de6f17269be881f696fbfdf2d83dda33e` |

- These are the digests the tags pointed to on that day, as printed by `docker build --progress=plain` (`resolve …@sha256:…`). The `python` digest is a 10.4 kB object, which is the size of a multi-platform index rather than a single-platform manifest.
- **The `Dockerfile` is pinned to these digests** (user's decision, 2026-12-02: "Pin to digests (Recommended)"; closes qa N8). It uses the form `image:tag@sha256:…`, which keeps the tag for reading. Docker uses only the digest, so the tag is a label.
  - Both `FROM python:…` lines (builder and runtime) use the same digest.
  - The `# syntax=docker/dockerfile:1.7@sha256:…` frontend is pinned too. BuildKit downloads that frontend at build time, and it parses the `Dockerfile` and implements `RUN --mount`. The `1.7` tag moves with 1.7.x patch releases, so without a digest a build on another machine could use a different parser. Pinning it means the whole build definition is fixed.
- **What pinning means:**
  - A build on any machine (for example a Linux server) uses exactly the base images verified here.
  - Debian security fixes and Python patch releases do **not** arrive by themselves. They arrive only when someone bumps the digests on purpose ("Updating the base images").
- **Checked on 2026-12-02:** after pinning, a rebuild with `--pull=false` from the local cache gave the **same image ID**, `sha256:e9b2268ad4a0…`, and the same 2.64 GB.
  - Every step was `CACHED`, and no layer was downloaded.
  - BuildKit still looked up the pinned manifests (about 1–2 s per image). This is metadata only, for the same digests.
  - The CUDA guard passed again in `docker run`.

### Updating the base images

Pinned digests never change by themselves. Bump them on purpose, for example for Debian security fixes, a Python patch release, or a new uv. Bump all three references together, as one change:

1. **Find the new digests.** For each image, run `docker buildx imagetools inspect <image>:<tag>` and copy the `Digest:` of the multi-platform index, not a per-platform manifest. The three images are `python:3.13-slim-trixie`, `ghcr.io/astral-sh/uv:<version>` and `docker/dockerfile:1.7`. For uv, keep the version that wrote `uv.lock`, unless the lock is regenerated with the new uv in the same change.
2. **Edit the `Dockerfile`.** Replace the digests after `@sha256:` in the `# syntax=` line, in the uv `FROM` line and in **both** `python` `FROM` lines. Change a tag only if the version changes. A Python minor version must match `.python-version` (DOCK-05).
3. **Build with an empty cache**, so every step reruns on the new base: `docker build --no-cache --progress=plain -t masked-asr-alignment:dev .`. Check that the `resolve …@sha256:…` lines show the new digests and that the final check (imports, CUDA guard, ffmpeg, Thai font) passes.
4. **Verify** as in "Status": the CUDA guard in `docker run`, suite runs 2 and 3 compared with the Mac at the same commit, and one `-ql` render.
5. **Record it.** Update the "Base images" table (digests, date, reason) and the "Status" table (image ID, size, counts), and list the old digests in "Digest history" below. Commit the `Dockerfile` and this page together, with the reason in the commit message.

#### Digest history

| Date | `python:3.13-slim-trixie` | `uv:0.7.8` | `dockerfile:1.7` | Reason |
|---|---|---|---|---|
| 2026-12-02 | `168d3a5d10f2…` | `0178a92d156b…` | `a57df69d0ea8…` | first pin, at the verification build (0005 §7) |

## Run the test suite

**The current counts use the tests of `qa-reviewer/phase-b-verification-build` @ `9ff642c`.** That branch implements the user's decision of 2026-12-02, verbatim: "P1: RUND-09 git check, P2: RPT-00 reports check, P3: DOCK skip wording". qa measured them on 2026-12-02 in this image (`sha256:e9b2268ad4a0…`, not rebuilt), with `9ff642c`'s `tests/` mounted read-only over `/app/tests`.
- Counts change whenever tests are added, so always compare them with a run of the same commit on the Mac. **Every run table here names the commit whose tests it used.**
- Once the qa branches are merged (`qa-reviewer/phase-b-verification-build` @ `9ff642c` and `qa-reviewer/phase-b-container-font` @ `9d71c1b`, with `manim-animator/container-font` @ `ded0d28`), the host suite has **913 items in 35 files**. qa measured 884 passed, 29 skipped and 0 failed on the host. The 20 new items are ANIM-01 and ANIM-02, and the 29 skips are 19 `model` items plus 10 ANIM-02 font cases. The container tables below were measured before those 20 items existed, so they show 893.
- **The image copies `tests/` at build time.** The image built from `27b5dfa` therefore still holds the older tests and gives the history counts below. After `9ff642c` is merged, either rebuild the image or mount the merged `tests/` read-only with `-v <repo>/tests:/app/tests:ro`.

**What the image does not have.** Several tests read files from the repository tree rather than from the package. The image holds only `src/`, `tests/` and four root files, and it has no `git`:
- `tests/test_docker_static.py` needs `Dockerfile`, `.dockerignore` and `animations/`. Without them its 65 items skip with "no Dockerfile/.dockerignore in this tree (not merged yet, or running inside the image)".
- `tests/test_report_format.py` needs `docs/reports/`. RPT-00 (`test_the_run_reports_are_found_and_name_their_dataset`) skips only when the whole `docs/` folder is absent, as in the image. On the host, an empty or missing `docs/reports/` still fails.
- RUND-09 (`test_eval_run.py::test_run_manifest_git_commit_is_the_code_commit`) runs `git rev-parse HEAD`. In the image there is neither `git` nor `.git`. The test first asserts that the run manifest records `git_commit: "unknown"` (the driver's fallback, see "Run an evaluation"), and then skips. That assertion passes in all three runs. In a git checkout without `git`, the test still fails.

To compare with the Mac, mount those files read-only (run 2 below).

| Run | Where | Items | Passed | Skipped | Failed |
|---|---|---|---|---|---|
| Mac, model off, with data and models | host | 893 | 874 | 19 (`model`) | 0 |
| 1. Tests only, no other mounts, model off | container | 871 | 747 | 124 | **0** |
| 2. Data, models and repo tree mounted read-only, model off | container | 893 | **872** | **21** (19 `model`, CTC-11, RUND-09) | **0** |
| 3. As 2, with `MASKED_ASR_RUN_MODEL=1` | container | 893 | **891** | **2** (CTC-11, RUND-09) | **0** |

- **Run 2 compared with the Mac:** the same 893 items, and two differ. Both skip in the container and pass on the Mac:
  - RUND-09: no `git` and no `.git`, after its `"unknown"` check passes;
  - CTC-11 (`test_align_ctc.py::test_force_align_accepts_mps_log_probs_and_aligns_on_cpu`): "no MPS device". This is expected, because MPS never exists in a Linux container.
  - The other 19 skips are the `model` items, as on the Mac.
- **Run 3:** all 19 `model` items pass on the CPU, with the weights mounted read-only and `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` and `--network none`. The two remaining skips are CTC-11 and RUND-09. The run took about 125 s; the two slowest items were the TVSpeech subset run (71.8 s) and the TTS fixtures end-to-end run (31.7 s), measured at `27b5dfa`.
- **Run 1:** with nothing else mounted, the `data`, `synthetic`, `model` and tree-reading tests skip, RPT-00 and RUND-09 included. The item count is 871 rather than 893, because each parametrized report test with no report collapses into one skipped item (40 report items become 18).
- `--network none` proves the suite runs offline. `tests/conftest.py` blocks sockets anyway.

**History: counts at `27b5dfa`, before P1–P3** (devops-builder, 2026-12-02, with the image's own tests). `27b5dfa` differs from `0c05269`, where the Mac counts were recorded, only in `docs/team/pipeline-state.md`.

| Run | Items | Passed | Skipped | Failed | Time |
|---|---|---|---|---|---|
| 1 | 871 | 747 | 122 | 2 (RUND-09, RPT-00) | 4.3 s |
| 2 | 893 | 872 | 20 | 1 (RUND-09) | 7.6 s |
| 3 | 893 | 891 | 1 | 1 (RUND-09) | 127.8 s |

- At that commit, RUND-09 failed with `FileNotFoundError: 'git'`, because it caught a nonzero exit code from `git` but not a missing binary.
- RPT-00 failed when `docs/` was absent.

**Run 1, image only.** Add `-v <repo>/tests:/app/tests:ro` if the image is older than the tests (see above):

```sh
docker run --rm --network none masked-asr-alignment:dev uv run --frozen pytest -q
```

**Run 2, comparable with the Mac.** `<repo>` is the checkout whose tests are in the image, normally `<main>`:

```sh
docker run --rm --network none \
  -v <main>/data:/data:ro \
  -v <main>/models:/models:ro \
  -v <repo>/Dockerfile:/app/Dockerfile:ro \
  -v <repo>/.dockerignore:/app/.dockerignore:ro \
  -v <repo>/docs:/app/docs:ro \
  -v <repo>/animations:/app/animations:ro \
  masked-asr-alignment:dev uv run --frozen pytest -q
```

**Run 3, with the model.** Add `-e MASKED_ASR_RUN_MODEL=1` to run 2. This loads about 3 GB and runs on the CPU.

**The animation frame check (ANIM-01, ANIM-02)** lives in `tests/test_animation_frame.py`, with the helper `tests/_anim_frame_runner.py`, on `qa-reviewer/phase-b-container-font` @ `9d71c1b`.
- What it does: it dry-runs every scene and checks that all `Text` stays inside the frame. ANIM-01 uses the font `style.py` picks; ANIM-02 forces Waree, DejaVu Serif and Verdana.
- It is marked `data`. It skips without `/data`, without `animations/` next to `tests/`, or without the extracted JSON. In the image, Verdana's 5 cases skip because Verdana is not installed.
- None of the runs above exercises it: even run 2, which mounts `animations/` and `/data`, has no JSON. To run it in the container:

```sh
docker run --rm --network none \
  -v <main>/data:/data:ro \
  -v <main>/media/animation_data:/media/animation_data:ro \
  -v <repo>/animations:/app/animations:ro \
  -v <repo>/tests:/app/tests:ro \
  masked-asr-alignment:dev uv run --frozen pytest -q tests/test_animation_frame.py
```

- Each mount is there for one reason:
  - the test looks for `animations/` beside `tests/`, so both are mounted under `/app`;
  - the image's `MASKED_ASR_ANIM_DATA=/media/animation_data` points at the JSON;
  - the scenes' `scores.jsonl` hash check reads `/data`.
- Manim writes only under pytest's `tmp_path` in `/tmp`, so every mount is read-only.
- Drop the `tests/` mount once the image is rebuilt from a tree that contains these tests.
- qa ran these tests in this image (`e9b2268a…`, not rebuilt, `--network none`) with an equivalent setup: `--rootdir` on a read-only mounted tree, plus `animations/` and `media/animation_data` read-only.
  - The command above is derived from the test's path handling. It is not copied from qa's run, and devops-builder has not run it.
  - qa measured about 45 s for the three font configurations in the image.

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
- **The run manifest records `git_commit: "unknown"` in the container.** The image has neither `.git` nor `git`, so the driver cannot read the commit. Put the commit of the checkout the image was built from into the `--out` name, as above, and in the report.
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
- **Verified on 2026-12-02** (`27b5dfa`), with one scene, `AlignmentPathDigitYear` at `-ql`:
  - The run used `--network none`, `animations/` mounted read-only at `/app/animations`, `<main>/media/animation_data` mounted read-only at `/anim` with `-e MASKED_ASR_ANIM_DATA=/anim`, and `<main>/data` read-only. The output went to a git-ignored `media/` folder mounted at `/media`.
  - 13 animations in 7.8 s. The result is `videos/alignment_path/480p15/AlignmentPathDigitYear.mp4`: h264, 854×480, 15 fps, 16.5 s.
  - **No LaTeX:** the media folder has only `videos/` and `texts/` (Pango SVGs), with no `Tex/` cache, and the image has no LaTeX binaries.
  - The footer says the run's `scores.jsonl` was verified, and the values shown match qa's record: digit −0.188, cardinal −1.083, W = 30 frames.
  - Thai text, including tone marks and vowels above and below, shapes correctly.
- **Fonts in the container.** The fix is on `manim-animator/container-font` @ `ded0d28` (commits `350d673` and `ded0d28`, `animations/` only). It follows the user's decision of 2026-12-02: "Font fallback in style.py (Recommended)". The image does not change.
  - `animations/style.py` uses the first installed family in the chain Sukhumvit Set, Thonburi, Noto Sans Thai, Tahoma, **Waree**, Loma, DejaVu Sans. The Mac fonts come first, so Mac renders do not change.
  - The image has none of the Mac fonts, so it uses **Waree** (from `fonts-thai-tlwg`), a sans face with Thai, Latin and the minus sign −. For the few symbols Waree lacks (Δ ε → ←), fontconfig falls back to DejaVu Sans.
  - **Latin letters therefore look different from a Mac render** (Waree, not Sukhumvit Set), but the layout matches. Each text is fitted to its column and to the frame (`fit_width`, `fit_right` and `fit_frame` in `style.py`). Where Waree is wider, the line is scaled down slightly; the text itself does not change.
  - manim-animator reports that in this image (`e9b2268a…`) all 5 scenes render with no text leaving the frame, and that the 280 strings shown are identical to before. devops-builder has not re-rendered with `ded0d28`.
  - `MASKED_ASR_ANIM_FONT` overrides the chain, for example to check a layout with another font.
  - The monospace font resolves to DejaVu Sans Mono, which is in the image.
  - List the fonts with `docker run --rm masked-asr-alignment:dev fc-list : family`. In the image: DejaVu Sans, Serif and Sans Mono, and the TLWG fonts (Garuda, Kinnari, Laksaman, Loma, Norasi, Purisa, Sawasdee, Tlwg Mono/Typewriter/Typist/Typo, Umpush, Waree).
  - **Report figures:** once `manim-animator/container-font` is merged, container renders can be used as report figures, like Mac renders. Before that merge, render report figures on the Mac.
- **History: text clipping before `ded0d28` (qa N13).** This applies only to `animations/` older than `ded0d28`, such as the version at `27b5dfa` used in the 2026-12-02 verification render.
  - `style.py` had no image font in its list, so `THAI_FONT` was `""`. Pango then drew in its default serif face: Latin text in DejaVu Serif, Thai in a TLWG font.
  - DejaVu Serif is wider than the Mac's font, so the right-hand column and the caption line ran past the 854 px frame. The Mac render of the same scene fits. In the last frame of the verified render:
    - the digit row's "best-path log-prob over W: −5.63" reached the edge;
    - the cardinal row's value **lost its last digit**: it showed "−32.4" where the Mac frame shows "−32.49";
    - the caption lost its end: "…the cardinal path must fit 11 span characters into them, the digit path 8." was cut after "the d".
  - Renders from those older scenes are not report figures.
- `pydub` prints `SyntaxWarning: invalid escape sequence` on Python 3.13. It is harmless (`docs/manim-setup.md`).

## MPS and CPU

- **MPS is not available inside a Linux container.**
  - Docker on Apple Silicon runs a Linux VM, and Metal is not passed through. `torch.backends.mps.is_available()` is `False`, so `align/model.py::device()` returns `"cpu"`, and the whole model runs on the CPU in fp32.
  - The CTC forced alignment ran on the CPU already.
- **No CUDA either.** `device()` picks only MPS or the CPU, and the Linux lock now installs the CPU-only torch. A GPU passed in with `--gpus all` is not used. GPU support is a future direction only; see "Future: GPU (H100, Linux server)".
- **Expected slowdown: about 3–10× per clip compared with MPS `[ASSUMPTION]`.**
  - Not measured: no evaluation run has been made in the container yet. The model-on suite passes on the CPU (run 3 above), but its timings are not per-clip figures.
  - Reference figures on MPS, from the runtime rows of `docs/reports/2026-11-26-fleurs-run.md`: TVSpeech gate run 265 s of driver time (198 aligned clips, mean 1.27 s per clip); FLEURS 340 s (264 aligned clips, mean 1.27 s per clip).
  - At 3–10×, that would be roughly 15–45 min for TVSpeech and 20–60 min for FLEURS on a Docker Desktop VM given all CPU cores.
  - The basis for the estimate: the Whisper-medium encoder runs over one padded 30 s window per clip in fp32, and on CPU cores it takes seconds rather than a fraction of a second. The decoder passes add less.
  - Measure on the first real container run, and replace this estimate.
- **Results may differ slightly.**
  - CPU and MPS fp32 kernels round differently, and the Linux CPU torch build is a different binary from the macOS one. Scores can differ in the last digits, and a span whose margin is very close to ε or ε_dec could change sides.
  - A container run is a separate run. It is not evidence that a recorded MPS run reproduces.
  - Report it with its own run id. Use the TVSpeech prior check (0004) before reading any FLEURS figure from it.

## Future: GPU (H100, Linux server)

**A future direction only. Not supported now, and nothing in the image or the code changes for it.** User's decision, 2026-12-02: "Note it for later (Recommended)". The image may later run on a Linux server with an H100.

- **Outside Docker, 0009 added a CUDA install:** the `cuda/` sub-project with its own `cuda/uv.lock` (cu132, Linux x86_64 only; `uv sync --frozen --project cuda`, see README, "Run on an NVIDIA GPU (CUDA)"). This image does not use it: the Dockerfile copies only its allowlist, so `cuda/` never enters the image, and the root lock and the CUDA guard are unchanged.
- **Today the image is CPU-only on purpose** (0005 §7, "Verification build, CPU-only torch on Linux"):
  - the Linux lock installs `torch 2.15.0+cpu`;
  - the build fails if `torch.version.cuda` is not `None` (the CUDA guard);
  - `align/model.py::device()` picks only MPS or the CPU;
  - so on an H100 server the current image runs, but on the CPU, and `--gpus all` has no effect.
- **What GPU support would need**, each item a separate decision:
  - **A CUDA torch build.** For example, Linux torch from a PyTorch CUDA index instead of the CPU index. That changes `[tool.uv.sources]` in `pyproject.toml` and `uv.lock`, and brings back the `nvidia-*`, `cuda-*` and `triton` packages.
  - **A separate lock or build target,** so the CPU image and the macOS lock stay as they are. Examples: a second `uv.lock` for a GPU target, or a uv dependency group or index chosen per target, with its own Dockerfile target or file. The CUDA guard would apply to the CPU target only.
  - **CUDA device selection in `align/`.** `device()` would need a `cuda` branch, and the fp32/precision choices and the bit-identical checks would need review on CUDA (see "Results may differ slightly" above).
  - **A larger image:** about **7–9 GB** `[ASSUMPTION]`, against 2.64 GB for the CPU image, because of the CUDA wheels (with the CUDA build, the locked wheels came to about 3.35 GB compressed for linux/amd64).
  - **On the server: the NVIDIA driver and the NVIDIA Container Toolkit,** so that `docker run --gpus all` exposes the GPU. The server is likely linux/amd64, so the image would be built there or for `--platform linux/amd64`, not on the Mac.
  - **glibc 2.27 or later on the server**, for a `uv sync` outside Docker. The locked `sentencepiece` Linux wheels are `manylinux_2_27`/`manylinux_2_28`; with an older glibc, uv would fall back to the sdist and need a compiler. This goes with the 0009 server facts. Inside the image it does not matter: the base, Debian trixie, has glibc 2.41.
- **Runs on a GPU are new runs,** like CPU container runs. They are not re-runs of the recorded MPS runs, and they need their own run id and the TVSpeech prior check (0004).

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
| Outside Docker: `RequiredDependencyException: pangocairo >= 1.30.0 is required` (from `manimpango`) | The install asked for Manim on a machine without the Pango headers. To score only, run `uv sync --frozen` (no extra). For the animations, install `libpango1.0-dev libcairo2-dev pkg-config` (Debian/Ubuntu) or `pango cairo pkg-config` (Homebrew) first, then `uv sync --frozen --extra animations`. See "Manim is an optional extra". |
| `ModuleNotFoundError: No module named 'manim'` on the host | The environment was synced without the extra; a plain `uv sync` also removes Manim from an environment that had it. Run `uv sync --frozen --extra animations`. |
| The build stops at `expected the CPU-only torch build on Linux` | `uv.lock` no longer resolves Linux torch from the CPU index. Check `[tool.uv.sources]` in `pyproject.toml`, then re-lock. |
| `FileNotFoundError: MASKED_ASR_MODELS_DIR does not exist: /models` | `-v <main>/models:/models:ro` is missing. |
| `no download record for ...; cannot verify revision` | The mounted folder is not the original `models/` from the main checkout. The `.cache/huggingface/download/*.metadata` files are missing. |
| A scene cannot find its extracted JSON | Step 1 wrote it to a different `media/animation_data/`. Re-run the extraction with `MASKED_ASR_ANIM_DATA=<main>/media/animation_data`, or mount the folder that holds it at `/media/animation_data`. |
| `Permission denied` under `/runs` or `/media` | On a Linux host, use `--user "$(id -u):$(id -g)"` or the `APP_UID` and `APP_GID` build arguments. |
| The process is killed while the model loads | The Docker Desktop VM has too little memory. Give it at least 8 GB. |
| Thai text renders as boxes | No installed font covers Thai. `fc-list :lang=th family` should list the TLWG fonts. |

## Open questions

- **Manim as an extra (2026-12-08): the image build and the clean Linux install are not verified yet.** The Docker daemon was not running. When it is: rebuild (`docker build -t masked-asr-alignment:dev .`, the final check still imports `manim` and asserts the CPU-only torch), and run the `python:3.13-slim` check in "Manim is an optional extra".
- **sentencepiece (2026-12-09): the image build is not verified.** When the daemon is running, rebuild and check `docker run --rm masked-asr-alignment:dev python -c "import sentencepiece"`.
- **pyyaml (2026-12-10): the image build is not verified.** When the daemon is running, rebuild; the final check imports `yaml`.
- **ANIM-01 without the extra** fails instead of skipping (see "Manim is an optional extra"). User's decision, 2026-12-08: "Skip without manim (Recommended)"; qa-reviewer makes the change in the tests.

Closed:
- The two test failures that happened only in the container (RUND-09 and RPT-00): fixed in the tests by qa-reviewer on `qa-reviewer/phase-b-verification-build` @ `9ff642c` (user's decision, 2026-12-02: "P1: RUND-09 git check, P2: RPT-00 reports check, P3: DOCK skip wording"). The container now gives 0 failures in all three runs (see "Run the test suite"), and the image is unchanged.
- Base image pinning (qa N8): pinned to digests, including the `# syntax=` frontend (user's decision, 2026-12-02: "Pin to digests (Recommended)"). See "Base images" and "Updating the base images".
- Fonts in rendered scenes (qa N13): fixed by a font chain and text fitting in `style.py`, on `manim-animator/container-font` @ `ded0d28` (user's decision, 2026-12-02: "Font fallback in style.py (Recommended)"). The image uses Waree. Once that branch is merged, container renders are report figures like Mac renders (see "Render the method animations").
- GPU: recorded as a future direction only (user's decision, 2026-12-02: "Note it for later (Recommended)"). See "Future: GPU (H100, Linux server)".
- A CPU evaluation run in the container: not now (user's decision, 2026-12-02: "Not now (Recommended)"). The CPU slowdown stays `[ASSUMPTION]`.
- CPU-only torch on Linux: done (`[tool.uv.sources]`, re-locked), and verified in the built image (2026-12-02).
- LaTeX: not needed (qa N5, see "What is in the image"), and verified by a render in the container (2026-12-02).
- Test counts (qa N12): updated with their base commit (2026-12-02).
