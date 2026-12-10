"""0010 clarification 5 ("Add sentencepiece (Recommended)"): sentencepiece is a direct
dependency, in pyproject.toml and uv.lock; candidates are encoded with it, never by a
pure-Python re-implementation.

Owner: devops-builder (pyproject.toml, uv.lock); alignment-engineer (the import in
align/pieces.py). Static checks of the files; nothing is downloaded.

Not automated here: "the lock diff may touch only that package". qa checks it in
Phase B with `git diff <base>..<branch> -- uv.lock` (only the sentencepiece package
entry and the project's dependency lists may change).
"""

from __future__ import annotations

import ast
import importlib.util
import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _name(req: str) -> str:
    return re.split(r"[\s\[<>=!~;@]", req.strip(), maxsplit=1)[0].lower().replace("_", "-")


def _lock() -> dict:
    return tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))


def _packages(name: str) -> list[dict]:
    return [p for p in _lock().get("package", []) if p["name"] == name]


def test_sentencepiece_is_a_project_dependency():
    # SPM-01 (clarification 5: "sentencepiece is added to pyproject.toml"): a main dependency,
    # not an extra or a dev group (the pipeline needs it)
    p = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    assert "sentencepiece" in {_name(r) for r in p["project"]["dependencies"]}


def test_sentencepiece_is_locked_once_from_pypi_with_wheels_for_python_3_13():
    # SPM-02 (clarification 5: "... and uv.lock"): one locked version from PyPI, with cp313
    # wheels for the Mac (arm64) and for Linux x86_64 and aarch64 (the Docker image and a
    # server), so nothing is built from source
    pkgs = _packages("sentencepiece")
    assert len(pkgs) == 1, [p.get("version") for p in pkgs]
    pkg = pkgs[0]
    assert pkg["source"].get("registry", "").startswith("https://pypi.org/simple")
    wheels = [w["url"].rsplit("/", 1)[-1] for w in pkg.get("wheels", [])]
    cp313 = [w for w in wheels if "-cp313-" in w or "-abi3-" in w]
    assert any("macosx" in w and ("arm64" in w or "universal2" in w) for w in cp313), wheels
    assert any("manylinux" in w and "x86_64" in w for w in cp313), wheels
    assert any("manylinux" in w and "aarch64" in w for w in cp313), wheels


def test_the_locked_project_depends_on_sentencepiece():
    # SPM-03 (clarification 5): the lock's own project entry lists it
    proj = _packages("masked-asr-alignment")
    assert len(proj) == 1
    deps = {d["name"] for d in proj[0].get("dependencies", [])}
    reqs = {r["name"] for r in proj[0].get("metadata", {}).get("requires-dist", [])}
    assert "sentencepiece" in deps and "sentencepiece" in reqs


def test_sentencepiece_brings_no_other_package():
    # SPM-04 (clarification 5: "The lock diff may touch only that package"): its lock entry
    # has no dependencies of its own, so adding it adds nothing else
    pkgs = _packages("sentencepiece")
    assert pkgs and not pkgs[0].get("dependencies")


def test_sentencepiece_is_installed():
    # SPM-05 (clarification 5): `uv sync --frozen` installs it
    assert importlib.util.find_spec("sentencepiece") is not None


def test_pieces_are_encoded_with_sentencepiece():
    # SPM-06 (clarification 5: "No pure-Python re-implementation"): align/pieces.py imports
    # sentencepiece
    py = REPO / "src" / "masked_asr_alignment" / "align" / "pieces.py"
    assert py.is_file(), "align/pieces.py is missing"
    tree = ast.parse(py.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    assert "sentencepiece" in names
