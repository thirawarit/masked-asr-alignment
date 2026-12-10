"""0010 decision 3: after the one-time conversion, project code loads only
`model.safetensors` (and `model_config.json`); ".safetensors only, nothing
unpickled" applies again in full. Decision 4: no NeMo dependency.

Clarification 11 (the user: "Commit a convert command (Recommended)"): the
committed convert command `masked_asr_alignment.align.edge_convert`
(src/masked_asr_alignment/align/edge_convert.py, tests in test_edge_convert.py)
is the ONLY place allowed to unpickle anything, and only with
`torch.load(..., weights_only=True)`. So:
- SAFE-E01: outside that one file, no reference to torch.load in any form
  (aliases resolved); inside it, only `torch.load(..., weights_only=True)` calls
  with the literal True, no `**kwargs`, no `pickle_module` (SAFE-E18);
- SAFE-E02, E04, E05 hold everywhere, the convert module included;
- SAFE-E03: `tarfile` only in data/fleurs.py and the convert module;
- SAFE-E06: the convert module may name the `.nemo` and the inner `.ckpt`, nothing
  else (`.pt/.pth/.pkl/.pickle` stay forbidden there too); other files unchanged;
- SAFE-E19: no `add_safe_globals` / `safe_globals`, no `weights_only` other than
  the literal True, no `pickle_module=`, no TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD, anywhere;
- SAFE-E20, E21: no other module imports the convert module, and importing the
  edge loader does not load it.

Static checks over src/ and the packaging files (they pass now and guard every
later delivery), plus the file checks of the loader on fake models folders.

Owner: alignment-engineer (src/), devops-builder (pyproject.toml, uv.lock).
Interface proposed by qa (docs/quality/catalog.md, "0010"):

    masked_asr_alignment.align.edge
        EDGE_DIRNAME = "typhoon-asr-edge"
        check_edge_files(edge_dir: Path | None = None) -> dict
            # default: models_dir() / EDGE_DIRNAME (MASKED_ASR_MODELS_DIR first).
            # Checks, before anything is parsed or loaded:
            #   sha256(model.safetensors) == constants.EDGE_SAFETENSORS_SHA256
            #   its safetensors header metadata: source_revision == EDGE_REVISION,
            #     source_nemo_sha256 == EDGE_NEMO_SHA256
            #   sha256(model_config.json) == EDGE_CONFIG_SHA256
            #   sha256(tokenizer/tokenizer.model) == EDGE_TOKENIZER_SHA256 and its
            #     `hf download` record names EDGE_REVISION
            # RuntimeError naming the file on any mismatch, FileNotFoundError for a
            # missing file. Returns {"model_id", "revision", "files": {relative name: sha256}}.
            # Reads the expected values from `constants` (or align.edge) when called.
            # Never opens the .nemo, never calls tarfile, torch.load or pickle.
        load_edge() -> EdgeModel(module, device, record)   # calls check_edge_files first
"""

from __future__ import annotations

import ast
import builtins
import hashlib
import io
import json
import os
import re
import tarfile
import tomllib
from pathlib import Path

import pytest
import torch

import _edge_helpers as E
from _helpers import mod

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "masked_asr_alignment"
PY_FILES = sorted(SRC.rglob("*.py"))
# 0010 clarification 11: the one module allowed to read the .nemo tar and to torch.load (weights_only=True)
CONVERT_PY = SRC / "align" / "edge_convert.py"
CONVERT_MODULE = "masked_asr_alignment.align.edge_convert"
# 0001 §2: the FLEURS audio archives are extracted with tarfile (filter="data"); cl. 11: the convert command
TARFILE_ALLOWED = {SRC / "data" / "fleurs.py", CONVERT_PY}


def trees():
    for py in PY_FILES:
        text = py.read_text(encoding="utf-8")
        yield py, ast.parse(text, filename=str(py))


def where(py: Path, node: ast.AST) -> str:
    return f"{py.relative_to(REPO)}:{getattr(node, 'lineno', '?')}"


def _dotted(node: ast.AST) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def _imports(tree: ast.AST):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield node, a.name, None
        elif isinstance(node, ast.ImportFrom):
            for a in node.names:
                yield node, node.module or "", a.name


def _aliases(tree: ast.AST) -> dict[str, str]:
    """Local name -> full dotted name, from absolute imports (`import torch as T`, `from torch import load`)."""
    out: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.asname:
                    out[a.asname] = a.name
                else:
                    top = a.name.split(".")[0]
                    out[top] = top
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for a in node.names:
                out[a.asname or a.name] = f"{node.module}.{a.name}"
    return out


