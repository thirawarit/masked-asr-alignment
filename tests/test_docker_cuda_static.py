"""0009 decision 7: the CPU image unchanged and the CUDA image (static; no Docker daemon, no GPU).

DOCK-08 … 10 (strict; they pass today and must keep passing; skip only where
the Dockerfile is absent, as DOCK-01 … 06 do, i.e. inside the image):
    the CPU image keeps its digests, its default target, its `uv sync` flags
    and its CUDA guard.
CDK-01 … 12 (definition of done for devops-builder, 0009 order of work step 5;
they skip while the tree has no CUDA target):
    the CUDA image is pinned, installs the `cuda/` sub-project with
    `uv sync --frozen --project cuda` (0009 Clarifications 10, 11), runs non-root
    and offline, holds no weights or data, uses the same .dockerignore, and
    checks that `torch.version.cuda` is set.

Where the CUDA target is looked for (qa proposal; either is accepted):
    1. `Dockerfile.cuda` at the repo root (its last stage is the image), or
    2. a stage named `runtime-cuda` in `Dockerfile`; the CPU `runtime` stage
       must then stay the last one, so a plain `docker build .` is still CPU.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DOCKERFILE = REPO / "Dockerfile"
CUDA_DOCKERFILE = REPO / "Dockerfile.cuda"
DOCKERIGNORE = REPO / ".dockerignore"
CUDA_STAGE = "runtime-cuda"
CPU_STAGE = "runtime"

# The CPU image's pins, recorded 2026-12-02 (0005 §8, docs/build/docker.md "Base images").
FRONTEND = "docker/dockerfile:1.7@sha256:a57df69d0ea827fb7266491f2813635de6f17269be881f696fbfdf2d83dda33e"
CPU_BASES = {
    "ghcr.io/astral-sh/uv:0.7.8@sha256:0178a92d156b6f6dbe60e3b52b33b421021f46d634aa9f81f42b91445bb81cdf",
    "python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7",
}
CUDA_GUARD = "assert torch.version.cuda is None"
COPY_ALLOWLIST = {"pyproject.toml", "uv.lock", ".python-version", "README.md", "src", "tests"}
# The CUDA image also needs the sub-project's two files (0009 Clarification 10); the CPU image does not.
CUDA_COPY_ALLOWLIST = COPY_ALLOWLIST | {"cuda/pyproject.toml", "cuda/uv.lock"}
# `--project cuda`, `--project=cuda` or a path ending in `/cuda` (e.g. `/app/cuda`)
PROJECT_CUDA = re.compile(r"(^|\s)--project(\s+|=)(\S*/)?cuda/?(\s|$)")
EXTRA_CUDA = re.compile(r"--extra(\s+|=)cuda\b")
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")


# --------------------------------------------------------------------------- #
# parsing
# --------------------------------------------------------------------------- #
def _instructions(path: Path) -> list[tuple[str, str, str]]:
    """(stage, KEYWORD, arguments), continuation lines joined; comments dropped."""
    logical, buf = [], ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s.startswith("#") or (not buf and not s):
            continue
        if s.endswith("\\"):
            buf += s[:-1] + " "
            continue
        logical.append(buf + s)
        buf = ""
    if buf:
        logical.append(buf)
    out, stage, n = [], "", 0
    for line in logical:
        kw, _, args = line.partition(" ")
        kw = kw.upper()
        if kw == "FROM":
            m = re.search(r"\bAS\s+(\S+)", args, re.IGNORECASE)
            stage = m.group(1) if m else str(n)
            n += 1
        out.append((stage, kw, args.strip()))
    return out


def _syntax_line(path: Path) -> str | None:
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#\s*syntax\s*=\s*(\S+)", raw.strip())
        if m:
            return m.group(1)
        if raw.strip() and not raw.strip().startswith("#"):
            return None
    return None


def _stage_names(ins) -> list[str]:
    return [st for st, kw, _ in ins if kw == "FROM"]


def _base(ins, stage: str) -> str:
    args = next(a for st, kw, a in ins if kw == "FROM" and st == stage)
    return next(t for t in args.split() if not t.startswith("--"))


def _deps(ins, stage: str) -> set[str]:
    names = set(_stage_names(ins))
    deps = set()
    b = _base(ins, stage)
    if b in names:
        deps.add(b)
    for st, kw, a in ins:
        if st != stage:
            continue
        for m in re.finditer(r"--from=([^\s,]+)", a):
            if m.group(1) in names:
                deps.add(m.group(1))
    return deps


def _closure(ins, stage: str) -> list[str]:
    seen, todo = [], [stage]
    while todo:
        s = todo.pop()
        if s in seen:
            continue
        seen.append(s)
        todo.extend(_deps(ins, s))
    return seen


def _chain(ins, stage: str) -> list[str]:
    """The stage and the stages it is FROM, nearest first."""
    names, out = set(_stage_names(ins)), [stage]
    while _base(ins, out[-1]) in names:
        out.append(_base(ins, out[-1]))
    return out


def _external_bases(ins, stages) -> list[str]:
    names = set(_stage_names(ins))
    return [_base(ins, s) for s in stages if _base(ins, s) not in names]


def _env(ins, stages) -> dict[str, str]:
    env = {}
    for st in reversed(list(stages)):  # farthest ancestor first, so the stage itself wins
        for s, kw, a in ins:
            if kw == "ENV" and s == st:
                for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*)=("([^"]*)"|\S*)', a):
                    env[m.group(1)] = m.group(3) if m.group(3) is not None else m.group(2)
    return env


def _of(ins, stages, kws) -> list[tuple[str, str, str]]:
    return [x for x in ins if x[0] in stages and x[1] in kws]


def cuda_target():
    """(path, instructions, final stage) of the CUDA image, or None."""
    if CUDA_DOCKERFILE.is_file():
        ins = _instructions(CUDA_DOCKERFILE)
        return CUDA_DOCKERFILE, ins, _stage_names(ins)[-1]
    if DOCKERFILE.is_file():
        ins = _instructions(DOCKERFILE)
        if CUDA_STAGE in _stage_names(ins):
            return DOCKERFILE, ins, CUDA_STAGE
    return None


needs_dockerfile = pytest.mark.skipif(
    not (DOCKERFILE.is_file() and DOCKERIGNORE.is_file()),
    reason="no Dockerfile/.dockerignore in this tree (not merged yet, or running inside the image)",
)
needs_cuda_target = pytest.mark.skipif(
    cuda_target() is None,
    reason="definition of done for 0009 decision 7 (devops-builder, step 5): no CUDA Docker target yet "
           "(Dockerfile.cuda, or a `runtime-cuda` stage in Dockerfile)",
)


def _cpu():
    ins = _instructions(DOCKERFILE)
    return ins, _closure(ins, CPU_STAGE)


def _cuda():
    path, ins, final = cuda_target()
    return path, ins, final, _closure(ins, final)


# --------------------------------------------------------------------------- #
# DOCK-08 … 10: the CPU image is unchanged (strict)
# --------------------------------------------------------------------------- #
@needs_dockerfile
def test_dock08_cpu_image_keeps_its_digests():
    # DOCK-08 (0009 dec. 7: "same digests"; 0005 §8): the frontend and both base images of the CPU
    # image are the recorded ones, by digest
    ins, stages = _cpu()
    assert _syntax_line(DOCKERFILE) == FRONTEND
    assert set(_external_bases(ins, stages)) == CPU_BASES


@needs_dockerfile
def test_dock09_cpu_runtime_is_the_default_target_and_keeps_the_cuda_guard():
    # DOCK-09 (0009 dec. 7: "same Dockerfile target … CUDA guard still passing"): `runtime` is the last
    # stage of Dockerfile, and it asserts that torch has no CUDA
    ins = _instructions(DOCKERFILE)
    assert _stage_names(ins)[-1] == CPU_STAGE, f"last stage of Dockerfile: {_stage_names(ins)[-1]}"
    runs = [a for st, kw, a in ins if st == CPU_STAGE and kw == "RUN"]
    assert any(CUDA_GUARD in r for r in runs), "the CPU image's CUDA guard is gone"


@needs_dockerfile
def test_dock10_cpu_image_syncs_without_the_cuda_extra():
    # DOCK-10 (0009 dec. 1a, 7; Cl. 10): every `uv sync` of the CPU image is `--frozen --extra animations`,
    # never `--extra cuda` or `--project cuda`, and no CPU stage is built on a CUDA image
    ins, stages = _cpu()
    syncs = [a for _, _, a in _of(ins, stages, {"RUN"}) if re.search(r"\buv\s+sync\b", a)]
    assert syncs
    for s in syncs:
        flags = re.search(r"\buv\s+sync\b(.*)$", s).group(1)
        assert not EXTRA_CUDA.search(flags) and "--all-extras" not in flags, s
        assert not PROJECT_CUDA.search(flags), s
        assert "--frozen" in flags and "--extra animations" in flags, s
    assert not [b for b in _external_bases(ins, stages) if "cuda" in b.lower()]


# --------------------------------------------------------------------------- #
# CDK-01 … 12: the CUDA image (definition of done, step 5)
# --------------------------------------------------------------------------- #
@needs_cuda_target
def test_cdk01_cuda_image_bases_are_pinned_by_digest():
    # CDK-01 (dec. 7: "pinned by digest like the others", 0005 §8): every external base and, for a
    # separate Dockerfile.cuda, its syntax frontend
    path, ins, _, stages = _cuda()
    bases = _external_bases(ins, stages)
    assert bases and all(DIGEST.search(b) for b in bases), bases
    if path == CUDA_DOCKERFILE and _syntax_line(path) is not None:
        assert DIGEST.search(_syntax_line(path)), _syntax_line(path)


@needs_cuda_target
def test_cdk02_cuda_image_runs_on_a_cuda_runtime_base():
    # CDK-02 (dec. 7: "a CUDA runtime base image"): the final stage descends from a CUDA image, not a
    # -devel one
    _, ins, final, _ = _cuda()
    root = _base(ins, _chain(ins, final)[-1])
    name = root.split("@")[0].lower()
    assert "cuda" in name and "devel" not in name, root


@needs_cuda_target
def test_cdk03_every_uv_sync_is_frozen_with_the_cuda_project():
    # CDK-03 (dec. 7, as amended by Cl. 10, 11: `uv sync --frozen --project cuda`): packages come from
    # cuda/uv.lock only, and every sync takes the CUDA torch; no `--extra cuda` (it does not exist)
    _, ins, _, stages = _cuda()
    runs = [a for _, _, a in _of(ins, stages, {"RUN"})]
    syncs = [r for r in runs if re.search(r"\buv\s+sync\b", r)]
    assert syncs, "no `uv sync` in the CUDA image"
    flags = [re.search(r"\buv\s+sync\b(.*)$", s).group(1) for s in syncs]
    assert all("--frozen" in f and PROJECT_CUDA.search(f) for f in flags), syncs
    assert not [s for s in syncs if EXTRA_CUDA.search(s)], syncs
    assert not [r for r in runs if re.search(r"\b(pip|pip3)\s+install\b|\buv\s+pip\s+install\b|\buv\s+add\b", r)]


@needs_cuda_target
def test_cdk04_offline_env_in_the_final_stage():
    # CDK-04 (dec. 7: "offline, with weights and data mounted"; as DOCK-04)
    _, ins, final, _ = _cuda()
    env = _env(ins, _chain(ins, final))
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        assert env.get(key) == "1", f"{key}=1 missing from the CUDA image"
    assert env.get("MASKED_ASR_MODELS_DIR"), "MASKED_ASR_MODELS_DIR not set (weights must be mounted)"
    assert env.get("MASKED_ASR_DATA_DIR"), "MASKED_ASR_DATA_DIR not set (data must be mounted)"


@needs_cuda_target
def test_cdk05_final_user_is_not_root():
    # CDK-05 (dec. 7: "non-root")
    _, ins, final, _ = _cuda()
    users = [a for st in reversed(_chain(ins, final)) for s, kw, a in ins if kw == "USER" and s == st]
    assert users, "the CUDA image never switches to a non-root USER"
    assert users[-1].split(":")[0].strip() not in ("root", "0"), users[-1]


@needs_cuda_target
def test_cdk06_copy_and_bind_mounts_use_the_allowlist_only():
    # CDK-06 (dec. 7: "the same .dockerignore"; as DOCK-03): no ADD; COPY and bind mounts from the
    # context only for the allowlist, plus cuda/pyproject.toml and cuda/uv.lock (Cl. 10)
    _, ins, _, stages = _cuda()
    assert not _of(ins, stages, {"ADD"})
    bad = []
    for _, kw, args in _of(ins, stages, {"COPY", "RUN"}):
        if kw == "COPY" and "--from" not in args:
            *sources, _ = [t for t in args.split() if not t.startswith("--")]
            bad += [s for s in (x.strip("/").removeprefix("./") for x in sources) if s not in CUDA_COPY_ALLOWLIST]
        for m in re.finditer(r"--mount=type=bind,([^\s]+)", args):
            opts = dict(kv.split("=", 1) for kv in m.group(1).split(",") if "=" in kv)
            src = opts.get("source", opts.get("src", ".")).strip("/").removeprefix("./")
            if "from" not in opts and src not in CUDA_COPY_ALLOWLIST:
                bad.append(src)
    assert not bad, f"context files outside the allowlist: {bad}"


FORBIDDEN = [r"\bcurl\b", r"\bwget\b", r"huggingface-cli", r"\bhf\s+download\b", r"snapshot_download",
             r"hf_hub_download", r"from_pretrained", r"trust_remote_code", r"\bgit\s+clone\b", r"\bgit\s+lfs\b"]


@needs_cuda_target
@pytest.mark.parametrize("pattern", FORBIDDEN)
def test_cdk07_no_model_or_data_download(pattern):
    # CDK-07 (dec. 7: offline, no weights or data; CLAUDE limits; as DOCK-04)
    _, ins, _, stages = _cuda()
    hits = [f"{kw} {a}" for _, kw, a in _of(ins, stages, {"RUN", "CMD", "ENTRYPOINT"}) if re.search(pattern, a)]
    assert not hits, hits


@needs_cuda_target
def test_cdk08_no_secret_in_arg_or_env():
    # CDK-08 (as DOCK-04)
    _, ins, _, stages = _cuda()
    names = []
    for st, kw, args in ins:
        if kw == "ARG" and (st in stages or st == ""):  # "" = a global ARG before the first FROM
            names.append(args.split("=", 1)[0].strip())
        elif kw == "ENV" and st in stages:
            names.extend(re.findall(r"([A-Za-z_][A-Za-z0-9_]*)=", args))
    bad = [n for n in names if re.search(r"TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|CREDENTIAL", n, re.I)]
    assert not bad, bad


@needs_cuda_target
def test_cdk09_build_checks_that_torch_has_cuda():
    # CDK-09 (dec. 7: "instead of the CUDA guard, a check that torch.version.cuda is set"; dec. 9: the
    # image shows torch.version.cuda without a GPU): a RUN of the final stage asserts it; no stage of
    # the CUDA image asserts the opposite
    _, ins, final, stages = _cuda()
    runs = [a for st, kw, a in ins if kw == "RUN" and st == final]
    assert any(re.search(r"\bassert\s+torch\.version\.cuda\b(?!\s+is\s+None)(?!\s*==\s*None)", r) for r in runs), \
        "no `assert torch.version.cuda …` check in the final stage"
    assert not [a for _, _, a in _of(ins, stages, {"RUN"}) if CUDA_GUARD in a]


@needs_cuda_target
def test_cdk10_no_weights_or_data_in_the_image():
    # CDK-10 (dec. 7: weights and data mounted; as the CPU image): nothing creates or fills /models or
    # /data, so the `model` and `data` tests skip without a mount
    _, ins, _, stages = _cuda()
    hits = []
    for _, kw, a in _of(ins, stages, {"RUN", "COPY", "VOLUME", "WORKDIR"}):
        if kw == "RUN" and re.search(r"\bmkdir\b[^&;|]*\s/(models|data)\b", a):
            hits.append(f"RUN {a}")
        elif kw in ("COPY", "VOLUME", "WORKDIR") and re.search(r"(^|\s|\[\"?)/(models|data)(/|\"|\s|$)", a):
            hits.append(f"{kw} {a}")
    assert not hits, hits


@needs_cuda_target
def test_cdk11_same_dockerignore():
    # CDK-11 (dec. 7: "the same .dockerignore"): BuildKit prefers `<Dockerfile>.dockerignore` over
    # .dockerignore, so no such file may sit beside the CUDA Dockerfile
    path, _, _, _ = _cuda()
    own = path.with_name(path.name + ".dockerignore")
    assert not own.exists(), f"{own.name} would replace .dockerignore for the CUDA build"
    assert DOCKERIGNORE.is_file()


@needs_cuda_target
def test_cdk12_python_bases_match_python_version():
    # CDK-12 (as DOCK-05): any python: base of the CUDA image matches .python-version
    want = (REPO / ".python-version").read_text(encoding="utf-8").strip()
    _, ins, _, stages = _cuda()
    for b in _external_bases(ins, stages):
        if re.match(r"^(docker\.io/)?(library/)?python:", b):
            assert b.split("python:", 1)[1].startswith(want), b
