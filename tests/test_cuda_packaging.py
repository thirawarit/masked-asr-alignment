"""0009 decision 1: the opt-in `cuda` extra in pyproject.toml and uv.lock (owner: devops-builder).

Static checks of pyproject.toml and uv.lock, plus `uv export --frozen` (reads
the lock only; no network, no environment change) with the export's markers
evaluated for a Linux and a macOS machine. The CUDA version is not pinned
(0009 decision 6 waits for the server facts, Q1): a CUDA index is any
`https://download.pytorch.org/whl/cu<digits>`.

What the decision requires:
- `uv sync --frozen --extra cuda` takes torch and torchaudio from a PyTorch CUDA
  index, on Linux only;
- without the extra, Linux keeps `pytorch-cpu` (the Docker image is unchanged);
- macOS keeps the PyPI torch (MPS), with or without the extra;
- uv's `conflicts` keeps the CPU and CUDA sources apart in one uv.lock.

PKG-01 … PKG-11.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PYPROJECT = REPO / "pyproject.toml"
LOCK = REPO / "uv.lock"
PROJECT = "masked-asr-alignment"
TORCH = ("torch", "torchaudio")
CPU_URL = "https://download.pytorch.org/whl/cpu"
CUDA_URL = re.compile(r"^https://download\.pytorch\.org/whl/cu\d{3,}/?$")
LINUX = "sys_platform == 'linux'"

needs_lock = pytest.mark.skipif(not (PYPROJECT.is_file() and LOCK.is_file()),
                                reason="no pyproject.toml/uv.lock in this tree")


def _pyproject() -> dict:
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))


def _lock() -> dict:
    return tomllib.loads(LOCK.read_text(encoding="utf-8"))


def _indexes() -> list[dict]:
    return _pyproject().get("tool", {}).get("uv", {}).get("index", [])


def _cuda_index_names() -> set[str]:
    return {i["name"] for i in _indexes() if CUDA_URL.match(i.get("url", ""))}


def _sources(pkg: str) -> list[dict]:
    s = _pyproject().get("tool", {}).get("uv", {}).get("sources", {}).get(pkg, [])
    return [s] if isinstance(s, dict) else list(s)


def _needs_cuda_extra(entry: dict) -> bool:
    return entry.get("extra") == "cuda" or bool(re.search(r"extra\s*==\s*['\"]cuda['\"]", entry.get("marker", "")))


def _lock_packages(name: str) -> list[dict]:
    return [p for p in _lock().get("package", []) if p["name"] == name]


def _registry(p: dict) -> str:
    return p.get("source", {}).get("registry", "")


# ---- pyproject.toml ------------------------------------------------------------------------
@needs_lock
def test_pkg01_cuda_extra_exists_beside_animations():
    # PKG-01 (dec. 1a): an opt-in `cuda` extra; the `animations` extra stays
    extras = _pyproject()["project"].get("optional-dependencies", {})
    assert "cuda" in extras, f"extras: {sorted(extras)}"
    assert "animations" in extras


@needs_lock
def test_pkg02_a_pytorch_cuda_index_and_the_cpu_index_unchanged():
    # PKG-02 (dec. 1a, 6): an explicit index at download.pytorch.org/whl/cu<NNN> (version not pinned);
    # the `pytorch-cpu` index is unchanged
    idx = {i["name"]: i for i in _indexes()}
    cuda = [i for i in _indexes() if CUDA_URL.match(i.get("url", ""))]
    assert cuda, f"no PyTorch CUDA index among {[i.get('url') for i in _indexes()]}"
    assert all(i.get("explicit") is True for i in cuda), "the CUDA index must be explicit (torch only)"
    assert idx.get("pytorch-cpu", {}).get("url") == CPU_URL
    assert idx["pytorch-cpu"].get("explicit") is True


@needs_lock
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg03_sources_cuda_for_the_extra_on_linux_cpu_kept(pkg):
    # PKG-03 (dec. 1a): a source from the CUDA index tied to the `cuda` extra and to Linux; the
    # `pytorch-cpu` source is kept; no torch source applies off Linux. (How uv makes CPU the default
    # without the extra is devops' choice under the decision's [ASSUMPTION]; PKG-09 checks the result.)
    srcs = _sources(pkg)
    cuda_names = _cuda_index_names()
    cuda = [s for s in srcs if s.get("index") in cuda_names]
    cpu = [s for s in srcs if s.get("index") == "pytorch-cpu"]
    assert cuda, f"{pkg}: no source from a CUDA index ({sorted(cuda_names)}): {srcs}"
    assert all(_needs_cuda_extra(s) for s in cuda), f"{pkg}: a CUDA source not tied to the cuda extra: {cuda}"
    assert cpu, f"{pkg}: the pytorch-cpu source is gone: {srcs}"
    assert all(LINUX in s.get("marker", "") for s in srcs), f"{pkg}: every torch source is Linux-only: {srcs}"


@needs_lock
def test_pkg04_conflicts_entry_names_the_cuda_extra():
    # PKG-04 (dec. 1a): [tool.uv] conflicts keeps the CPU and CUDA sources apart
    conflicts = _pyproject().get("tool", {}).get("uv", {}).get("conflicts", [])
    assert any(any(item.get("extra") == "cuda" for item in group) for group in conflicts), conflicts


# ---- uv.lock -------------------------------------------------------------------------------
@needs_lock
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg05_lock_has_pypi_cpu_and_cuda_builds(pkg):
    # PKG-05 (dec. 1a): one lock with the PyPI build (macOS), the +cpu build and a CUDA build
    regs = {_registry(p) for p in _lock_packages(pkg)}
    assert "https://pypi.org/simple" in regs, regs
    assert CPU_URL in regs, regs
    assert any(CUDA_URL.match(r) for r in regs), f"{pkg}: no CUDA build in uv.lock: {regs}"


@needs_lock
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg06_all_builds_share_one_release(pkg):
    # PKG-06 (dec. 1, 8: same code on every device): the PyPI, CPU and CUDA builds differ only in the
    # local version (+cpu, +cuNNN), so every device runs the same torch / torchaudio release
    releases = {p["version"].split("+")[0] for p in _lock_packages(pkg)}
    assert len(releases) == 1, f"{pkg}: {sorted(p['version'] for p in _lock_packages(pkg))}"


@needs_lock
def test_pkg07_lock_records_the_extra_and_the_conflict():
    # PKG-07 (dec. 1a): the project provides the `cuda` extra, and the lock records the conflict
    proj = next(p for p in _lock()["package"] if p["name"] == PROJECT)
    assert {"cuda", "animations"} <= set(proj.get("metadata", {}).get("provides-extras", [])) | \
        set(proj.get("provides-extras", []))
    conflicts = _lock().get("manifest", {}).get("conflicts", []) or _lock().get("conflicts", [])
    assert any(any(i.get("extra") == "cuda" and i.get("package", PROJECT) == PROJECT for i in g)
               for g in conflicts), conflicts


@needs_lock
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg08_cuda_build_has_linux_wheels_for_this_python(pkg):
    # PKG-08 (dec. 1a, 7): the CUDA build has a Linux wheel for the project's Python (cp313 for torch,
    # py3 for torchaudio is also accepted), downloaded from pytorch.org; the CPU (x86_64 or aarch64)
    # is not pinned (Q1)
    want = (REPO / ".python-version").read_text(encoding="utf-8").strip().replace(".", "")[:3]
    cuda = [p for p in _lock_packages(pkg) if CUDA_URL.match(_registry(p))]
    assert cuda, f"{pkg}: no CUDA build in uv.lock"
    for p in cuda:
        urls = [w["url"] for w in p.get("wheels", [])]
        linux = [u for u in urls if re.search(r"(manylinux|linux)_[^/]*\.whl$", u)
                 and re.search(rf"-(cp{want}|py3)-", u)]
        assert linux, f"{pkg} {p['version']}: no Linux wheel for cp{want}: {urls[:4]}"
        assert all(re.match(r"^https://download(-r2)?\.pytorch\.org/", u) for u in urls), urls[:4]


# ---- uv export: what each machine installs -------------------------------------------------
ENVS = {
    "linux": {"sys_platform": "linux", "platform_system": "Linux", "os_name": "posix",
              "platform_machine": "x86_64", "implementation_name": "cpython",
              "platform_python_implementation": "CPython", "python_version": "3.13",
              "python_full_version": "3.13.3", "extra": ""},
    "macos": {"sys_platform": "darwin", "platform_system": "Darwin", "os_name": "posix",
              "platform_machine": "arm64", "implementation_name": "cpython",
              "platform_python_implementation": "CPython", "python_version": "3.13",
              "python_full_version": "3.13.3", "extra": ""},
}


def _export(*extras: str) -> str:
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not on PATH (the lock structure is still checked by PKG-05 … 08)")
    cmd = [uv, "export", "--frozen", "--no-hashes", "--no-header", "--no-annotate", "--no-emit-project",
           "--format", "requirements-txt"]
    for e in extras:
        cmd += ["--extra", e]
    env = {**os.environ, "UV_OFFLINE": "1", "UV_NO_SYNC": "1"}
    r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, f"{' '.join(cmd[1:])} failed: {r.stderr.strip()[-400:]}"
    return r.stdout


def _installed(text: str, machine: str) -> dict[str, list[str]]:
    """{name: [versions]} of the export's requirements whose marker holds on `machine`."""
    from packaging.markers import Marker

    out: dict[str, list[str]] = {}
    for line in text.splitlines():
        if not line.strip() or line[0] in "#- \t":
            continue
        req, _, marker = line.partition(";")
        name, _, version = req.strip().partition("==")
        if marker.strip() and not Marker(marker.strip()).evaluate(ENVS[machine]):
            continue
        out.setdefault(name.strip().lower(), []).append(version.strip())
    return out


