"""0010 decision 3: after the one-time conversion, project code loads only
`model.safetensors` (and `model_config.json`); ".safetensors only, nothing
unpickled" applies again in full. Decision 4: no NeMo dependency.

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
# 0001 §2: the FLEURS audio archives are extracted with tarfile (filter="data"); nothing else may use it
TARFILE_ALLOWED = {SRC / "data" / "fleurs.py"}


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


# ---- static: src/ -----------------------------------------------------------------------------
def test_no_torch_load_in_any_form():
    # SAFE-E01 (decision 3: "project code loads only the .safetensors file"): no torch.load,
    # torch.serialization.load, torch.jit.load, or `from torch[...] import load`
    bad = []
    for py, tree in trees():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = _dotted(node.func)
                if name in {"torch.load", "torch.serialization.load", "torch.jit.load", "serialization.load"}:
                    bad.append(where(py, node))
        for node, module, name in _imports(tree):
            if module in {"torch", "torch.serialization", "torch.jit"} and name == "load":
                bad.append(where(py, node))
    assert not bad, bad


PICKLE_MODULES = ("pickle", "_pickle", "cPickle", "dill", "joblib", "cloudpickle", "shelve", "marshal")


def test_no_pickle_family_import():
    # SAFE-E02 (decision 3: "nothing unpickled"): no pickle-family module is imported
    bad = []
    for py, tree in trees():
        for node, module, name in _imports(tree):
            top = module.split(".")[0] if module else (name or "").split(".")[0]
            if top in PICKLE_MODULES:
                bad.append(where(py, node))
    assert not bad, bad


def test_tarfile_and_zipfile_only_for_fleurs_data():
    # SAFE-E03 (decision 3: the .nemo tar is never opened again): tarfile is imported only
    # in data/fleurs.py (0001 §2, the FLEURS audio archives); zipfile nowhere
    bad = []
    for py, tree in trees():
        for node, module, name in _imports(tree):
            top = module.split(".")[0]
            if top == "zipfile" or (top == "tarfile" and py not in TARFILE_ALLOWED):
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


def test_no_code_names_a_pickle_or_nemo_file():
    # SAFE-E06 (decision 3: the .nemo and the extracted .ckpt "are never opened again"): no
    # string in src/ code (docstrings excepted) names a .nemo, .ckpt, .pt, .pth, .pkl or
    # .pickle file, so nothing can open one. Provenance of the .nemo comes from the
    # safetensors header and the constants, not from the archive.
    bad = []
    for py, tree in trees():
        docs = _docstring_nodes(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                if PICKLE_FILE.search(node.value):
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
    """Any attempt to open the .nemo, read a tar, torch.load or unpickle fails the test."""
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
    monkeypatch.setattr(torch, "load", boom)
    import pickle

    monkeypatch.setattr(pickle, "load", boom)
    monkeypatch.setattr(pickle, "loads", boom)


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