def _resolved(node: ast.AST, aliases: dict[str, str]) -> str:
    d = _dotted(node)
    if not d:
        return ""
    head, _, rest = d.partition(".")
    full = aliases.get(head, head)
    return f"{full}.{rest}" if rest else full


TORCH_LOADERS = {"torch.load", "torch.serialization.load", "torch.jit.load"}


def _compliant_torch_load(call: ast.Call, aliases: dict[str, str]) -> bool:
    """`torch.load(<f>, ..., weights_only=True)`: literal True, given once, no **kwargs, no pickle_module."""
    if _resolved(call.func, aliases) != "torch.load":
        return False
    kws = [k for k in call.keywords if k.arg == "weights_only"]
    if len(kws) != 1 or not (isinstance(kws[0].value, ast.Constant) and kws[0].value.value is True):
        return False
    if any(k.arg is None or k.arg == "pickle_module" for k in call.keywords):
        return False
    return not any(isinstance(a, ast.Starred) for a in call.args)


# ---- static: src/ -----------------------------------------------------------------------------
def test_no_torch_load_in_any_form():
    # SAFE-E01 (decision 3: "project code loads only the .safetensors file"; cl. 11: the convert
    # command is the only exception): outside align/edge_convert.py, no torch.load,
    # torch.serialization.load or torch.jit.load in any form (call, alias, reference, getattr is
    # SAFE-E19), and no `from torch[...] import load`. Inside it, every reference to a torch
    # loader is the function of a compliant `torch.load(..., weights_only=True)` call (SAFE-E18).
    bad = []
    for py, tree in trees():
        aliases = _aliases(tree)
        allowed_funcs = set()
        if py == CONVERT_PY:
            allowed_funcs = {id(n.func) for n in ast.walk(tree)
                             if isinstance(n, ast.Call) and _compliant_torch_load(n, aliases)}
        for node in ast.walk(tree):
            if isinstance(node, (ast.Attribute, ast.Name)) and _resolved(node, aliases) in TORCH_LOADERS:
                if id(node) not in allowed_funcs:
                    bad.append(where(py, node))
        for node, module, name in _imports(tree):
            if module.split(".")[0] == "torch" and name == "load":
                bad.append(where(py, node))
    assert not bad, bad


def test_the_convert_module_loads_only_with_weights_only_true():
    # SAFE-E18 (cl. 11: "loads with torch.load(weights_only=True) only"): in the convert module
    # every torch.load call passes weights_only=True as a literal keyword, once, with no
    # **kwargs and no pickle_module; and there is at least one (the statically checked call is
    # the one that loads). Fails until the module exists (alignment-engineer's definition of done).
    assert CONVERT_PY.is_file(), "align/edge_convert.py not delivered yet (0010 cl. 11, alignment-engineer)"
    tree = ast.parse(CONVERT_PY.read_text(encoding="utf-8"), filename=str(CONVERT_PY))
    aliases = _aliases(tree)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and _resolved(n.func, aliases) in TORCH_LOADERS]
    assert calls, "the convert module has no torch.load(..., weights_only=True) call"
    bad = [where(CONVERT_PY, c) for c in calls if not _compliant_torch_load(c, aliases)]
    assert not bad, bad


UNSAFE_NAMES = {"add_safe_globals", "safe_globals", "_weights_only_unpickler", "_get_safe_globals",
                "_get_allowed_globals"}


