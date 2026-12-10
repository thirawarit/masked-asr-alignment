"""Convert `typhoon_asr_edge.nemo` into `model.safetensors` and `model_config.json`.

Run once, offline, where the archive was downloaded:

    python -m masked_asr_alignment.align.edge_convert --nemo <path to the .nemo> --out <dir>

This is the only module of the project that opens the archive or unpickles
anything, and it unpickles only the inner checkpoint, only with
`torch.load(..., weights_only=True)`. No network access, no NeMo. No revision or
file hash is pinned; the sha256 values of the source are recorded in the header.

Steps (each refusal is a RuntimeError and writes nothing):
1. list the tar; refuse the whole archive if any member has an absolute path or a
   `..` component, is a link, or is not a regular file or a directory; refuse if
   the checkpoint, the config or the `*_tokenizer.model` member is missing or
   appears twice;
2. read (never extract to disk) only the members it needs;
3. `torch.load(..., weights_only=True)`; if it refuses, stop (never a second try);
   the result must be a flat mapping of names to tensors;
4. `yaml.safe_load` for the config;
5. write `model.safetensors` (the tensors unchanged, the source recorded in the
   header) and `model_config.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import struct
import sys
import tarfile
from pathlib import Path, PurePosixPath

import torch
import yaml

from masked_asr_alignment import constants as C

SOURCE_FILE = "typhoon_asr_edge.nemo"
CHECKPOINT_MEMBER = "model_weights.ckpt"
CONFIG_MEMBER = "model_config.yaml"
TOKENIZER_SUFFIX = "_tokenizer.model"
WEIGHTS_OUT = "model.safetensors"
CONFIG_OUT = "model_config.json"
CONVERTED_BY = "masked_asr_alignment.align.edge_convert"
# A fixed `__metadata__` key order, so the same archive always gives the same bytes.
META_ORDER = (
    "source_nemo_sha256",
    "source_file",
    "source_repo",
    "source_ckpt_sha256",
    "converted_by",
    "format",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _unsafe_reason(m: tarfile.TarInfo) -> str | None:
    p = PurePosixPath(m.name)
    if m.name.startswith(("/", "\\")) or p.is_absolute() or (len(m.name) > 1 and m.name[1] == ":"):
        return "an absolute path"
    if ".." in p.parts or ".." in PurePosixPath(m.name.replace("\\", "/")).parts:
        return "a '..' component"
    if m.issym():
        return "a symbolic link"
    if m.islnk():
        return "a hard link"
    if not (m.isfile() or m.isdir()):
        return "not a regular file or directory"
    return None


def _top_level_name(m: tarfile.TarInfo) -> str | None:
    """The member's name if it sits at the top of the archive (`./x` or `x`), else None."""
    parts = [x for x in PurePosixPath(m.name).parts if x != "."]
    return parts[0] if len(parts) == 1 else None


def _list_members(tf: tarfile.TarFile, nemo: Path) -> dict[str, tarfile.TarInfo]:
    members = tf.getmembers()
    for m in members:
        reason = _unsafe_reason(m)
        if reason is not None:
            raise RuntimeError(f"{nemo.name}: member {m.name!r} is {reason}; the whole archive is refused")
    wanted: dict[str, list[tarfile.TarInfo]] = {"checkpoint": [], "config": [], "tokenizer": []}
    for m in members:
        if not m.isfile():
            continue
        name = _top_level_name(m)
        if name == CHECKPOINT_MEMBER:
            wanted["checkpoint"].append(m)
        elif name == CONFIG_MEMBER:
            wanted["config"].append(m)
        elif name is not None and name.endswith(TOKENIZER_SUFFIX):
            wanted["tokenizer"].append(m)
    labels = {"checkpoint": CHECKPOINT_MEMBER, "config": CONFIG_MEMBER, "tokenizer": f"*{TOKENIZER_SUFFIX}"}
    out = {}
    for key, found in wanted.items():
        if not found:
            raise RuntimeError(f"{nemo.name}: no {labels[key]} member ({key}); refused")
        if len(found) > 1:
            raise RuntimeError(f"{nemo.name}: {len(found)} {labels[key]} members ({key}); refused as ambiguous")
        out[key] = found[0]
    return out


def _read(tf: tarfile.TarFile, m: tarfile.TarInfo) -> bytes:
    f = tf.extractfile(m)
    if f is None:
        raise RuntimeError(f"member {m.name!r} cannot be read")
    with f:
        data = f.read()
    if len(data) != m.size:
        raise RuntimeError(f"member {m.name!r}: read {len(data)} bytes, expected {m.size}")
    return data


