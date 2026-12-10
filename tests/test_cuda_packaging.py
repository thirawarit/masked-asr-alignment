"""0009 decision 1 as amended by Clarification 10: the separate CUDA lock in `cuda/` (owner: devops-builder).

Static checks of the root and `cuda/` pyproject.toml and uv.lock, plus
`uv export --frozen` (reads the lock only: `UV_OFFLINE=1`, no wheel download,
no environment change) with the export's markers evaluated for a Linux x86_64,
a Linux aarch64 and a macOS machine. Nothing here needs CUDA; the server smoke
check (decision 9) is the real test of the GPU path.

What Clarification 10 requires:
- a sub-project `cuda/` with its own `cuda/pyproject.toml` and `cuda/uv.lock`;
- it depends on the root package by path, and takes torch 2.15.0+cu132 and
  torchaudio 2.11.1+cu132 from `https://download.pytorch.org/whl/cu132`
  (Clarification 9), for Linux x86_64 only;
- the root pyproject.toml and uv.lock are unchanged: no `cuda` extra, no CUDA
  index, no `+cu` build; plain `uv sync` on Linux keeps `+cpu`, the Mac keeps the
  PyPI torch;
- one torch / torchaudio release on every device (PKG-06).

Clarification 11 (after the devops build): torch and torchaudio are put on cu132
with `override-dependencies` (uv applies the root's own sources through the path
dependency), `cuda/uv.lock` is seeded from the root lock, and the root's
`whl/cpu` URL stays in `cuda/uv.lock` as requires-dist metadata. So the `cuda/`
checks read resolved package entries, never the raw lock text; PKG-12 guards
against version drift between the two locks.

Root guards (pass now, must keep passing): PKG-01 … 04, PKG-06, PKG-09, PKG-11.
The `cuda/` items PKG-05, 07, 08, 10, 12 fail until devops-builder adds `cuda/`;
they skip only where the tree has no Dockerfile (inside the CPU image, which does
not copy `cuda/`).

PKG-01 … PKG-12.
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
CUDA_DIR = REPO / "cuda"
CUDA_PYPROJECT = CUDA_DIR / "pyproject.toml"
CUDA_LOCK = CUDA_DIR / "uv.lock"
DOCKERFILE = REPO / "Dockerfile"
PROJECT = "masked-asr-alignment"
TORCH = ("torch", "torchaudio")
PYPI_URL = "https://pypi.org/simple"
CPU_URL = "https://download.pytorch.org/whl/cpu"
CU132_URL = "https://download.pytorch.org/whl/cu132"
ANY_CUDA_URL = re.compile(r"download\.pytorch\.org/whl/cu\d", re.I)
# 0009 Clarifications 9 and 10: the exact CUDA builds
CUDA_BUILD = {"torch": "2.15.0+cu132", "torchaudio": "2.11.1+cu132"}
LINUX = "sys_platform == 'linux'"

needs_lock = pytest.mark.skipif(not (PYPROJECT.is_file() and LOCK.is_file()),
                                reason="no pyproject.toml/uv.lock in this tree")
# The repo checkout always has the Dockerfile; the CPU image copies tests/ but neither the Dockerfile nor
# cuda/. So a missing cuda/ fails in the checkout and skips only inside the image.
needs_checkout = pytest.mark.skipif(not DOCKERFILE.is_file(),
                                    reason="no Dockerfile in this tree (running inside the image, no cuda/)")


def _toml(path: Path) -> dict:
    assert path.is_file(), f"{path.relative_to(REPO)} is missing (0009 Clarification 10: the `cuda/` sub-project)"
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _uv(data: dict) -> dict:
    return data.get("tool", {}).get("uv", {})


def _sources(data: dict, pkg: str) -> list[dict]:
    s = _uv(data).get("sources", {}).get(pkg, [])
    return [s] if isinstance(s, dict) else list(s)


def _packages(lock: dict, name: str) -> list[dict]:
    return [p for p in lock.get("package", []) if p["name"] == name]


def _registry(p: dict) -> str:
    return p.get("source", {}).get("registry", "")


def _norm_url(u: str) -> str:
    return u.rstrip("/")


# ---- root pyproject.toml and uv.lock: unchanged (guards) ---------------------------------------
@needs_lock
def test_pkg01_root_has_no_cuda_extra_and_no_cuda_conflict():
    # PKG-01 (Cl. 10 "there is no `cuda` extra in the root"): `animations` stays the only extra that
    # matters here; no `[tool.uv] conflicts` names a `cuda` extra
    root = _toml(PYPROJECT)
    extras = root["project"].get("optional-dependencies", {})
    assert "cuda" not in extras, f"root extras: {sorted(extras)}"
    assert "animations" in extras
    conflicts = _uv(root).get("conflicts", [])
    assert not any(item.get("extra") == "cuda" for group in conflicts for item in group), conflicts


@needs_lock
def test_pkg02_root_has_no_cuda_index_and_keeps_pytorch_cpu():
    # PKG-02 (Cl. 10 "the root pyproject.toml … byte-identical"; 0005 §7): no PyTorch CUDA index in the
    # root; the `pytorch-cpu` index is unchanged (URL, explicit)
    idx = _uv(_toml(PYPROJECT)).get("index", [])
    assert not [i for i in idx if ANY_CUDA_URL.search(i.get("url", ""))], [i.get("url") for i in idx]
    cpu = {i["name"]: i for i in idx}.get("pytorch-cpu", {})
    assert _norm_url(cpu.get("url", "")) == CPU_URL and cpu.get("explicit") is True, cpu


@needs_lock
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg03_root_torch_sources_are_pytorch_cpu_on_linux_only(pkg):
    # PKG-03 (Cl. 10; 0005 §7): every root source of torch / torchaudio is `pytorch-cpu`, Linux-only,
    # and tied to no extra
    srcs = _sources(_toml(PYPROJECT), pkg)
    assert srcs, f"{pkg}: the root's pytorch-cpu source is gone"
    for s in srcs:
        assert s.get("index") == "pytorch-cpu" and LINUX in s.get("marker", "") and "extra" not in s, s
        assert "extra" not in s.get("marker", ""), s


@needs_lock
def test_pkg04_root_lock_has_no_cuda_build():
    # PKG-04 (Cl. 10 "no `+cu` in the root lock"): no `+cuNNN` version or wheel name (`%2Bcu` in the
    # URLs), no CUDA index, no CUDA libraries, and the project provides no `cuda` extra
    text = LOCK.read_text(encoding="utf-8")
    assert not re.search(r"(\+|%2B)cu\d", text, re.I), re.findall(r"\S*(?:\+|%2B)cu\d+\S*", text, re.I)[:4]
    assert not ANY_CUDA_URL.search(text)
    lock = tomllib.loads(text)
    nvidia = sorted({p["name"] for p in lock.get("package", []) if re.match(r"^(nvidia-|cuda-)", p["name"])})
    assert not nvidia, nvidia
    proj = next(p for p in lock["package"] if p["name"] == PROJECT)
    provides = set(proj.get("metadata", {}).get("provides-extras", [])) | set(proj.get("provides-extras", []))
    assert "cuda" not in provides, provides


# ---- cuda/: the sub-project -----------------------------------------------------------------------
@needs_checkout
def test_pkg05_cuda_subproject_depends_on_the_root_by_path():
    # PKG-05 (Cl. 10): `cuda/pyproject.toml` and `cuda/uv.lock` exist; the sub-project depends on the root
    # package, sourced by path (`..`), and its lock records the root package from that directory
    sub = _toml(CUDA_PYPROJECT)
    deps = [re.split(r"[\s\[<>=!~;@]", d, maxsplit=1)[0].lower().replace("_", "-")
            for d in sub.get("project", {}).get("dependencies", [])]
    assert PROJECT in deps, f"cuda/pyproject.toml dependencies: {deps}"
    src = _sources(sub, PROJECT)
    assert len(src) == 1 and "path" in src[0], f"{PROJECT} source in cuda/pyproject.toml: {src}"
    assert (CUDA_DIR / src[0]["path"]).resolve() == REPO, src[0]
    lock = _toml(CUDA_LOCK)
    root = _packages(lock, PROJECT)
    assert len(root) == 1, f"{PROJECT} in cuda/uv.lock: {root}"
    where = {k: v for k, v in root[0].get("source", {}).items() if k in ("editable", "directory", "path")}
    assert len(where) == 1 and (CUDA_DIR / next(iter(where.values()))).resolve() == REPO, root[0].get("source")


@needs_lock
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg06_one_release_on_every_device(pkg):
    # PKG-06 (dec. 1, 8; Cl. 5, 9, 10 "the torch release on every device"): every build of torch (of
    # torchaudio) in the root lock and, once it exists, in cuda/uv.lock is the same release; only the
    # local version (+cpu, +cu132) differs. (PKG-05 fails while cuda/uv.lock is missing.)
    builds = [p["version"] for p in _packages(_toml(LOCK), pkg)]
    if CUDA_LOCK.is_file():
        builds += [p["version"] for p in _packages(_toml(CUDA_LOCK), pkg)]
    assert builds and len({v.split("+")[0] for v in builds}) == 1, f"{pkg}: {sorted(builds)}"


@needs_checkout
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg07_cuda_subproject_takes_torch_from_the_cu132_index(pkg):
    # PKG-07 (Cl. 9, 10): cuda/pyproject.toml has an explicit index at whl/cu132 and no other PyTorch index;
    # torch / torchaudio are sourced from it only (no pytorch-cpu source)
    sub = _toml(CUDA_PYPROJECT)
    idx = _uv(sub).get("index", [])
    cu132 = {i["name"] for i in idx if _norm_url(i.get("url", "")) == CU132_URL}
    assert cu132, f"no index at {CU132_URL} in cuda/pyproject.toml: {[i.get('url') for i in idx]}"
    assert all(i.get("explicit") is True for i in idx if i["name"] in cu132), "the cu132 index must be explicit"
    other = [i.get("url") for i in idx if "download.pytorch.org" in i.get("url", "") and i["name"] not in cu132]
    assert not other, f"another PyTorch index in cuda/pyproject.toml: {other}"
    srcs = _sources(sub, pkg)
    assert srcs and all(s.get("index") in cu132 for s in srcs), f"{pkg} sources in cuda/pyproject.toml: {srcs}"


@needs_checkout
@pytest.mark.parametrize("pkg", TORCH)
def test_pkg08_cuda_lock_has_only_the_cu132_build_for_linux_x86_64(pkg):
    # PKG-08 (Cl. 9, 10): cuda/uv.lock holds exactly one torch (torchaudio), 2.15.0+cu132 (2.11.1+cu132),
    # from the cu132 index, with a manylinux x86_64 wheel for the project's Python (py3 accepted for
    # torchaudio) from download(-r2).pytorch.org; no PyPI or +cpu build, so no other platform is served
    want = (REPO / ".python-version").read_text(encoding="utf-8").strip().replace(".", "")[:3]
    pkgs = _packages(_toml(CUDA_LOCK), pkg)
    assert [p["version"] for p in pkgs] == [CUDA_BUILD[pkg]], f"{pkg} in cuda/uv.lock: {[p['version'] for p in pkgs]}"
    p = pkgs[0]
    assert _norm_url(_registry(p)) == CU132_URL, p.get("source")
    urls = [w["url"] for w in p.get("wheels", [])]
    assert any(re.search(r"manylinux[^/]*_x86_64\.whl$", u) and re.search(rf"-(cp{want}|py3)-", u) for u in urls), \
        f"{pkg}: no manylinux x86_64 wheel for cp{want}: {urls[:4]}"
    assert urls and all(re.match(r"^https://download(-r2)?\.pytorch\.org/", u) for u in urls), urls[:4]


# ---- uv export: what each machine installs --------------------------------------------------------
def _env(sys_platform: str, system: str, machine: str) -> dict[str, str]:
    return {"sys_platform": sys_platform, "platform_system": system, "os_name": "posix",
            "platform_machine": machine, "implementation_name": "cpython",
            "platform_python_implementation": "CPython", "python_version": "3.13",
            "python_full_version": "3.13.3", "extra": ""}


ENVS = {
    "linux": _env("linux", "Linux", "x86_64"),
    "linux-aarch64": _env("linux", "Linux", "aarch64"),
    "macos": _env("darwin", "Darwin", "arm64"),
}


def _export(*extras: str, project: Path | None = None) -> str:
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not on PATH (the lock structure is still checked by PKG-04 … 08)")
    cmd = [uv, "export", "--frozen", "--no-hashes", "--no-header", "--no-annotate", "--no-emit-project",
           "--format", "requirements-txt"]
    if project is not None:
        cmd += ["--project", str(project)]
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


NVIDIA = re.compile(r"^(nvidia-|triton$|cuda-)")


@needs_lock
@pytest.mark.parametrize("extras", [(), ("animations",)], ids=["default", "animations"])
def test_pkg09_root_install_on_linux_stays_cpu(extras):
    # PKG-09 (Cl. 10 "the Linux CPU default and the CPU Docker image are unchanged"): plain `uv sync` and
    # the image's `--extra animations` give the +cpu torch and torchaudio on Linux, and no CUDA libraries
    got = _installed(_export(*extras), "linux")
    for pkg in TORCH:
        assert len(got.get(pkg, [])) == 1 and got[pkg][0].endswith("+cpu"), f"{pkg}: {got.get(pkg)}"
    assert not [n for n in got if NVIDIA.match(n)], sorted(n for n in got if NVIDIA.match(n))


@needs_checkout
def test_pkg10_cuda_subproject_installs_cu132_on_linux_x86_64_only():
    # PKG-10 (Cl. 10 install `uv sync --frozen --project cuda`): `uv export --frozen --project cuda`
    # (offline, from cuda/uv.lock) gives, on Linux x86_64, exactly torch 2.15.0+cu132 and torchaudio
    # 2.11.1+cu132, the root package by path (`-e ..`) and its dependencies; on Linux aarch64 and macOS
    # it gives no torch (the sub-project is limited to Linux x86_64)
    assert CUDA_LOCK.is_file(), "cuda/uv.lock is missing (0009 Clarification 10)"
    text = _export(project=CUDA_DIR)
    got = _installed(text, "linux")
    for pkg in TORCH:
        assert got.get(pkg) == [CUDA_BUILD[pkg]], f"{pkg} on Linux x86_64: {got.get(pkg)}"
    assert "transformers" in got, "the root package's dependencies are not in the CUDA install"
    paths = [ln.split(";")[0].strip() for ln in text.splitlines() if ln.startswith("-e ") or ln.startswith(".")]
    assert any((CUDA_DIR / re.sub(r"^-e\s+", "", p)).resolve() == REPO for p in paths), \
        f"the root package is not installed by path: {paths}"
    for machine in ("linux-aarch64", "macos"):
        other = _installed(text, machine)
        assert not [p for p in TORCH if p in other], f"{machine}: {[(p, other[p]) for p in TORCH if p in other]}"


@needs_checkout
def test_pkg12_shared_packages_keep_the_root_version():
    # PKG-12 (Cl. 11 item 4, extends PKG-06; dec. 8 "no method change"): every package locked in both
    # uv.lock and cuda/uv.lock has a version the root lock also has (cuda/uv.lock is seeded from the root
    # lock). torch and torchaudio are compared without the local tag (+cpu, +cu132). Resolved entries
    # only: the root's `whl/cpu` index also appears in cuda/uv.lock as requires-dist metadata.
    def versions(lock: dict) -> dict[str, set[str]]:
        out: dict[str, set[str]] = {}
        for p in lock.get("package", []):
            v = p.get("version", "")
            out.setdefault(p["name"], set()).add(v.split("+")[0] if p["name"] in TORCH else v)
        return out

    root, cuda = versions(_toml(LOCK)), versions(_toml(CUDA_LOCK))
    shared = sorted(set(root) & set(cuda))
    assert set(TORCH) | {"transformers", "numpy"} <= set(shared), shared
    drift = {n: (sorted(root[n]), sorted(cuda[n])) for n in shared if not cuda[n] <= root[n]}
    assert not drift, f"cuda/uv.lock differs from uv.lock (root, cuda): {drift}"


@needs_lock
def test_pkg11_macos_keeps_the_pypi_torch():
    # PKG-11 (Cl. 10 "the Mac install … unchanged"): the root install on macOS gets the PyPI torch and
    # torchaudio (no local version, MPS) and no CUDA libraries
    got = _installed(_export(), "macos")
    for pkg in TORCH:
        assert len(got.get(pkg, [])) == 1 and "+" not in got[pkg][0], f"{pkg}: {got.get(pkg)}"
    assert not [n for n in got if NVIDIA.match(n)], sorted(n for n in got if NVIDIA.match(n))