CUDA_LOCAL = re.compile(r"\+cu\d{3,}$")
NVIDIA = re.compile(r"^(nvidia-|triton$|cuda-)")


@needs_lock
@pytest.mark.parametrize("extras", [(), ("animations",)], ids=["default", "animations"])
def test_pkg09_linux_without_the_extra_stays_cpu(extras):
    # PKG-09 (dec. 1a, 7: "The CPU image stays exactly as it is"): plain `uv sync` and the image's
    # `--extra animations` give the +cpu torch and torchaudio on Linux, and no CUDA libraries
    got = _installed(_export(*extras), "linux")
    for pkg in TORCH:
        assert len(got.get(pkg, [])) == 1 and got[pkg][0].endswith("+cpu"), f"{pkg}: {got.get(pkg)}"
    assert not [n for n in got if NVIDIA.match(n)], sorted(n for n in got if NVIDIA.match(n))


@needs_lock
@pytest.mark.parametrize("extras", [("cuda",), ("cuda", "animations")], ids=["cuda", "cuda+animations"])
def test_pkg10_linux_with_the_extra_takes_the_cuda_build(extras):
    # PKG-10 (dec. 1a; dec. 7 may add `--extra animations`): `--extra cuda` on Linux gives exactly one
    # torch and one torchaudio, both CUDA builds (+cuNNN), and no +cpu build
    got = _installed(_export(*extras), "linux")
    for pkg in TORCH:
        assert len(got.get(pkg, [])) == 1 and CUDA_LOCAL.search(got[pkg][0]), f"{pkg}: {got.get(pkg)}"


@needs_lock
@pytest.mark.parametrize("extras", [(), ("cuda",)], ids=["default", "cuda"])
def test_pkg11_macos_keeps_the_pypi_torch(extras):
    # PKG-11 (dec. 1a: "the Mac is unchanged"): macOS gets the PyPI torch and torchaudio (no local
    # version, MPS), with or without the extra, and no CUDA libraries
    got = _installed(_export(*extras), "macos")
    for pkg in TORCH:
        assert len(got.get(pkg, [])) == 1 and "+" not in got[pkg][0], f"{pkg}: {got.get(pkg)}"
    assert not [n for n in got if NVIDIA.match(n)], sorted(n for n in got if NVIDIA.match(n))
