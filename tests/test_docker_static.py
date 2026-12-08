"""Static checks of the Docker image definition (0005 §5). No Docker daemon needed.

DOCK-01  .dockerignore keeps data, model weights, rendered media, credentials,
         token files, worktrees, .git and virtual environments out of the build context.
DOCK-02  .dockerignore keeps what the build needs (incl. src/masked_asr_alignment/data/).
DOCK-03  The Dockerfile copies only an allowlist from the context; no ADD.
DOCK-04  Offline at run time, non-root, `uv sync --frozen` only, no download or
         secret in the Dockerfile, no trust_remote_code.
DOCK-05  The base image's Python is the one in .python-version.
DOCK-06  The runtime stage has the Manim system libraries, ffmpeg and a Thai font.
DOCK-07  Every scene under animations/ can render in the image: either no scene
         uses a LaTeX-backed mobject, or the image installs LaTeX.

The .dockerignore matcher below follows Docker's rules for the patterns used
here (`*`, `?`, `[...]`, `**`, `!`, root-anchored paths, and a match on a
parent directory excluding everything under it). It is a test helper, not a
full reimplementation of moby/patternmatcher.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DOCKERFILE = REPO / "Dockerfile"
DOCKERIGNORE = REPO / ".dockerignore"
ANIMATIONS = REPO / "animations"

needs_docker_files = pytest.mark.skipif(
    not (DOCKERFILE.is_file() and DOCKERIGNORE.is_file()),
    reason="no Dockerfile/.dockerignore in this tree (not merged yet, or running inside the image)",
)

# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _pattern_regex(p: str) -> re.Pattern:
    out, i = "", 0
    while i < len(p):
        if p.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif p.startswith("**", i):
            out += ".*"
            i += 2
        elif p[i] == "*":
            out += "[^/]*"
            i += 1
        elif p[i] == "?":
            out += "[^/]"
            i += 1
        elif p[i] == "[":
            j = p.index("]", i)
            out += "[" + p[i + 1 : j].replace("\\", "\\\\") + "]"
            i = j + 1
        else:
            out += re.escape(p[i])
            i += 1
    return re.compile("^" + out + "$")


def _rules() -> list[tuple[bool, re.Pattern]]:
    rules = []
    for raw in DOCKERIGNORE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        neg = line.startswith("!")
        if neg:
            line = line[1:].strip()
        line = line.strip("/")  # Docker cleans leading and trailing slashes; patterns are root-anchored
        while line.startswith("./"):
            line = line[2:]
        rules.append((neg, _pattern_regex(line)))
    return rules


def excluded(path: str) -> bool:
    """True if `path` (relative to the build context) is kept out of the context."""
    parts = path.strip("/").split("/")
    prefixes = ["/".join(parts[: k + 1]) for k in range(len(parts))]
    result = False
    for neg, rx in _rules():
        if any(rx.match(pre) for pre in prefixes):
            result = not neg
    return result


def _instructions() -> list[tuple[str, str, str]]:
    """(stage, KEYWORD, arguments) for every instruction, continuation lines joined."""
    text = DOCKERFILE.read_text(encoding="utf-8")
    logical, buf = [], ""
    for raw in text.splitlines():
        s = raw.strip()
        if not buf and (not s or s.startswith("#")):
            continue
        if s.startswith("#"):
            continue
        if s.endswith("\\"):
            buf += s[:-1] + " "
            continue
        logical.append(buf + s)
        buf = ""
    if buf:
        logical.append(buf)
    out, stage = [], ""
    for line in logical:
        kw, _, args = line.partition(" ")
        kw = kw.upper()
        if kw == "FROM":
            m = re.search(r"\bAS\s+(\S+)", args, re.IGNORECASE)
            stage = m.group(1) if m else args
        out.append((stage, kw, args.strip()))
    return out


def _env(stage: str | None = None) -> dict[str, str]:
    env = {}
    for st, kw, args in _instructions():
        if kw != "ENV" or (stage is not None and st != stage):
            continue
        for m in re.finditer(r'([A-Za-z_][A-Za-z0-9_]*)=("([^"]*)"|\S*)', args):
            env[m.group(1)] = m.group(3) if m.group(3) is not None else m.group(2)
    return env


def _final_stage() -> str:
    return [st for st, kw, _ in _instructions() if kw == "FROM"][-1]


# --------------------------------------------------------------------------- #
# DOCK-01 / DOCK-02: build context
# --------------------------------------------------------------------------- #
MUST_EXCLUDE = [
    "data/raw/tvspeech/clip.wav",
    "data/runs/20261126-tvspeech-full-10b351a/scores.jsonl",
    "data/interim/manifests/tvspeech.jsonl",
    "models/openai/whisper-medium/model.safetensors",
    "models/x/.cache/huggingface/download/model.safetensors.metadata",
    "media/videos/comparison/480p15/CandidateComparison.mp4",
    "media/animation_data/digit_year.json",
    ".env",
    ".env.local",
    "sub/dir/.env",
    "credentials.json",
    "a/b/service-account-prod.json",
    "server.pem",
    "deploy/private.key",
    "id_rsa",
    "id_ed25519",
    ".netrc",
    ".pypirc",
    ".git-credentials",
    ".cache/huggingface/token",
    "home/.huggingface/token",
    "hf_token",
    "hf_token.txt",
    ".ssh/id_rsa",
    ".aws/credentials",
    "config.yaml",
    ".claude/settings.local.json",
    ".claude/worktrees/agent-x/data/raw/a.wav",
    ".claude/worktrees/agent-x/models/m.safetensors",
    ".git",
    ".git/config",
    ".venv/bin/python",
    "logs/run.log",
    "user_files/notes.txt",
    "external_files/paper.pdf",
]

MUST_INCLUDE = [
    "pyproject.toml",
    "uv.lock",
    ".python-version",
    "README.md",
    "src/masked_asr_alignment/__init__.py",
    "src/masked_asr_alignment/data/__init__.py",
    "src/masked_asr_alignment/data/manifest.py",
    "src/masked_asr_alignment/eval/run.py",
    "tests/conftest.py",
    "tests/test_project_limits.py",
]


@needs_docker_files
@pytest.mark.parametrize("path", MUST_EXCLUDE)
def test_dock01_context_excludes_data_weights_credentials(path):
    assert excluded(path), f".dockerignore lets {path!r} into the build context"


@needs_docker_files
@pytest.mark.parametrize("path", MUST_INCLUDE)
def test_dock02_context_keeps_what_the_build_needs(path):
    assert not excluded(path), f".dockerignore drops {path!r}, which the build needs"


# --------------------------------------------------------------------------- #
# DOCK-03: COPY allowlist
# --------------------------------------------------------------------------- #
COPY_ALLOWLIST = {"pyproject.toml", "uv.lock", ".python-version", "README.md", "src", "tests"}


@needs_docker_files
def test_dock03_no_add_instruction():
    assert not [a for _, kw, a in _instructions() if kw == "ADD"], "use COPY with an allowlist, not ADD"


@needs_docker_files
def test_dock03_copy_from_context_uses_allowlist_only():
    bad = []
    for _, kw, args in _instructions():
        if kw != "COPY":
            continue
        tokens = [t for t in args.split() if not t.startswith("--")]
        if any(t.startswith("--from") for t in args.split()):
            continue  # from another stage or image, not from the context
        *sources, _dest = tokens
        for s in sources:
            s = s.strip("/").removeprefix("./")
            if s not in COPY_ALLOWLIST:
                bad.append(s)
    assert not bad, f"COPY from the build context outside the allowlist: {bad}"


@needs_docker_files
def test_dock03_bind_mounts_use_allowlist_only():
    bad = []
    for _, kw, args in _instructions():
        if kw != "RUN":
            continue
        for m in re.finditer(r"--mount=type=bind,([^\s]+)", args):
            opts = dict(kv.split("=", 1) for kv in m.group(1).split(",") if "=" in kv)
            if "from" in opts:
                continue
            src = opts.get("source", opts.get("src", ".")).strip("/").removeprefix("./")
            if src not in COPY_ALLOWLIST:
                bad.append(src)
    assert not bad, f"RUN bind mounts from the context outside the allowlist: {bad}"


# --------------------------------------------------------------------------- #
# DOCK-04: offline, non-root, frozen, no downloads, no secrets
# --------------------------------------------------------------------------- #
@needs_docker_files
def test_dock04_offline_env_in_final_stage():
    env = _env(_final_stage())
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        assert env.get(key) == "1", f"{key}=1 missing from the final stage"
    assert env.get("MASKED_ASR_MODELS_DIR"), "MASKED_ASR_MODELS_DIR not set (weights must be mounted)"
    assert env.get("MASKED_ASR_DATA_DIR"), "MASKED_ASR_DATA_DIR not set (data must be mounted)"


@needs_docker_files
def test_dock04_final_user_is_not_root():
    users = [a for st, kw, a in _instructions() if kw == "USER" and st == _final_stage()]
    assert users, "the final stage never switches to a non-root USER"
    name = users[-1].split(":")[0].strip()
    assert name not in ("root", "0"), f"final USER is {users[-1]!r}"


@needs_docker_files
def test_dock04_every_uv_sync_is_frozen():
    runs = [a for _, kw, a in _instructions() if kw == "RUN"]
    syncs = [r for r in runs if re.search(r"\buv\s+sync\b", r)]
    assert syncs, "no `uv sync` in the Dockerfile"
    assert all("--frozen" in r for r in syncs), f"`uv sync` without --frozen: {syncs}"
    assert not [r for r in runs if re.search(r"\b(pip|pip3)\s+install\b|\buv\s+pip\s+install\b|\buv\s+add\b", r)], \
        "packages must come from uv.lock only"


FORBIDDEN_IN_DOCKERFILE = [
    r"\bcurl\b", r"\bwget\b", r"huggingface-cli", r"\bhf\s+download\b", r"snapshot_download",
    r"hf_hub_download", r"from_pretrained", r"trust_remote_code", r"\bgit\s+clone\b", r"\bgit\s+lfs\b",
]


@needs_docker_files
@pytest.mark.parametrize("pattern", FORBIDDEN_IN_DOCKERFILE)
def test_dock04_no_model_or_data_download(pattern):
    hits = [f"{kw} {a}" for _, kw, a in _instructions() if kw in ("RUN", "CMD", "ENTRYPOINT")
            and re.search(pattern, a)]
    assert not hits, f"{pattern!r} in the Dockerfile: {hits}"


@needs_docker_files
def test_dock04_no_secret_in_arg_or_env():
    names = []
    for _, kw, args in _instructions():
        if kw == "ARG":
            names.append(args.split("=", 1)[0].strip())
        elif kw == "ENV":
            names.extend(re.findall(r"([A-Za-z_][A-Za-z0-9_]*)=", args))
    bad = [n for n in names if re.search(r"TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|CREDENTIAL", n, re.I)]
    assert not bad, f"ARG/ENV names that look like secrets: {bad}"


# --------------------------------------------------------------------------- #
# DOCK-05: Python version
# --------------------------------------------------------------------------- #
@needs_docker_files
def test_dock05_base_python_matches_python_version_file():
    want = (REPO / ".python-version").read_text(encoding="utf-8").strip()
    args = {}
    for _, kw, a in _instructions():
        if kw == "ARG" and "=" in a:
            k, v = a.split("=", 1)
            args.setdefault(k.strip(), v.strip())
    froms = [a for _, kw, a in _instructions() if kw == "FROM" and "python:" in a]
    assert froms, "no python base image"
    for f in froms:
        image = f.split()[0]
        image = re.sub(r"\$\{(\w+)\}", lambda m: args.get(m.group(1), m.group(0)), image)
        tag = image.split("python:", 1)[1]
        assert tag.startswith(want), f"base {image} does not match .python-version {want}"


# --------------------------------------------------------------------------- #
# DOCK-06: Manim system libraries, ffmpeg, Thai font in the final stage
# --------------------------------------------------------------------------- #
@needs_docker_files
def test_dock06_runtime_has_manim_libs_ffmpeg_and_thai_font():
    final = _final_stage()
    runs = " ".join(a for st, kw, a in _instructions() if kw == "RUN" and st == final)
    for pkg in ("libcairo2", "ffmpeg", "fontconfig"):
        assert re.search(rf"\b{re.escape(pkg)}\b", runs), f"{pkg} not installed in the final stage"
    assert re.search(r"\blibpango-?1\.0-0\b|\blibpangocairo-1\.0-0\b", runs), "pango runtime not installed"
    assert re.search(r"fonts-thai-tlwg|fonts-noto-core|fonts-noto-cjk|fonts-noto-extra|fonts-noto\b", runs), \
        "no font package that covers Thai"


# --------------------------------------------------------------------------- #
# DOCK-07: scenes vs LaTeX in the image
# --------------------------------------------------------------------------- #
LATEX_CLASSES = {"MathTex", "Tex", "SingleStringMathTex", "DecimalNumber", "Integer", "Variable", "BraceLabel",
                 "Matrix", "DecimalMatrix", "IntegerMatrix", "MobjectMatrix", "Title", "BulletedList"}
AXIS_CLASSES = {"NumberLine", "Axes", "NumberPlane", "ThreeDAxes", "ComplexPlane", "PolarPlane"}


def _call_name(node: ast.Call) -> str:
    f = node.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


def _latex_uses(path: Path) -> list[str]:
    """LaTeX-backed constructions in one scene file, as 'file:line name'."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)
        kws = {k.arg: k.value for k in node.keywords if k.arg}
        if name in ("DecimalNumber", "Integer", "Variable") and "mob_class" in kws:
            continue  # a non-LaTeX mob_class was chosen
        if name in LATEX_CLASSES:
            out.append(f"{path.name}:{node.lineno} {name}")
        elif name in AXIS_CLASSES:
            src = ast.get_source_segment(path.read_text(encoding="utf-8"), node) or ""
            if re.search(r"include_numbers\s*=\s*True|add_coordinates", src) and "label_constructor" not in src:
                out.append(f"{path.name}:{node.lineno} {name}(include_numbers=True) without label_constructor")
        elif name in ("add_coordinates", "get_tex", "get_axis_labels", "add_numbers") and "label_constructor" not in kws:
            out.append(f"{path.name}:{node.lineno} .{name}()")
    return out


@pytest.mark.skipif(not (DOCKERFILE.is_file() and ANIMATIONS.is_dir()),
                    reason="needs both the Dockerfile and animations/ in this tree")
def test_dock07_scenes_render_without_latex_or_image_has_latex():
    uses = [u for p in sorted(ANIMATIONS.glob("*.py")) for u in _latex_uses(p)]
    runs = " ".join(a for st, kw, a in _instructions() if kw == "RUN" and st == _final_stage())
    has_latex = bool(re.search(r"\btexlive|\btex-live|\blatex\b|\bdvisvgm\b", runs))
    assert not uses or has_latex, (
        "these scenes need LaTeX, which the image does not install: " + "; ".join(uses)
    )