def _safetensors_bytes(state: dict[str, torch.Tensor], meta: dict[str, str]) -> bytes:
    """safetensors' own bytes, with the header JSON rewritten: `__metadata__` first, keys in META_ORDER.

    safetensors 0.8 writes the metadata keys in a random order on every call; the
    rewritten header is compact JSON padded with spaces to the original length,
    so the tensor data offsets do not move.
    """
    from safetensors.torch import save

    raw = save(state, metadata=meta)
    n = struct.unpack("<Q", raw[:8])[0]
    header = json.loads(raw[8 : 8 + n])
    header.pop("__metadata__", None)
    fixed = {"__metadata__": {k: meta[k] for k in META_ORDER}, **header}
    text = json.dumps(fixed, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(text) > n:
        raise RuntimeError("the reordered safetensors header is longer than the original")
    return raw[:8] + text + b" " * (n - len(text)) + raw[8 + n :]


def convert_nemo(nemo: Path, out_dir: Path) -> dict:
    """Convert the archive `nemo` into `out_dir/model.safetensors` and `out_dir/model_config.json`.

    See the module docstring for the steps. Returns
    {"files": {"model.safetensors": sha256, "model_config.json": sha256},
     "source": {"nemo_sha256", "ckpt_sha256", "tokenizer_sha256"}, "n_tensors": int}.
    Every refusal is a RuntimeError.
    """
    nemo, out_dir = Path(nemo), Path(out_dir)
    if not nemo.is_file():
        raise RuntimeError(f"{nemo}: no such file")
    nemo_sha = _sha256_file(nemo)
    with tarfile.open(nemo, "r:") as tf:
        # 1. the listing: refuse the whole archive for any unsafe member, or a missing wanted one
        members = _list_members(tf, nemo)
        # 2. read only what is needed
        tok_sha = _sha256(_read(tf, members["tokenizer"]))
        config_bytes = _read(tf, members["config"])
        ckpt = _read(tf, members["checkpoint"])
    ckpt_sha = _sha256(ckpt)
    # 3. weights_only=True only; a refusal stops the command
    try:
        state = torch.load(io.BytesIO(ckpt), map_location="cpu", weights_only=True)
    except Exception as e:  # noqa: BLE001 - any refusal stops the command, nothing is retried
        raise RuntimeError(f"torch.load(weights_only=True) refused the checkpoint; stopping, as 0010 decision 3 "
                           f"requires (weights_only=False is never used): {e}") from e
    del ckpt
    if not isinstance(state, dict) or not state:
        raise RuntimeError(f"the checkpoint holds {type(state).__name__}, not a mapping of names to tensors")
    bad = [k for k, v in state.items() if not isinstance(k, str) or not isinstance(v, torch.Tensor)]
    if bad:
        raise RuntimeError(f"the checkpoint holds non-tensor entries: {bad[:5]}")
    # 4. the config, as plain data
    try:
        config = yaml.safe_load(config_bytes.decode("utf-8"))
    except (UnicodeDecodeError, yaml.YAMLError) as e:
        raise RuntimeError(f"{CONFIG_MEMBER} cannot be read as YAML: {e}") from e
    if not isinstance(config, dict):
        raise RuntimeError(f"{CONFIG_MEMBER} is not a mapping")
    try:
        config_json = (json.dumps(config, indent=1, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    except (TypeError, ValueError) as e:
        raise RuntimeError(f"{CONFIG_MEMBER} cannot be written as JSON: {e}") from e
    meta = {
        "source_nemo_sha256": nemo_sha,
        "source_file": SOURCE_FILE,
        "source_repo": C.EDGE_ID,
        "source_ckpt_sha256": ckpt_sha,
        "converted_by": CONVERTED_BY,
        "format": "pt",
    }
    weights = _safetensors_bytes(dict(state), meta)
    # 5. write
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in ((WEIGHTS_OUT, weights), (CONFIG_OUT, config_json)):
        with open(out_dir / name, "wb") as f:
            f.write(data)
    files = {name: _sha256_file(out_dir / name) for name in (WEIGHTS_OUT, CONFIG_OUT)}
    return {
        "files": files,
        "source": {"nemo_sha256": nemo_sha, "ckpt_sha256": ckpt_sha, "tokenizer_sha256": tok_sha},
        "n_tensors": len(state),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m masked_asr_alignment.align.edge_convert",
        description="Convert the downloaded typhoon-asr-edge archive into model.safetensors and model_config.json. "
        "Offline; no NeMo.",
    )
    parser.add_argument("--nemo", required=True, type=Path, help="path to the downloaded archive")
    parser.add_argument("--out", required=True, type=Path, help="output folder, e.g. models/typhoon-asr-edge")
    args = parser.parse_args(argv)
    try:
        rec = convert_nemo(args.nemo, args.out)
    except RuntimeError as e:
        print(f"edge_convert: refused: {e}", file=sys.stderr)
        return 1
    for name, sha in rec["files"].items():
        print(f"{sha}  {args.out / name}")
    print(f"converted {rec['n_tensors']} tensors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
