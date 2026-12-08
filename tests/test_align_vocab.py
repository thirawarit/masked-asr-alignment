"""Vocabulary assertion, 0001 §3.6 (owner: alignment-engineer).

Interface (docs/quality/catalog.md):
    masked_asr_alignment.align.vocab.VocabError(ValueError)
    load_vocab(path: str | Path) -> list[str]
        Reads "symbols" from ctc_vocab.json; raises ValueError unless there are
        exactly constants.VOCAB_SIZE (80) symbols with "<blank>" at index 0.
    encode_target(target: str, symbols: Sequence[str]) -> list[int]
        One id per character. Raises VocabError if any character is not a symbol;
        never maps to <blank> or <unk>. len(result) == len(target).
    targets_in_vocab(clip_id: str, texts: Iterable[str], symbols: Sequence[str]) -> bool
        False (and one WARNING log record naming the clip id) if any text fails.
"""

from __future__ import annotations

import json
import logging

import pytest

from _helpers import VOCAB_SYMBOLS, mod


def vocab():
    return mod("align.vocab")


def write_vocab(tmp_path, symbols):
    p = tmp_path / "ctc_vocab.json"
    p.write_text(json.dumps({"version": "1.0.0", "symbols": symbols}, ensure_ascii=False), encoding="utf-8")
    return p


def test_load_vocab_reads_80_symbols(tmp_path):
    # VOC-01
    p = write_vocab(tmp_path, VOCAB_SYMBOLS)
    assert vocab().load_vocab(p) == VOCAB_SYMBOLS


def test_load_vocab_rejects_wrong_size(tmp_path):
    # VOC-02
    p = write_vocab(tmp_path, VOCAB_SYMBOLS[:-1])
    with pytest.raises(ValueError):
        vocab().load_vocab(p)


def test_encode_target_round_trips_and_keeps_length():
    # VOC-03: character count is the same before and after lookup (§3.6)
    target = "ราคายี่สิบบาท"
    out = vocab().encode_target(target, VOCAB_SYMBOLS)
    assert len(out) == len(target)
    assert "".join(VOCAB_SYMBOLS[i] for i in out) == target
    assert 0 not in out and 1 not in out  # never <blank> / <unk>


@pytest.mark.parametrize(
    "bad",
    [
        "เด็กๆ",  # ๆ not in vocab
        "ราคา๒๐",  # Thai digits
        "กรุงเทพฯ",  # ฯ
        "เฌอ",  # ฌ
        "ทํา",  # decomposed ำ
        "iPhone",  # Latin
        "สวัสดี!",  # punctuation not in vocab
    ],
)
def test_encode_target_raises_on_out_of_vocab_characters(bad):
    # VOC-04: never drop a character silently
    v = vocab()
    with pytest.raises(v.VocabError):
        v.encode_target(bad, VOCAB_SYMBOLS)


@pytest.mark.parametrize("bad", ["ไป ที่", " ราคา", "ราคา\t", "ราคา\n"])
def test_encode_target_raises_on_whitespace(bad):
    # VOC-11 (0001 §3.5; lead answer 4): " " is a head symbol, but alignment
    # targets contain no whitespace, so it is refused like any other bad character
    v = vocab()
    with pytest.raises(v.VocabError):
        v.encode_target(bad, VOCAB_SYMBOLS)


def test_vocab_error_is_a_value_error():
    # VOC-05
    assert issubclass(vocab().VocabError, ValueError)


def test_failing_clip_is_skipped_and_logged(caplog):
    # VOC-06: a clip that fails is skipped and logged, never aligned silently
    v = vocab()
    with caplog.at_level(logging.WARNING):
        ok = v.targets_in_vocab("clip-123", ["ราคายี่สิบบาท", "ราคาๆ"], VOCAB_SYMBOLS)
    assert ok is False
    assert any("clip-123" in r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING)


def test_passing_clip_is_not_logged(caplog):
    # VOC-07
    v = vocab()
    with caplog.at_level(logging.WARNING):
        ok = v.targets_in_vocab("clip-124", ["ราคายี่สิบบาท", "ราคาสองศูนย์บาท"], VOCAB_SYMBOLS)
    assert ok is True
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


@pytest.mark.model
def test_embedded_vocab_matches_model_file(models_path):
    # VOC-08: the test copy of the vocabulary equals the pinned head's file
    data = json.loads((models_path / "typhoon-whisper-medium-ctc" / "ctc_vocab.json").read_text(encoding="utf-8"))
    assert data["symbols"] == VOCAB_SYMBOLS


@pytest.mark.model
def test_load_vocab_on_model_file(models_path):
    # VOC-09
    p = models_path / "typhoon-whisper-medium-ctc" / "ctc_vocab.json"
    assert vocab().load_vocab(p) == VOCAB_SYMBOLS


@pytest.mark.model
def test_head_config_vocab_size_is_80(models_path):
    # VOC-10
    cfg = json.loads((models_path / "typhoon-whisper-medium-ctc" / "config.json").read_text(encoding="utf-8"))
    assert cfg["vocab_size"] == 80
    assert cfg["base_frames_per_sec"] == 50.0  # 20 ms frames (§5.1)
