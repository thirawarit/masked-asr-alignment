"""0009 decisions 1, 7 and 9: the install and smoke-check commands are documented.

Only commands inside fenced code blocks count (prose mentions do not), with
backslash continuation lines joined.

CDOC-01        README: `uv sync --frozen --project cuda`, and no fenced `--extra cuda`
               left (0009 Clarification 10; devops-builder, step 2).
CDOC-02, 03    README: the smoke check `MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1
               uv run --frozen --project cuda pytest -m model -rs` (Clarifications 10,
               11), and no "no CUDA support" claim left.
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


def _uv_cuda(cmd: str, verb: str) -> str | None:
    """The flags after `uv <verb>` if they hold `--frozen` and `--project cuda` (or `--project=cuda`), else None."""
    m = re.search(rf"\buv\s+{verb}\b(.*)$", cmd)
    if m is None:
        return None
    flags = m.group(1)
    ok = re.search(r"(^|\s)--frozen(\s|$)", flags) and re.search(r"(^|\s)--project(\s+|=)cuda/?(\s|$)", flags)
    return flags if ok else None


@needs_readme
def test_cdoc01_readme_has_the_cuda_install():
    # CDOC-01 (dec. 1a and 9 step 1, as amended by Cl. 10): the install is `uv sync --frozen --project cuda`;
    # `--extra cuda` is gone from every fenced command ("replacing `--extra cuda` everywhere")
    cmds = _commands(README)
    assert any(_uv_cuda(c, "sync") is not None for c in cmds), "README: no fenced `uv sync --frozen --project cuda`"
    stale = [c for c in cmds if re.search(r"--extra(\s+|=)cuda\b", c)]
    assert not stale, f"README still has `--extra cuda`: {stale}"


@needs_readme
def test_cdoc02_readme_has_the_smoke_check():
    # CDOC-02 (dec. 9 step 2, as amended by Cl. 10): the `model` tests on CUDA run in the cuda/ environment
    # (Cl. 11 item 2: exactly the `--project cuda` form, with `-rs` so a skip shows (Cl. 1))
    ok = [c for c in _commands(README) if "MASKED_ASR_DEVICE=cuda" in c and "MASKED_ASR_RUN_MODEL=1" in c
          and re.search(r"(^|\s)pytest\s+(\S+\s+)*?-m\s+model(\s|$)", _uv_cuda(c, "run") or "")
          and re.search(r"(^|\s)-rs(\s|$)", c)]
    assert ok, ("README: no fenced `MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 "
                "uv run --frozen --project cuda pytest -m model -rs`")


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
