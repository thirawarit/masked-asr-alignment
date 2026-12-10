"""Score records and the run manifest, 0001 §6 and §9 (0002 change 1; PLAN-16).

- `write_score_records`: one JSON line per candidate (clip x span x candidate)
  with every raw value of 0001 §6 and both scorers' values (0002 change 1).
- `write_run_manifest`: git commit, model revisions, ε, ε_dec, the leak
  threshold and the dropped clip ids (0001 §9), plus the sha256 of each data
  manifest (PLAN-16) and any extra fields the run driver adds.
- `read_score_records` and `span_results_from_records` turn a JSONL file back
  into `metrics.SpanResult` rows, so a report can be rebuilt from the records.

Both writers create `run_dir` if needed and return the path of the file they wrote.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from masked_asr_alignment.eval.metrics import MODEL_A, SpanResult

__all__ = [
    "REQUIRED_RECORD_KEYS",
    "SCORES_FILENAME",
    "MANIFEST_FILENAME",
    "write_score_records",
    "write_run_manifest",
    "read_score_records",
    "span_results_from_records",
    "sha256_file",
]

REQUIRED_RECORD_KEYS: frozenset[str] = frozenset(
    {
        "dataset", "clip_id", "span_id", "format", "reading", "main",
        # 0001 §6 raw values
        "sum_logprob", "n_frames", "n_blank", "n_chars", "sentence_loss",
        # 0002 change 1-2, 4: both scorers per record
        "scorer", "dec_span_ce", "dec_n_tokens", "dec_sentence_ce", "dec_prior_subtracted", "bpe_cross",
    }
)

SCORES_FILENAME = "scores.jsonl"
MANIFEST_FILENAME = "run_manifest.json"

_MANIFEST_FIELDS = (
    "git_commit", "model_revisions", "eps", "eps_dec", "leak_threshold", "dropped_clip_ids", "data_manifests",
)


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, (set, frozenset)):
        return sorted(obj)
    if hasattr(obj, "item"):  # numpy / torch scalars
        return obj.item()
    raise TypeError(f"not JSON serializable: {type(obj).__name__}")


def write_score_records(run_dir: Path, records: Iterable[Mapping[str, Any]]) -> Path:
    """Write `scores.jsonl` in `run_dir`, one line per candidate record.

    Every record is checked before anything is written; a record that lacks a
    required key raises ValueError and no file is written.
    """
    rows = [dict(r) for r in records]
    for i, r in enumerate(rows):
        missing = REQUIRED_RECORD_KEYS - set(r)
        if missing:
            raise ValueError(f"record {i} ({r.get('clip_id')}/{r.get('span_id')}) lacks {sorted(missing)}")
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / SCORES_FILENAME
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, default=_json_default) + "\n")
    tmp.replace(path)
    return path


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def _setting(v: Any) -> Any:
    """A threshold as written: a float, None, or a marker string such as "unset"."""
    return v if v is None or isinstance(v, str) else float(v)


def write_run_manifest(
    run_dir: Path,
    *,
    git_commit: str,
    model_revisions: Mapping[str, str | None],
    eps: float | str,
    eps_dec: float | None,
    leak_threshold: float | str,
    dropped_clip_ids: Sequence[str],
    data_manifests: Mapping[str, Path] | None = None,
    extra: Mapping[str, Any] | None = None,
) -> Path:
    """Write `run_manifest.json` in `run_dir` (0001 §9; PLAN-16).

    `data_manifests` maps a dataset name to its clip manifest; each file is
    hashed and stored as {dataset: {"path", "sha256"}}. `extra` adds further
    fields (weights sha256, constants, exclusions, ...); it may not overwrite
    the fields above.
    """
    hashed = {
        name: {"path": str(Path(p)), "sha256": sha256_file(Path(p))} for name, p in (data_manifests or {}).items()
    }
    man: dict[str, Any] = {
        "git_commit": str(git_commit),
        "model_revisions": dict(model_revisions),
        "eps": _setting(eps),
        "eps_dec": _setting(eps_dec),
        "leak_threshold": _setting(leak_threshold),
        "dropped_clip_ids": [str(c) for c in dropped_clip_ids],
        "data_manifests": hashed,
    }
    for k, v in (extra or {}).items():
        if k in _MANIFEST_FIELDS:
            raise ValueError(f"extra field {k!r} would overwrite a manifest field")
        man[k] = v
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / MANIFEST_FILENAME
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(man, ensure_ascii=False, indent=2, default=_json_default) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def read_score_records(path: Path) -> list[dict[str, Any]]:
    """The records of a `scores.jsonl` file; ValueError if one lacks a required key."""
    out = []
    with Path(path).open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            missing = REQUIRED_RECORD_KEYS - set(r)
            if missing:
                raise ValueError(f"{path}:{lineno}: record lacks {sorted(missing)}")
            out.append(r)
    return out


_SPAN_FLAGS = ("digit_leak", "latin_adjacent", "multi_span", "single_digit", "label", "span_bpe_cross")


def span_results_from_records(records: Iterable[Mapping[str, Any]]) -> list[SpanResult]:
    """One `SpanResult` per (dataset, clip, span) from its main digit and cardinal records.

    The records must carry the span fields the run driver writes
    (`span_score`, `per_char`, `dec_mean_ce`, and the span flags
    digit_leak, latin_adjacent, multi_span, single_digit, label, span_bpe_cross).
    Variants are ignored. Raises ValueError for a span without exactly one main
    digit and one main cardinal record.
    """
    pairs: dict[tuple[str, str, str], dict[str, Mapping[str, Any]]] = {}
    for r in records:
        if not r["main"]:
            continue
        key = (r["dataset"], r["clip_id"], r["span_id"])
        slot = pairs.setdefault(key, {})
        if r["reading"] in slot:
            raise ValueError(f"{key}: two main {r['reading']!r} records")
        slot[r["reading"]] = r
    out = []
    for key, slot in pairs.items():
        if set(slot) != {"digit", "cardinal"}:
            raise ValueError(f"{key}: main readings {sorted(slot)}, need digit and cardinal")
        d, c = slot["digit"], slot["cardinal"]
        for k in ("format", "scorer", *_SPAN_FLAGS):
            if d.get(k) != c.get(k):
                raise ValueError(f"{key}: digit and cardinal records differ on {k!r}")
        out.append(
            SpanResult(
                dataset=d["dataset"],
                clip_id=d["clip_id"],
                span_id=d["span_id"],
                format=d["format"],
                span_score_digit=d["span_score"],
                span_score_cardinal=c["span_score"],
                per_char_digit=d["per_char"],
                per_char_cardinal=c["per_char"],
                sentence_loss_digit=d["sentence_loss"],
                sentence_loss_cardinal=c["sentence_loss"],
                digit_leak=bool(d["digit_leak"]),
                latin_adjacent=bool(d["latin_adjacent"]),
                multi_span=bool(d["multi_span"]),
                single_digit=bool(d["single_digit"]),
                label=d["label"],
                scorer=d["scorer"],
                dec_ce_digit=d["dec_span_ce"],
                dec_ce_cardinal=c["dec_span_ce"],
                dec_sentence_ce_digit=d["dec_sentence_ce"],
                dec_sentence_ce_cardinal=c["dec_sentence_ce"],
                dec_mean_ce_digit=d["dec_mean_ce"],
                dec_mean_ce_cardinal=c["dec_mean_ce"],
                bpe_cross=bool(d["span_bpe_cross"]),
                model=d.get("model", MODEL_A),
                per_piece_digit=d.get("per_piece"),
                per_piece_cardinal=c.get("per_piece"),
                piece_cross=bool(d.get("span_piece_cross", False)),
            )
        )
    return out