def test_no_weights_only_escape_hatch_anywhere():
    # SAFE-E19 (decision 3: "weights_only=False is never used"; cl. 11): in every file of src/,
    # the convert module included: no add_safe_globals / safe_globals / weights-only unpickler
    # internals; no `weights_only=` keyword other than the literal True; no `pickle_module=`;
    # no getattr(torch..., "load"); no string naming TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD
    bad = []
    for py, tree in trees():
        aliases = _aliases(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id in UNSAFE_NAMES:
                bad.append(where(py, node))
            elif isinstance(node, ast.Attribute) and node.attr in UNSAFE_NAMES:
                bad.append(where(py, node))
            elif isinstance(node, ast.alias) and (node.name.split(".")[-1] in UNSAFE_NAMES
                                                  or (node.asname or "") in UNSAFE_NAMES):
                bad.append(f"{py.relative_to(REPO)} import {node.name}")
            elif isinstance(node, ast.keyword) and node.arg == "weights_only" \
                    and not (isinstance(node.value, ast.Constant) and node.value.value is True):
                bad.append(where(py, node.value))
            elif isinstance(node, ast.keyword) and node.arg == "pickle_module":
                bad.append(where(py, node.value))
            elif isinstance(node, ast.Call) and _dotted(node.func) == "getattr" and len(node.args) >= 2 \
                    and isinstance(node.args[1], ast.Constant) and node.args[1].value == "load" \
                    and _resolved(node.args[0], aliases).split(".")[0] in {"torch", "pickle", "_pickle"}:
                bad.append(where(py, node))
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                    and "TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD" in node.value:
                bad.append(where(py, node))
    assert not bad, bad


def _imports_convert_module(py: Path, tree: ast.AST) -> list[str]:
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            hits += [where(py, node) for a in node.names if a.name.split(".")[-1] == "edge_convert"]
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[-1] == "edge_convert" \
                    or any(a.name == "edge_convert" for a in node.names):
                hits.append(where(py, node))
        elif isinstance(node, ast.Call) and _dotted(node.func) in {"importlib.import_module", "import_module",
                                                                   "__import__", "runpy.run_module", "run_module"}:
            if any(isinstance(a, ast.Constant) and isinstance(a.value, str) and "edge_convert" in a.value
                   for a in node.args):
                hits.append(where(py, node))
    return hits


def test_no_module_imports_the_convert_module():
    # SAFE-E20 (cl. 11: "the edge loader itself still loads only model.safetensors"): no file of
    # src/ other than the convert module itself imports or runs it (import statements, importlib,
    # __import__, runpy); it runs only as `python -m masked_asr_alignment.align.edge_convert`.
    # A message that merely names the command is allowed.
    bad = []
    for py, tree in trees():
        if py != CONVERT_PY:
            bad += _imports_convert_module(py, tree)
    assert not bad, bad


def test_importing_the_edge_loader_does_not_load_the_convert_module():
    # SAFE-E21 (cl. 11): in a fresh interpreter, importing align.edge (the loader) leaves the
    # convert module out of sys.modules
    import subprocess
    import sys

    code = ("import sys, masked_asr_alignment.align.edge\n"
            f"print(sorted(m for m in sys.modules if m == {CONVERT_MODULE!r}))\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    proc = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, env=env, timeout=300)
    assert proc.returncode == 0, proc.stderr[-3000:]
    assert proc.stdout.strip() == "[]", proc.stdout


PICKLE_MODULES = ("pickle", "_pickle", "cPickle", "dill", "joblib", "cloudpickle", "shelve", "marshal")


def test_no_pickle_family_import():
    # SAFE-E02 (decision 3: "nothing unpickled"; cl. 11): no pickle-family module is imported,
    # anywhere, the convert module included (it may only use torch.load(weights_only=True))
    bad = []
    for py, tree in trees():
        for node, module, name in _imports(tree):
            top = module.split(".")[0] if module else (name or "").split(".")[0]
            if top in PICKLE_MODULES:
                bad.append(where(py, node))
    assert not bad, bad


def test_tarfile_and_zipfile_only_for_fleurs_data_and_the_convert_command():
    # SAFE-E03 (decision 3: the .nemo tar is never opened by project code; cl. 11: except by the
    # convert command): tarfile is imported only in data/fleurs.py (0001 §2, the FLEURS audio
    # archives) and align/edge_convert.py; zipfile nowhere; no importlib/__import__ of either
    bad = []
    for py, tree in trees():
        for node, module, name in _imports(tree):
            top = module.split(".")[0] if module else (name or "").split(".")[0]
            if top == "zipfile" or (top == "tarfile" and py not in TARFILE_ALLOWED):
                bad.append(where(py, node))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _dotted(node.func) in {"importlib.import_module", "import_module",
                                                                     "__import__"}:
                arg = node.args[0] if node.args else None
                if isinstance(arg, ast.Constant) and arg.value in {"tarfile", "zipfile"}:
                    bad.append(where(py, node))
    assert not bad, bad


def test_numpy_load_never_allows_pickle():
    # SAFE-E04 (decision 3): no np.load(..., allow_pickle=True)
    bad = []
    for py, tree in trees():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _dotted(node.func).endswith("load"):
                for kw in node.keywords:
                    if kw.arg == "allow_pickle" and not (isinstance(kw.value, ast.Constant) and kw.value.value is False):
                        bad.append(where(py, node))
    assert not bad, bad


def test_no_nemo_import():
    # SAFE-E05 (decision 4: "no NeMo dependency"; decision 3: "no NeMo import"): no import of
    # nemo or nemo.*, and no importlib/__import__ of it
    bad = []
    for py, tree in trees():
        for node, module, name in _imports(tree):
            if module.split(".")[0] == "nemo" or (not module and name and name.split(".")[0] == "nemo"):
                bad.append(where(py, node))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _dotted(node.func) in {"importlib.import_module", "import_module",
                                                                     "__import__"}:
                arg = node.args[0] if node.args else None
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.split(".")[0] == "nemo":
                    bad.append(where(py, node))
    assert not bad, bad


def _docstring_nodes(tree: ast.AST) -> set[int]:
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                ids.add(id(body[0].value))
    return ids


PICKLE_FILE = re.compile(r"\.(nemo|ckpt|pt|pth|pkl|pickle)\b")
# cl. 11: the convert command names typhoon_asr_edge.nemo (its input and the safetensors
# `source_file`) and the inner model_weights.ckpt; nothing else
PICKLE_FILE_IN_CONVERT = re.compile(r"\.(pt|pth|pkl|pickle)\b")


def test_no_code_names_a_pickle_or_nemo_file():
    # SAFE-E06 (decision 3: the .nemo and the extracted .ckpt are not opened by project code;
    # cl. 11: except by the convert command): no string in src/ code (docstrings excepted)
    # names a .nemo, .ckpt, .pt, .pth, .pkl or .pickle file, so nothing can open one.
    # Provenance of the .nemo comes from the safetensors header and the constants, not from
    # the archive. In align/edge_convert.py only `.nemo` and `.ckpt` may be named.
    bad = []
    for py, tree in trees():
        docs = _docstring_nodes(tree)
        pattern = PICKLE_FILE_IN_CONVERT if py == CONVERT_PY else PICKLE_FILE
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                if pattern.search(node.value):
                    bad.append(f"{where(py, node)} {node.value!r}")
    assert not bad, bad


# ---- static: packaging ------------------------------------------------------------------------
def _pyproject() -> dict:
    return tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))


