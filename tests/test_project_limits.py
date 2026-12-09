"""Project limits, 0000 "Conditions on the downloads" and 0001 §9 (all builders).

Static checks over src/masked_asr_alignment/. They pass trivially on an empty
package, so they guard every later delivery.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "masked_asr_alignment"
PY_FILES = sorted(SRC.rglob("*.py"))


def trees():
    for py in PY_FILES:
        text = py.read_text(encoding="utf-8")
        yield py, text, ast.parse(text, filename=str(py))


def call_name(node: ast.Call) -> str:
    f = node.func
    if isinstance(f, ast.Attribute):
        return f.attr
    if isinstance(f, ast.Name):
        return f.id
    return ""


def where(py: Path, node: ast.AST) -> str:
    return f"{py.relative_to(SRC.parent.parent)}:{getattr(node, 'lineno', '?')}"


def test_src_package_exists():
    # LIM-00
    assert (SRC / "__init__.py").is_file()


def test_no_trust_remote_code_true():
    # LIM-01 (0000): never trust_remote_code
    bad = []
    for py, text, tree in trees():
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "trust_remote_code":
                if not (isinstance(node.value, ast.Constant) and node.value.value is False):
                    bad.append(where(py, node.value))
            if isinstance(node, ast.Dict):
                for k, v in zip(node.keys, node.values):
                    if isinstance(k, ast.Constant) and k.value == "trust_remote_code":
                        if not (isinstance(v, ast.Constant) and v.value is False):
                            bad.append(where(py, k))
        if re.search(r"trust_remote_code\s*=\s*True", text):
            bad.append(f"{py.relative_to(SRC.parent.parent)} (text match)")
    assert not bad, bad


NETWORK_INFERENCE = [
    r"\bInferenceClient\b",
    r"\bAsyncInferenceClient\b",
    r"\bInferenceApi\b",
    r"api-inference\.huggingface\.co",
    r"router\.huggingface\.co",
    r"inference\.endpoints",
    r"\bimport\s+openai\b",
    r"\bfrom\s+openai\b",
    r"\bimport\s+anthropic\b",
    r"\bfrom\s+anthropic\b",
    r"\brequests\.(post|get)\s*\(",
    r"\bhttpx\.(post|get|Client|AsyncClient)\b",
    r"\burllib\.request\b",
    r"\bhttp\.client\b",
    r"\baiohttp\b",
]


@pytest.mark.parametrize("pattern", NETWORK_INFERENCE)
def test_no_network_inference_calls(pattern):
    # LIM-02: inference runs locally; no hosted inference APIs or raw HTTP calls
    hits = [
        f"{py.relative_to(SRC.parent.parent)}:{i}"
        for py, text, _ in trees()
        for i, line in enumerate(text.splitlines(), 1)
        if re.search(pattern, line)
    ]
    assert not hits, hits


CONVERT_PY = SRC / "align" / "edge_convert.py"


def _weights_only_true(node: ast.Call) -> bool:
    kws = [k for k in node.keywords if k.arg == "weights_only"]
    return (len(kws) == 1 and isinstance(kws[0].value, ast.Constant) and kws[0].value.value is True
            and not any(k.arg is None or k.arg == "pickle_module" for k in node.keywords))


def test_no_pickle_weight_loading():
    # LIM-03 (0000): .safetensors only; no torch.load / pickle.load. The one exception is
    # 0010 clarification 11: align/edge_convert.py may call torch.load(..., weights_only=True)
    # and nothing else (SAFE-E01, E18, E19 check the details); pickle.load(s) nowhere.
    bad = []
    for py, _, tree in trees():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                f = node.func
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                    if (f.value.id, f.attr) == ("torch", "load") and py == CONVERT_PY and _weights_only_true(node):
                        continue
                    if (f.value.id, f.attr) in {("torch", "load"), ("pickle", "load"), ("pickle", "loads")}:
                        bad.append(where(py, node))
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names]
                modname = getattr(node, "module", None) or ""
                if "pickle" in names or modname == "pickle" or "dill" in names or "joblib" in names:
                    bad.append(where(py, node))
    assert not bad, bad


def test_from_pretrained_never_loads_pickle_weights():
    # LIM-04 (0000): any from_pretrained call must not opt out of safetensors
    bad = []
    for py, _, tree in trees():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and call_name(node) == "from_pretrained":
                kw = {k.arg: k.value for k in node.keywords}
                v = kw.get("use_safetensors")
                if isinstance(v, ast.Constant) and v.value is False:
                    bad.append(where(py, node))
    assert not bad, bad


def test_from_pretrained_is_offline():
    # LIM-07 (0000; hard safety rule): every from_pretrained call passes
    # local_files_only=True, so nothing is ever fetched from the Hub
    bad = []
    for py, _, tree in trees():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and call_name(node) == "from_pretrained":
                kw = {k.arg: k.value for k in node.keywords}
                v = kw.get("local_files_only")
                if not (isinstance(v, ast.Constant) and v.value is True):
                    bad.append(where(py, node))
    assert not bad, bad


def test_downloaded_standalone_align_is_never_used():
    # LIM-05 (0000): never execute the downloaded standalone_align.py
    hits = [
        str(py.relative_to(SRC.parent.parent))
        for py, text, _ in trees()
        if "standalone_align" in text
    ]
    assert not hits, hits


def test_hub_downloads_are_pinned_and_disable_xet():
    # LIM-06 (0000 pinned revisions; 0001 §9 HF_HUB_DISABLE_XET=1)
    bad = []
    for py, text, tree in trees():
        dl_calls = [
            n for n in ast.walk(tree)
            if isinstance(n, ast.Call) and call_name(n) in {"hf_hub_download", "snapshot_download"}
        ]
        for n in dl_calls:
            if "revision" not in {k.arg for k in n.keywords}:
                bad.append(f"{where(py, n)} download without revision=")
        if dl_calls and "HF_HUB_DISABLE_XET" not in text:
            bad.append(f"{py.relative_to(SRC.parent.parent)} downloads without HF_HUB_DISABLE_XET")
    assert not bad, bad
