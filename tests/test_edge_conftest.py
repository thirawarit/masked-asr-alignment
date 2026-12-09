"""0010 clarification 6b: "`conftest.models_dir()` must not depend on model A's files being
present for edge tests". Self-checks of qa's own `model` gate (tests/conftest.py).

An edge `model` item is one that takes the `edge_path` fixture; it needs
models/typhoon-asr-edge/model.safetensors. Every other `model` item is a model A item and
needs model A's folder, as before.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import conftest


class Item:
    def __init__(self, *keywords: str, fixturenames: tuple[str, ...] = ()):
        self.keywords, self.fixturenames, self.marks = set(keywords), fixturenames, []

    def add_marker(self, m):
        self.marks.append(m)


def _only(monkeypatch, tmp_path: Path, *, edge: bool, model_a: bool) -> Path:
    """A repo whose upward search finds only the given model folders; no env overrides."""
    models = tmp_path / "models"
    if edge:
        (models / conftest.EDGE_DIRNAME).mkdir(parents=True)
        (models / conftest.EDGE_DIRNAME / "model.safetensors").write_bytes(b"x")
    if model_a:
        (models / conftest.HEAD_DIRNAME).mkdir(parents=True)
        (models / conftest.HEAD_DIRNAME / "ctc_vocab.json").write_text("{}", encoding="utf-8")

    def find(relative: str):
        p = tmp_path / relative
        return p if p.exists() else None

    monkeypatch.setattr(conftest, "_find_upwards", find)
    for name in ("MASKED_ASR_MODELS_DIR", "MASKED_ASR_DEVICE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("MASKED_ASR_RUN_MODEL", "1")
    return models


def test_edge_items_run_without_model_a(monkeypatch, tmp_path):
    # SELF-E04 (clarification 6b): only models/typhoon-asr-edge/ present -> models_dir() is that
    # models folder, model_a_dir() is None; an edge `model` item is not skipped, a model A one is
    models = _only(monkeypatch, tmp_path, edge=True, model_a=False)
    assert conftest.models_dir() == models
    assert conftest.model_a_dir() is None
    assert conftest.edge_dir() == models / conftest.EDGE_DIRNAME
    edge_item, a_item, plain = Item("model", fixturenames=("edge_path",)), Item("model"), Item()
    conftest.pytest_collection_modifyitems(None, [edge_item, a_item, plain])
    assert edge_item.marks == [] and plain.marks == []
    assert [m.name for m in a_item.marks] == ["skip"]
    assert conftest.HEAD_DIRNAME in a_item.marks[0].kwargs["reason"]


def test_model_a_items_run_without_edge(monkeypatch, tmp_path):
    # SELF-E05 (clarification 6b: model A stays available): only model A present -> its items
    # run and an edge `model` item is skipped with a reason naming typhoon-asr-edge
    models = _only(monkeypatch, tmp_path, edge=False, model_a=True)
    assert conftest.models_dir() == models
    edge_item, a_item = Item("model", fixturenames=("edge_path",)), Item("model")
    conftest.pytest_collection_modifyitems(None, [edge_item, a_item])
    assert a_item.marks == []
    assert [m.name for m in edge_item.marks] == ["skip"]
    assert conftest.EDGE_DIRNAME in edge_item.marks[0].kwargs["reason"]


def test_no_models_skips_both(monkeypatch, tmp_path):
    # SELF-E06: neither folder -> models_dir() None; both kinds of `model` item skip
    _only(monkeypatch, tmp_path, edge=False, model_a=False)
    assert conftest.models_dir() is None
    items = [Item("model", fixturenames=("edge_path",)), Item("model")]
    conftest.pytest_collection_modifyitems(None, items)
    assert all([m.name for m in i.marks] == ["skip"] for i in items)


@pytest.mark.parametrize("module", ["test_edge_constants", "test_edge_loader", "test_edge_pieces",
                                    "test_edge_safety", "test_edge_convert"])
def test_every_edge_model_item_takes_edge_path(module):
    # SELF-E07: each `model` test in the edge files takes `edge_path`, so the gate treats it as
    # an edge item (else it would need model A's files)
    import importlib
    import inspect

    m = importlib.import_module(module)
    for name, fn in vars(m).items():
        if not name.startswith("test_") or not callable(fn):
            continue
        marks = {mk.name for mk in getattr(fn, "pytestmark", [])}
        if "model" in marks:
            assert "edge_path" in inspect.signature(fn).parameters, f"{module}.{name}"