def _req_name(req: str) -> str:
    return re.split(r"[\s\[<>=!~;@]", req.strip(), maxsplit=1)[0].lower().replace("_", "-").replace(".", "-")


def test_pyproject_has_no_nemo():
    # SAFE-E07 (decision 4: "NeMo is never added to pyproject.toml"): no dependency, extra or
    # group names a nemo package
    p = _pyproject()
    reqs = list(p["project"].get("dependencies", []))
    for extra in p["project"].get("optional-dependencies", {}).values():
        reqs += extra
    for group in p.get("dependency-groups", {}).values():
        reqs += [r for r in group if isinstance(r, str)]
    bad = [r for r in reqs if _req_name(r).startswith("nemo")]
    assert not bad, bad


def test_lock_has_no_nemo():
    # SAFE-E08 (decision 4): uv.lock holds no nemo package
    lock = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))
    bad = [p["name"] for p in lock.get("package", []) if p["name"].lower().startswith("nemo")]
    assert not bad, bad


# ---- the loader's file checks on fake models folders --------------------------------------------
_REAL_OPEN = builtins.open


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _fake_edge_folder(root: Path, *, revision: str = E.EDGE_REVISION, tok_revision: str = E.EDGE_REVISION,
                      nemo_sha: str = E.EDGE_NEMO_SHA256) -> dict:
    """A tiny models/typhoon-asr-edge/ with a 1-tensor safetensors file and fake tokenizer bytes.

    Returns the sha256 of the three files. The .nemo is garbage that no tar reader accepts.
    """
    from safetensors.torch import save_file

    d = root / E.EDGE_DIRNAME
    (d / "tokenizer").mkdir(parents=True)
    save_file({"ctc_decoder.decoder_layers.0.bias": torch.zeros(3)}, str(d / "model.safetensors"),
              metadata={"source_repo": E.EDGE_ID, "source_revision": revision, "source_file": "typhoon_asr_edge.nemo",
                        "source_nemo_sha256": nemo_sha, "source_ckpt_sha256": E.EDGE_CKPT_SHA256,
                        "converted_by": "0010 decision 3 (one-time)", "format": "pt"})
    (d / "model_config.json").write_text(json.dumps({"sample_rate": 16000}), encoding="utf-8")
    tok = b"not a real sentencepiece model"
    (d / "tokenizer" / "tokenizer.model").write_bytes(tok)
    rec = d / ".cache" / "huggingface" / "download" / "tokenizer"
    rec.mkdir(parents=True)
    (rec / "tokenizer.model.metadata").write_text(f"{tok_revision}\n{_sha(tok)}\n1796804199.0\n", encoding="utf-8")
    # the test writes it with the unguarded open (the no_nemo_access fixture is already active)
    with _REAL_OPEN(d / "typhoon_asr_edge.nemo", "wb") as f:
        f.write(b"\x00garbage, not a tar archive\x00" * 4)
    return {
        "model.safetensors": _sha((d / "model.safetensors").read_bytes()),
        "model_config.json": _sha((d / "model_config.json").read_bytes()),
        "tokenizer/tokenizer.model": _sha(tok),
    }


