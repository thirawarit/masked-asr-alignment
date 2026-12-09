# syntax=docker/dockerfile:1.7@sha256:a57df69d0ea827fb7266491f2813635de6f17269be881f696fbfdf2d83dda33e
#
# masked-asr-alignment: uv-based image with the Manim system libraries.
# Owner: devops-builder. How to build and run: docs/build/docker.md.
#
# - Python 3.13 (.python-version), dependencies from uv.lock with
#   `uv sync --frozen --extra animations`: manim is an optional extra in
#   pyproject.toml (a plain `uv sync` is the scoring pipeline only), and this
#   image renders the animations, so it installs the extra.
# - Offline at run time: model weights (/models) and data (/data) are mounted,
#   never copied in. Nothing here downloads a model or a dataset.
# - Two stages: the builder has the compilers and -dev headers that pycairo,
#   manimpango, moderngl and glcontext need (sdist-only on linux/arm64); the
#   runtime has only the shared libraries, ffmpeg and fonts.
# - Runs as a non-root user.
# - torch is the CPU-only build on Linux (pyproject [tool.uv.sources]), so no
#   CUDA libraries are installed. No LaTeX: no scene uses MathTex/Tex.
# - Base images and the BuildKit frontend are pinned by digest (tag kept for
#   reading): a rebuild anywhere gives the image verified on 2026-12-02. The
#   digest wins over the tag, so to change a version or take security fixes,
#   bump tag and digest together and record them (docs/build/docker.md,
#   "Updating the base images"). No build-arg can override them.

# Same uv as the one that wrote uv.lock (uv 0.7.8), so --frozen reads it as written.
FROM ghcr.io/astral-sh/uv:0.7.8@sha256:0178a92d156b6f6dbe60e3b52b33b421021f46d634aa9f81f42b91445bb81cdf AS uv

# --------------------------------------------------------------------------- #
# Builder: compile the sdist-only packages and install the locked environment
# --------------------------------------------------------------------------- #
# Python 3.13 as in .python-version (DOCK-05), Debian trixie.
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS builder

COPY --from=uv /uv /uvx /usr/local/bin/

# docs/manim-setup.md: pkg-config + cairo + pango headers for pycairo/manimpango;
# a C/C++ compiler for those and for moderngl/glcontext on arm64.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        build-essential \
        pkg-config \
        libcairo2-dev \
        libpango1.0-dev \
 && rm -rf /var/lib/apt/lists/*

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_FROZEN=1

WORKDIR /app

# 1) Third-party dependencies only (cached layer while uv.lock is unchanged).
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=.python-version,target=.python-version \
    uv sync --frozen --extra animations --no-install-project

# 2) The project itself (editable, pointing at /app/src) plus the dev group (pytest).
#    Same --extra as step 1, or this sync would uninstall manim again.
COPY pyproject.toml uv.lock .python-version README.md ./
COPY src ./src
COPY tests ./tests
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --extra animations

# --------------------------------------------------------------------------- #
# Runtime: shared libraries, ffmpeg, Thai fonts, the venv and the source
# --------------------------------------------------------------------------- #
# Same base as the builder (same digest), so the venv's Python matches.
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS runtime

# cairo/pango runtime libraries for pycairo and manimpango, ffmpeg for video,
# fontconfig plus a Thai font so Pango can shape Thai Text (tone marks, vowels).
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        libcairo2 \
        libpango-1.0-0 \
        libpangocairo-1.0-0 \
        libpangoft2-1.0-0 \
        ffmpeg \
        fontconfig \
        fonts-thai-tlwg \
        fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

ARG APP_UID=1000
ARG APP_GID=1000
RUN groupadd --gid "${APP_GID}" app \
 && useradd --uid "${APP_UID}" --gid app --create-home --shell /usr/sbin/nologin app

COPY --from=uv /uv /usr/local/bin/uv
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app /app

ENV PATH=/opt/venv/bin:${PATH} \
    VIRTUAL_ENV=/opt/venv \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_FROZEN=1 \
    UV_NO_SYNC=1 \
    UV_OFFLINE=1 \
    MASKED_ASR_MODELS_DIR=/models \
    MASKED_ASR_DATA_DIR=/data \
    MASKED_ASR_ANIM_DATA=/media/animation_data \
    HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_XET=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HOME=/home/app/.cache/huggingface \
    NUMBA_CACHE_DIR=/tmp/numba-cache \
    MPLCONFIGDIR=/tmp/matplotlib \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTEST_ADDOPTS="-p no:cacheprovider"

USER app
WORKDIR /app

# Fail the build early if a native library or the Thai font is missing (run as
# `app`, so it also checks that the non-root user can import everything).
# /models and /data are deliberately not created: without a mount they do not
# exist, so `data`/`model` tests skip instead of failing on an empty folder.
RUN python -c "import cairo, manimpango, manim, torch, torchaudio, transformers, soundfile, librosa, sentencepiece, yaml, masked_asr_alignment; assert torch.version.cuda is None, 'expected the CPU-only torch build on Linux'; print('torch', torch.__version__, 'torchaudio', torchaudio.__version__, 'manim', manim.__version__)" \
 && ffmpeg -hide_banner -version > /dev/null \
 && fc-list :lang=th family | grep -q . \
 && test ! -e /models \
 && test ! -e /data

CMD ["python", "-m", "masked_asr_alignment.eval.run", "--help"]
