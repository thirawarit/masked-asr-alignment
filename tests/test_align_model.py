"""Model A loader and its public helpers (owner: alignment-engineer).

Public interface for evaluation-analyst (lead answer 3, Phase B of
`alignment-engineer/align-scoring-build`):
    masked_asr_alignment.align.model.models_dir() -> Path
        $MASKED_ASR_MODELS_DIR, else <repo>/models found upwards; FileNotFoundError
        if the env var names a missing folder.
    head_symbols() -> list[str]       # the head's 80 symbols; no weights loaded
    load_tokenizer()                  # Whisper fast tokenizer of the pinned encoder
    load_model_a() -> ModelA          # whisper, head, feature_extractor, tokenizer,
                                      # symbols, device; loaded once per process
All of them check the pinned revision against the `hf download` metadata
(0000: pinned revisions only) and load offline from safetensors.

The non-model tests build a tiny fake models folder; the `model` tests need the
real checkpoint and MASKED_ASR_RUN_MODEL=1.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from _helpers import VOCAB_SYMBOLS, mod

HEAD_REVISION = "da0a5a6988bc2f5fad6435632efba487e79e986c"


def model():
    return mod("align.model")


def fake_head_dir(root: Path, revision: str) -> Path:
    head = root / "typhoon-whisper-medium-ctc"
    (head / ".cache" / "huggingface" / "download").mkdir(parents=True)
    (head / "ctc_vocab.json").write_text(json.dumps({"symbols": VOCAB_SYMBOLS}, ensure_ascii=False), encoding="utf-8")
    (head / ".cache" / "huggingface" / "download" / "ctc_vocab.json.metadata").write_text(
        f"{revision}\n\"etag\"\n1700000000.0\n", encoding="utf-8"
    )
    return head


# ---- models_dir ------------------------------------------------------------------------
def test_models_dir_reads_the_env_var(tmp_path, monkeypatch):
    # MOD-01 (0002 cl. 11)
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    assert model().models_dir() == tmp_path.resolve()


def test_models_dir_rejects_a_missing_env_folder(tmp_path, monkeypatch):
    # MOD-02
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path / "nope"))
    with pytest.raises(FileNotFoundError):
        model().models_dir()


# ---- pinned revision check (hard safety rule, 0000) --------------------------------------
def test_head_symbols_accepts_the_pinned_revision(tmp_path, monkeypatch):
    # MOD-03
    fake_head_dir(tmp_path, HEAD_REVISION)
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    assert model().head_symbols() == VOCAB_SYMBOLS


def test_head_symbols_refuses_another_revision(tmp_path, monkeypatch):
    # MOD-04: a file downloaded at any other commit is refused
    fake_head_dir(tmp_path, "0" * 40)
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    with pytest.raises(RuntimeError):
        model().head_symbols()


def test_head_symbols_refuses_a_file_without_a_download_record(tmp_path, monkeypatch):
    # MOD-05: no metadata means the revision cannot be verified
    head = fake_head_dir(tmp_path, HEAD_REVISION)
    (head / ".cache" / "huggingface" / "download" / "ctc_vocab.json.metadata").unlink()
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(tmp_path))
    with pytest.raises(RuntimeError):
        model().head_symbols()


# ---- real checkpoint -----------------------------------------------------------------------
@pytest.mark.model
def test_head_symbols_real(models_path, monkeypatch):
    # MOD-06
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    assert model().head_symbols() == VOCAB_SYMBOLS


@pytest.mark.model
def test_load_tokenizer_real_is_fast(models_path, monkeypatch):
    # MOD-07: character offsets need a fast tokenizer
    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    tok = model().load_tokenizer()
    assert tok.is_fast
    assert tok.convert_tokens_to_ids("<|th|>") != tok.unk_token_id


@pytest.mark.model
def test_load_model_a_real(models_path, monkeypatch):
    # MOD-08: loaded once (cached), proj_out tied to the decoder embedding (0002 ch. 3), fp32,
    # on the device device() selects (0009 dec. 2, 9: cuda, mps or cpu; was `in ("mps", "cpu")`)
    import torch

    monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(models_path))
    m = model().load_model_a()
    assert m is model().load_model_a()
    assert m.symbols == VOCAB_SYMBOLS
    assert m.device == model().device()
    assert m.whisper.proj_out.weight.data_ptr() == m.whisper.model.decoder.embed_tokens.weight.data_ptr()
    assert next(m.whisper.parameters()).dtype == torch.float32
    assert next(m.head.parameters()).dtype == torch.float32