def _expect(monkeypatch, shas: dict) -> None:
    """Point the expected hashes at the fake files (on constants and on align.edge if it copies them)."""
    values = {"EDGE_SAFETENSORS_SHA256": shas["model.safetensors"], "EDGE_CONFIG_SHA256": shas["model_config.json"],
              "EDGE_TOKENIZER_SHA256": shas["tokenizer/tokenizer.model"]}
    for module_name in ("constants", "align.edge"):
        m = mod(module_name)
        for name, v in values.items():
            if module_name == "constants" or hasattr(m, name):
                monkeypatch.setattr(m, name, v, raising=False)


@pytest.fixture
def no_nemo_access(monkeypatch):
    """Any attempt to open the .nemo, read a tar, torch.load or unpickle fails the test.

    Cl. 11: the loader's file checks never reach the convert command either; if the module
    exists, its entry points fail the test too. torch.serialization.load, tarfile.TarFile
    construction and pickle.Unpickler are covered as well.
    """
    real_open, real_os_open = builtins.open, os.open

    def guarded_open(file, *a, **k):
        if str(file).endswith(".nemo"):
            raise AssertionError(f"the .nemo was opened: {file}")
        return real_open(file, *a, **k)

    def guarded_os_open(path, *a, **k):
        if str(path).endswith(".nemo"):
            raise AssertionError(f"the .nemo was opened: {path}")
        return real_os_open(path, *a, **k)

    def boom(*a, **k):
        raise AssertionError("tarfile, torch.load or pickle was used by the edge loader")

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(io, "open", guarded_open)
    monkeypatch.setattr(os, "open", guarded_os_open)
    monkeypatch.setattr(tarfile, "open", boom)
    monkeypatch.setattr(tarfile.TarFile, "open", boom)
    monkeypatch.setattr(tarfile.TarFile, "__init__", boom)
    monkeypatch.setattr(torch, "load", boom)
    monkeypatch.setattr(torch.serialization, "load", boom)
    import pickle

    monkeypatch.setattr(pickle, "load", boom)
    monkeypatch.setattr(pickle, "loads", boom)
    monkeypatch.setattr(pickle, "Unpickler", boom)
    try:
        conv = mod("align.edge_convert")
    except ImportError:
        conv = None
    if conv is not None:
        for name in ("convert_nemo", "main"):
            if hasattr(conv, name):
                monkeypatch.setattr(conv, name, boom)


def test_check_edge_files_accepts_matching_files_and_never_touches_the_nemo(tmp_path, monkeypatch, no_nemo_access):
    # SAFE-E09 (decision 3): with the expected hashes pointed at a matching fake folder, the
    # check passes, returns the record, and never opens the .nemo or uses tar/torch.load/pickle
    shas = _fake_edge_folder(tmp_path)
    _expect(monkeypatch, shas)
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    rec = mod("align.edge").check_edge_files()
    assert rec["model_id"] == E.EDGE_ID
    assert rec["revision"] == E.EDGE_REVISION
    assert rec["files"] == shas


def test_check_edge_files_refuses_another_safetensors_file(tmp_path, monkeypatch, no_nemo_access):
    # SAFE-E10 (decision 3: "the sha256 of model.safetensors ... checked against constants"):
    # the real constants, a different file -> RuntimeError naming model.safetensors
    _fake_edge_folder(tmp_path)
    with pytest.raises(RuntimeError, match="model.safetensors"):
        mod("align.edge").check_edge_files(tmp_path / E.EDGE_DIRNAME)


