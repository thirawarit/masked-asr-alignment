"""0009 decisions 1, 7 and 9: the install and smoke-check commands are documented.

Only commands inside fenced code blocks count (prose mentions do not), with
backslash continuation lines joined.

CDOC-01        README: `uv sync --frozen --extra cuda` (devops-builder, step 2).
CDOC-02, 03    README: the smoke check `MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1
               uv run --frozen pytest -m model`, and no "no CUDA support" claim left
               (alignment-engineer, step 3, when the device switch exists).
CDOC-04, 05    docs/build/docker.md: the two smoke checks in the CUDA container with
               `docker run --gpus all` (devops-builder, step 5; skip while there is no
               CUDA Docker target, like CDK-01 … 12).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from test_docker_cuda_static import cuda_target

REPO = Path(__file__).resolve().parents[1]
README = REPO / "README.md"
DOCKER_MD = REPO / "docs" / "build" / "docker.md"


def _commands(path: Path) -> list[str]:
    """Logical lines of every fenced code block in `path`."""
    out, buf, fenced = [], "", False
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s.startswith("```"):
            fenced = not fenced
            buf = ""
            continue
        if not fenced or not s or s.startswith("#"):
            continue
        if s.endswith("\\"):
            buf += s[:-1] + " "
            continue
        out.append(re.sub(r"\s+", " ", buf + s))
        buf = ""
    return out


def _has(path: Path, *parts: str) -> bool:
    return any(all(p in c for p in parts) for c in _commands(path))


needs_readme = pytest.mark.skipif(not README.is_file(), reason="no README.md in this tree")
needs_cuda_docs = pytest.mark.skipif(
    cuda_target() is None or not DOCKER_MD.is_file(),
    reason="definition of done for 0009 decision 7 (devops-builder, step 5): no CUDA Docker target yet",
)


@needs_readme
def test_cdoc01_readme_has_the_cuda_install():
    # CDOC-01 (dec. 1a, 9 step 1)
    assert _has(README, "uv sync --frozen --extra cuda"), "README: no fenced `uv sync --frozen --extra cuda`"


@needs_readme
def test_cdoc02_readme_has_the_smoke_check():
    # CDOC-02 (dec. 9 step 2): the `model` tests on CUDA
    assert _has(README, "MASKED_ASR_DEVICE=cuda", "MASKED_ASR_RUN_MODEL=1", "uv run --frozen pytest -m model"), \
        "README: no fenced `MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model`"


@needs_readme
def test_cdoc03_readme_no_longer_says_there_is_no_cuda():
    # CDOC-03 (0009 replaces "there is no CUDA support" / "not supported now")
    text = README.read_text(encoding="utf-8")
    stale = [p for p in (r"no CUDA support", r"It is not supported now") if re.search(p, text)]
    assert not stale, f"README still says: {stale}"


@needs_cuda_docs
def test_cdoc04_docker_md_runs_the_model_tests_on_the_gpu():
    # CDOC-04 (dec. 7, 9 "CUDA image path"): `docker run --gpus all` with the device and model switches
    assert _has(DOCKER_MD, "docker run", "--gpus all", "MASKED_ASR_DEVICE=cuda", "MASKED_ASR_RUN_MODEL=1",
                "pytest -m model"), "docker.md: no fenced `docker run --gpus all … pytest -m model` on cuda"


@needs_cuda_docs
def test_cdoc05_docker_md_has_the_5_clip_smoke_run_on_the_gpu():
    # CDOC-05 (dec. 9 step 3 in the container)
    assert _has(DOCKER_MD, "docker run", "--gpus all", "MASKED_ASR_DEVICE=cuda", "masked_asr_alignment.eval.run",
                "--limit 5"), "docker.md: no fenced `docker run --gpus all … eval.run … --limit 5` on cuda"