@pytest.mark.parametrize("which", ["source_revision", "source_nemo_sha256"])
def test_check_edge_files_refuses_another_source_record(tmp_path, monkeypatch, no_nemo_access, which):
    # SAFE-E11 (decision 3: "the revision record ... checked against constants"): the
    # safetensors header must name the pinned revision and the recorded .nemo sha256
    kw = {"revision": "0" * 40} if which == "source_revision" else {"nemo_sha": "0" * 64}
    shas = _fake_edge_folder(tmp_path, **kw)
    _expect(monkeypatch, shas)
    with pytest.raises(RuntimeError):
        mod("align.edge").check_edge_files(tmp_path / E.EDGE_DIRNAME)


def test_check_edge_files_refuses_a_tokenizer_from_another_revision(tmp_path, monkeypatch, no_nemo_access):
    # SAFE-E12 (decision 3; clarification 5): the tokenizer's download record names the pin
    shas = _fake_edge_folder(tmp_path, tok_revision="1" * 40)
    _expect(monkeypatch, shas)
    with pytest.raises(RuntimeError, match="tokenizer"):
        mod("align.edge").check_edge_files(tmp_path / E.EDGE_DIRNAME)


@pytest.mark.parametrize("victim", ["model_config.json", "tokenizer/tokenizer.model"])
def test_check_edge_files_refuses_a_changed_file(tmp_path, monkeypatch, no_nemo_access, victim):
    # SAFE-E13 (decision 3; clarification 5): the config and the tokenizer are hash-checked too
    shas = _fake_edge_folder(tmp_path)
    _expect(monkeypatch, shas)
    p = tmp_path / E.EDGE_DIRNAME / victim
    p.write_bytes(p.read_bytes() + b" ")
    with pytest.raises(RuntimeError, match=Path(victim).name):
        mod("align.edge").check_edge_files(tmp_path / E.EDGE_DIRNAME)


def test_check_edge_files_refuses_a_missing_file(tmp_path, monkeypatch, no_nemo_access):
    # SAFE-E14: no model.safetensors -> FileNotFoundError (the .nemo next to it is never a fallback)
    shas = _fake_edge_folder(tmp_path)
    _expect(monkeypatch, shas)
    (tmp_path / E.EDGE_DIRNAME / "model.safetensors").unlink()
    with pytest.raises(FileNotFoundError):
        mod("align.edge").check_edge_files(tmp_path / E.EDGE_DIRNAME)


def test_load_edge_checks_the_files_first(tmp_path, monkeypatch):
    # SAFE-E15 (decision 3): load_edge runs check_edge_files before reading any weights
    # (fail fast); a failing check stops it
    edge = mod("align.edge")
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    (tmp_path / E.EDGE_DIRNAME).mkdir()

    class Sentinel(RuntimeError):
        pass

    def failing(*a, **k):
        raise Sentinel("check refused")

    monkeypatch.setattr(edge, "check_edge_files", failing)
    if hasattr(edge, "_load"):
        cache_clear = getattr(edge._load, "cache_clear", None)
        if cache_clear:
            cache_clear()
    with pytest.raises(Sentinel):
        edge.load_edge()


def test_load_edge_resolves_the_device_before_any_file(tmp_path, monkeypatch):
    # SAFE-E16 (decision 15: 0009 applies unchanged): an invalid MASKED_ASR_DEVICE stops
    # load_edge with the device ValueError before the file check runs
    edge = mod("align.edge")
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    monkeypatch.setenv("MASKED_ASR_DEVICE", "gpu")
    calls = []
    monkeypatch.setattr(edge, "check_edge_files", lambda *a, **k: calls.append(1) or {})
    with pytest.raises(ValueError, match="MASKED_ASR_DEVICE"):
        edge.load_edge()
    assert not calls


@pytest.mark.model
def test_check_edge_files_on_the_real_folder(edge_path, no_nemo_access):
    # SAFE-E17 (decision 3; models-downloaded.md §2): the real folder passes with the real
    # constants, and the .nemo beside it is not opened
    rec = mod("align.edge").check_edge_files(edge_path)
    assert rec["revision"] == E.EDGE_REVISION
    assert rec["files"] == {"model.safetensors": E.EDGE_SAFETENSORS_SHA256,
                            "model_config.json": E.EDGE_CONFIG_SHA256,
                            "tokenizer/tokenizer.model": E.EDGE_TOKENIZER_SHA256}
