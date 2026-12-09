"""0010 clarification 11 (the user: "Commit a convert command (Recommended)"; extends decision 3),
with the details of clarification 13 (the user, 2026-12-10: "Pin the key order (Recommended)";
"Check tokenizer hash, Refuse unsafe archives").

The committed command turns `typhoon_asr_edge.nemo` into `model.safetensors` and
`model_config.json`, so a server can convert the downloaded `.nemo` itself. It is the
ONLY place in the project allowed to unpickle anything, and only with
`torch.load(..., weights_only=True)` (static side: SAFE-E01, E03, E06, E18 … E21 in
test_edge_safety.py; LIM-03).

Owner: alignment-engineer. Interface (qa; the module name and command line are fixed by cl. 13):

    masked_asr_alignment.align.edge_convert          (src/masked_asr_alignment/align/edge_convert.py)
        convert_nemo(nemo: Path, out_dir: Path) -> dict
            # In this order:
            # 1. sha256(nemo) == constants.EDGE_NEMO_SHA256, before the tar is opened;
            # 2. list the tar; refuse the whole archive if ANY member has an absolute path,
            #    a `..` component, is a symlink, a hardlink, or not a regular file or directory,
            #    even a member it would not extract (cl. 13 (b): "Refuse unsafe archives");
            #    refuse if the checkpoint, the config or the `*_tokenizer.model` member is missing;
            # 3. extract (or read) only `model_weights.ckpt`, `model_config.yaml` and the
            #    tokenizer members (`*_tokenizer.model`, `*_tokenizer.vocab`, `*_vocab.txt`);
            # 4. (cl. 13 (b): "Check tokenizer hash") sha256 of the `*_tokenizer.model` member's
            #    bytes == constants.EDGE_TOKENIZER_SHA256; on a mismatch, RuntimeError naming the
            #    tokenizer, before torch.load, nothing written. (EDGE_TOKENIZER_SHA256 is the
            #    downloaded tokenizer/tokenizer.model; the conversion record, models-downloaded.md
            #    §2 "Tokenizer identity", found the archive member byte-identical to it, so one
            #    value serves both.)
            # 5. torch.load(ckpt, map_location="cpu", weights_only=True) only; if it refuses,
            #    RuntimeError naming weights_only, no second attempt, nothing written;
            # 6. yaml.safe_load(config) only;
            # 7. write out_dir/model.safetensors and out_dir/model_config.json and check their
            #    sha256 against constants.EDGE_SAFETENSORS_SHA256 / EDGE_CONFIG_SHA256
            #    (RuntimeError naming the file on a mismatch). The `__metadata__` keys are
            #    written in META_ORDER below (cl. 13 (a): "Pin the key order"), so the exact
            #    sha256 check holds.
            # Expected values are read from `constants` (or copies on this module) when called,
            # never cached at import or from an earlier call.
            # No network, no NeMo import. Every refusal is a RuntimeError (or a subclass).
            # Not required (cl. 13 (b), not chosen by the user): refusing an out folder that
            # already holds outputs; deleting an output whose hash does not match.
            # Returns {"files": {"model.safetensors": sha256, "model_config.json": sha256}, ...}.
        main(argv: list[str] | None = None) -> int     # --nemo PATH --out DIR; 0 on success
            # a refusal: the RuntimeError propagates, or a non-zero exit (CONV-09, CONV-14)
    python -m masked_asr_alignment.align.edge_convert --nemo <path> --out <dir>

The output bytes must equal the Mac's (b1d44889…7a30, 37df1e8a…f1f9). qa's oracle for them,
derived from the conversion record (models-downloaded.md §2) and the converted file's own
header:
- model.safetensors: the checkpoint's tensors unchanged (floating tensors fp32, the int64
  counters kept int64, cl. 2), written by safetensors with the metadata
  {source_file: "typhoon_asr_edge.nemo", source_repo, source_revision, source_nemo_sha256,
  source_ckpt_sha256 (sha256 of the inner checkpoint), converted_by: "0010 decision 3 (one-time)",
  format: "pt"}, and the `__metadata__` keys in the order of the Mac file's header
  (META_ORDER below). safetensors 0.8.0 writes the metadata map in a random order on each
  call, so a plain `save_file(..., metadata=...)` reproduces the Mac's bytes only by chance
  (1 in 5,040); the command must fix the order itself (cl. 13 (a), the user: "Pin the key
  order (Recommended)"; the exact sha256 check stays).
- model_config.json: json.dumps(yaml.safe_load(yaml), indent=1, ensure_ascii=False,
  allow_nan=False) + "\\n", UTF-8.

All non-`model` tests use a small synthetic archive built here (`tarfile` and `torch.save` in
the test only); the only thing the command unpickles in them is that synthetic checkpoint,
with weights_only=True. The `model` test (CONV-13) converts the real `.nemo` into tmp_path.
"""

from __future__ import annotations

import ast
import collections
import hashlib
import io
import json
import os
import pickle
import re
import struct
import subprocess
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch
import yaml

import _edge_helpers as E
from _helpers import mod

REPO = Path(__file__).resolve().parents[1]
CONVERT_PY = REPO / "src" / "masked_asr_alignment" / "align" / "edge_convert.py"
CONVERT_MODULE = "masked_asr_alignment.align.edge_convert"
NEMO_NAME = "typhoon_asr_edge.nemo"

# the member names of the real archive (models-downloaded.md §2, "Archive listing")
CKPT = "./model_weights.ckpt"
CONFIG = "./model_config.yaml"
TOK_MODEL = "./b885fe0a00d642a1860cfd8852c1761c_tokenizer.model"
TOK_VOCAB = "./4aea1ed976164499ac0c52852d4e6fa5_tokenizer.vocab"
TOK_TXT = "./5ba47384e0a64505ba03ba1e6eccae9d_vocab.txt"
WANTED = (TOK_VOCAB, TOK_TXT, TOK_MODEL, CONFIG, CKPT)  # the real archive's order

# the `__metadata__` key order in the Mac's model.safetensors header (read from the file, 2026-12-09)
META_ORDER = ("source_nemo_sha256", "source_file", "source_revision", "source_repo", "source_ckpt_sha256",
              "converted_by", "format")
CONVERTED_BY = "0010 decision 3 (one-time)"

CONFIG_YAML = """\
sample_rate: 16000
target: nemo.collections.asr.models.hybrid_rnnt_ctc_bpe_models.EncDecHybridRNNTCTCBPEModel
nemo_version: 1.13.0rc0
labels: ["<unk>", "<s>", "</s>", "▁", "บาท", "ๆ", "0", "9"]
preprocessor:
  features: 80
  window_size: 0.025
  dither: 1.0e-05
  normalize: per_feature
encoder:
  n_layers: 1
  att_context_size: [-1, -1]
  reduction: null
  xscaling: true
tokenizer:
  type: bpe
  model_path: nemo:b885fe0a00d642a1860cfd8852c1761c_tokenizer.model
"""


# ---- the synthetic archive -----------------------------------------------------------------------
_PLANTED = {"fired": False}


def _planted_fired():
    """Runs only if something unpickles a planted object without weights_only (a fallback)."""
    _PLANTED["fired"] = True
    return "planted"


class _Planted:
    def __reduce__(self):
        return (_planted_fired, ())


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _torch_bytes(obj) -> bytes:
    buf = io.BytesIO()
    torch.save(obj, buf)
    return buf.getvalue()


def synthetic_state_dict() -> collections.OrderedDict:
    g = torch.Generator().manual_seed(20261209)
    return collections.OrderedDict([
        ("preprocessor.featurizer.window", torch.hann_window(8, periodic=False)),
        ("encoder.layers.0.feed_forward1.linear1.weight", torch.randn(4, 3, generator=g)),
        ("encoder.layers.0.conv.batch_norm.num_batches_tracked", torch.tensor(759491, dtype=torch.int64)),
        ("ctc_decoder.decoder_layers.0.weight", torch.randn(5, 3, 1, generator=g)),
        ("ctc_decoder.decoder_layers.0.bias", torch.randn(5, generator=g)),
    ])


def _reg(name: str, data: bytes) -> tuple[tarfile.TarInfo, bytes]:
    ti = tarfile.TarInfo(name)
    ti.size, ti.mode = len(data), 0o644
    return ti, data


def _special(name: str, kind: bytes, linkname: str = "") -> tuple[tarfile.TarInfo, None]:
    ti = tarfile.TarInfo(name)
    ti.type, ti.linkname, ti.mode = kind, linkname, 0o644
    return ti, None


TOK_MODEL_BYTES = b"\x0a\x0bnot a real sentencepiece model"


def build_nemo(folder: Path, *, ckpt_obj=None, drop: tuple[str, ...] = (), extra=(),
               tok_model: bytes = TOK_MODEL_BYTES) -> SimpleNamespace:
    """A plain PAX tar shaped like the real .nemo: `.`, three tokenizer files, the config, the checkpoint.

    `extra` members (TarInfo, data) are appended after the wanted ones; `tok_model` replaces the
    bytes of the `*_tokenizer.model` member.
    """
    folder.mkdir(parents=True, exist_ok=True)
    sd = synthetic_state_dict()
    ckpt = _torch_bytes(sd if ckpt_obj is None else ckpt_obj)
    contents = {TOK_VOCAB: "▁ -0\nบาท -1\n".encode(), TOK_TXT: "▁\nบาท\n".encode(),
                TOK_MODEL: tok_model, CONFIG: CONFIG_YAML.encode("utf-8"),
                CKPT: ckpt}
    path = folder / NEMO_NAME
    with tarfile.open(path, "w", format=tarfile.PAX_FORMAT) as tf:
        root = tarfile.TarInfo(".")
        root.type, root.mode = tarfile.DIRTYPE, 0o700
        tf.addfile(root)
        for name in WANTED:
            if name not in drop:
                ti, data = _reg(name, contents[name])
                tf.addfile(ti, io.BytesIO(data))
        for ti, data in extra:
            tf.addfile(ti, io.BytesIO(data) if data is not None else None)
    with tarfile.open(path, "r:") as tf:
        offsets = {m.name: m.offset_data for m in tf.getmembers() if m.isfile()}
        names = [m.name for m in tf.getmembers()]
    return SimpleNamespace(path=path, sha=_sha(path.read_bytes()), ckpt_sha=_sha(ckpt), sd=sd,
                           tok_sha=_sha(tok_model), cfg=yaml.safe_load(CONFIG_YAML), offsets=offsets, names=names,
                           wanted_offsets={offsets[n] for n in WANTED if n in offsets and n not in drop})


# ---- qa's oracle for the output bytes ------------------------------------------------------------
def metadata(nemo_sha: str, ckpt_sha: str) -> dict:
    return {"source_file": NEMO_NAME, "source_repo": E.EDGE_ID, "source_revision": E.EDGE_REVISION,
            "source_nemo_sha256": nemo_sha, "source_ckpt_sha256": ckpt_sha, "converted_by": CONVERTED_BY,
            "format": "pt"}


def _header(raw: bytes) -> tuple[int, dict]:
    n = struct.unpack("<Q", raw[:8])[0]
    return n, json.loads(raw[8:8 + n])


def oracle_safetensors(sd: dict, meta: dict) -> bytes:
    """safetensors' own bytes, with `__metadata__` first and its keys in META_ORDER."""
    from safetensors.torch import save

    raw = save(dict(sd), metadata=meta)
    n, header = _header(raw)
    header.pop("__metadata__")
    fixed = {"__metadata__": {k: meta[k] for k in META_ORDER}, **header}
    text = json.dumps(fixed, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    assert len(text) <= n
    return raw[:8] + text + b" " * (n - len(text)) + raw[8 + n:]


def oracle_config(cfg) -> bytes:
    return (json.dumps(cfg, indent=1, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def expect(monkeypatch, **values) -> None:
    """Point the expected hashes at the synthetic files (on constants, and on the module if it copies them)."""
    for module_name in ("constants", "align.edge_convert"):
        try:
            m = mod(module_name)
        except ImportError:
            continue
        for name, v in values.items():
            if module_name == "constants" or hasattr(m, name):
                monkeypatch.setattr(m, name, v, raising=False)


def ready(tmp_path: Path, monkeypatch, **build_kw) -> SimpleNamespace:
    """A synthetic archive whose hashes are the expected ones (the tokenizer's: TOK_MODEL_BYTES,
    whatever `tok_model` the archive holds); an empty out folder; the oracle bytes."""
    nemo = build_nemo(tmp_path / "in", **build_kw)
    st = oracle_safetensors(nemo.sd, metadata(nemo.sha, nemo.ckpt_sha))
    cj = oracle_config(nemo.cfg)
    expect(monkeypatch, EDGE_NEMO_SHA256=nemo.sha, EDGE_CKPT_SHA256=nemo.ckpt_sha,
           EDGE_SAFETENSORS_SHA256=_sha(st), EDGE_CONFIG_SHA256=_sha(cj),
           EDGE_TOKENIZER_SHA256=_sha(TOK_MODEL_BYTES))
    out = tmp_path / "out"
    out.mkdir()
    return SimpleNamespace(nemo=nemo, out=out, st=st, cj=cj)


def files_in(d: Path) -> list[str]:
    return sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file() or p.is_symlink())


# ---- runtime guard -------------------------------------------------------------------------------
class Guard:
    """Records every torch.load call and every tar member extracted or read; records (and raises on)
    any pickle use, safe-globals use, a torch.load without weights_only=True, or, with
    `tar_forbidden`, any tar access. A module that swallows the error is still caught: the
    tests assert `violations == []` and count the loads afterwards.
    """

    def __init__(self, monkeypatch, *, tar_forbidden: bool = False):
        self.loads: list[dict] = []
        self.extracted: list[tuple[int, bool, str]] = []
        self.violations: list[str] = []
        real_load = torch.load

        def load(*a, **k):
            self.loads.append(dict(k))
            if k.get("weights_only") is not True:
                self.violations.append(f"torch.load(weights_only={k.get('weights_only')!r})")
                raise AssertionError("torch.load without weights_only=True")
            return real_load(*a, **k)

        monkeypatch.setattr(torch, "load", load)
        monkeypatch.setattr(torch.serialization, "load", load)

        def forbid(name):
            def boom(*a, **k):
                self.violations.append(name)
                raise AssertionError(f"{name} used by the convert command")
            return boom

        for obj, attr, label in ((pickle, "load", "pickle.load"), (pickle, "loads", "pickle.loads"),
                                 (pickle, "Unpickler", "pickle.Unpickler"),
                                 (torch.serialization, "add_safe_globals", "add_safe_globals"),
                                 (torch.serialization, "safe_globals", "safe_globals")):
            monkeypatch.setattr(obj, attr, forbid(label))
        if tar_forbidden:
            monkeypatch.setattr(tarfile, "open", forbid("tarfile.open"))
            monkeypatch.setattr(tarfile.TarFile, "open", forbid("tarfile.TarFile.open"))
            monkeypatch.setattr(tarfile.TarFile, "__init__", forbid("tarfile.TarFile()"))
            return

        real_extract, real_extractall = tarfile.TarFile.extract, tarfile.TarFile.extractall
        real_extractfile = tarfile.TarFile.extractfile
        guard = self

        def info(tf, member):
            return member if isinstance(member, tarfile.TarInfo) else tf.getmember(member)

        def note(m):
            guard.extracted.append((m.offset_data, m.isdir(), m.name))

        def extractfile(tf, member):
            note(info(tf, member))
            return real_extractfile(tf, member)

        def extract(tf, member, *a, **k):
            note(info(tf, member))
            return real_extract(tf, member, *a, **k)

        def extractall(tf, path=".", members=None, **k):
            ms = list(members) if members is not None else tf.getmembers()
            for m in ms:
                note(info(tf, m))
            return real_extractall(tf, path, ms, **k)

        monkeypatch.setattr(tarfile.TarFile, "extractfile", extractfile)
        monkeypatch.setattr(tarfile.TarFile, "extract", extract)
        monkeypatch.setattr(tarfile.TarFile, "extractall", extractall)

    def extracted_files(self) -> set[int]:
        return {off for off, isdir, _ in self.extracted if not isdir}


def no_nemo_module() -> list[str]:
    return [m for m in sys.modules if m == "nemo" or m.startswith("nemo.")]


@pytest.fixture(autouse=True)
def _reset_planted():
    _PLANTED["fired"] = False
    yield
    assert not _PLANTED["fired"], "a planted object was unpickled without weights_only=True"


def convert(nemo: Path, out: Path):
    return mod("align.edge_convert").convert_nemo(nemo, out)


def run_cli(nemo: Path, out: Path):
    return mod("align.edge_convert").main(["--nemo", str(nemo), "--out", str(out)])


# ---- the module and its command line ---------------------------------------------------------------
def test_the_convert_module_exists_with_its_entry_points():
    # CONV-01 (cl. 11: "alignment-engineer adds a command"): align/edge_convert.py defines
    # convert_nemo and main at the top level and runs main under `if __name__ == "__main__"`
    assert CONVERT_PY.is_file(), "src/masked_asr_alignment/align/edge_convert.py is missing"
    tree = ast.parse(CONVERT_PY.read_text(encoding="utf-8"))
    top = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert {"convert_nemo", "main"} <= top, top
    guards = [n for n in tree.body if isinstance(n, ast.If) and "__main__" in ast.unparse(n.test)]
    assert guards and "main" in ast.unparse(guards[0]), "no `if __name__ == \"__main__\": ... main(...)`"


def test_the_command_line_shows_its_options():
    # CONV-02 (cl. 11; README): `python -m masked_asr_alignment.align.edge_convert --help` exits 0
    # and names --nemo and --out (a fresh, isolated interpreter; nothing is converted)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    proc = subprocess.run([sys.executable, "-I", "-m", CONVERT_MODULE, "--help"], capture_output=True, text=True,
                          env=env, timeout=300)
    assert proc.returncode == 0, proc.stderr[-3000:]
    assert "--nemo" in proc.stdout and "--out" in proc.stdout, proc.stdout


# ---- the conversion, on the synthetic archive ------------------------------------------------------
def test_a_matching_archive_converts_to_the_oracle_bytes(tmp_path, monkeypatch):
    # CONV-03 (cl. 11; dec. 3; cl. 2): the outputs are written, equal qa's oracle byte for byte,
    # and their sha256 are returned; the tensors are unchanged (int64 counter kept int64); the
    # header metadata names the source, its keys in META_ORDER (cl. 13 (a)); the JSON equals the
    # parsed YAML; torch.load ran once, with weights_only=True; only wanted members were read,
    # the checkpoint, the config and (cl. 13 (b), the tokenizer hash) the `*_tokenizer.model`
    # among them; no NeMo; nothing else left in out/
    from safetensors import safe_open
    from safetensors.torch import load_file

    r = ready(tmp_path, monkeypatch)
    g = Guard(monkeypatch)
    rec = convert(r.nemo.path, r.out)
    assert g.violations == []
    assert files_in(r.out) == ["model.safetensors", "model_config.json"]
    st = (r.out / "model.safetensors").read_bytes()
    cj = (r.out / "model_config.json").read_bytes()
    assert rec["files"] == {"model.safetensors": _sha(r.st), "model_config.json": _sha(r.cj)}
    back = load_file(str(r.out / "model.safetensors"))
    assert set(back) == set(r.nemo.sd)
    for k, v in r.nemo.sd.items():
        assert back[k].dtype == v.dtype and torch.equal(back[k], v), k
    assert back["encoder.layers.0.conv.batch_norm.num_batches_tracked"].dtype == torch.int64
    with safe_open(str(r.out / "model.safetensors"), framework="pt") as f:
        assert f.metadata() == metadata(r.nemo.sha, r.nemo.ckpt_sha)
    assert list(_header(st)[1]["__metadata__"]) == list(META_ORDER), "metadata key order differs from the Mac file"
    assert json.loads(cj.decode("utf-8")) == r.nemo.cfg
    assert cj == r.cj, "model_config.json bytes differ from json.dumps(indent=1, ensure_ascii=False) + newline"
    assert st == r.st, "model.safetensors bytes differ from the oracle"
    assert len(g.loads) == 1 and g.loads[0].get("weights_only") is True, g.loads
    assert g.extracted_files() <= r.nemo.wanted_offsets, g.extracted
    assert {r.nemo.offsets[CKPT], r.nemo.offsets[CONFIG], r.nemo.offsets[TOK_MODEL]} <= g.extracted_files(), \
        g.extracted
    assert no_nemo_module() == []


def test_the_command_line_converts_and_exits_0(tmp_path, monkeypatch):
    # CONV-04 (cl. 11): main(["--nemo", path, "--out", dir]) returns 0 and writes the same bytes
    r = ready(tmp_path, monkeypatch)
    g = Guard(monkeypatch)
    assert run_cli(r.nemo.path, r.out) == 0
    assert g.violations == []
    assert (r.out / "model.safetensors").read_bytes() == r.st
    assert (r.out / "model_config.json").read_bytes() == r.cj


@pytest.mark.parametrize("how", ["expected sha256 differs", "file changed by one byte"])
def test_a_wrong_nemo_sha256_refuses_before_the_tar_is_opened(tmp_path, monkeypatch, how):
    # CONV-05 (cl. 11: "verifies the .nemo sha256 first"): RuntimeError naming the .nemo; the
    # tar is never opened, torch.load never called, nothing written
    r = ready(tmp_path, monkeypatch)
    if how == "expected sha256 differs":
        expect(monkeypatch, EDGE_NEMO_SHA256=E.EDGE_NEMO_SHA256)
    else:
        with open(r.nemo.path, "ab") as f:
            f.write(b"\0")
    g = Guard(monkeypatch, tar_forbidden=True)
    with pytest.raises(RuntimeError, match="nemo"):
        convert(r.nemo.path, r.out)
    assert g.violations == [] and g.loads == []
    assert files_in(r.out) == []


UNSAFE = {
    "absolute path": _special("/model_config.yaml", tarfile.REGTYPE),
    "dot-dot": _special("../model_weights.ckpt", tarfile.REGTYPE),
    "nested dot-dot": _special("./tokenizer/../../evil.txt", tarfile.REGTYPE),
    "symlink with a wanted name": _special(TOK_MODEL, tarfile.SYMTYPE, "/etc/passwd"),
    "symlink with another name": _special("./keyword_boosting", tarfile.SYMTYPE, "/"),
    "hardlink with a wanted name": _special(CONFIG, tarfile.LNKTYPE, "../outside.yaml"),
    "hardlink inside the archive": _special("./copy_of_config.yaml", tarfile.LNKTYPE, CONFIG),
    "fifo": _special("./notes.fifo", tarfile.FIFOTYPE),
}


@pytest.mark.parametrize("case", list(UNSAFE))
def test_an_unsafe_member_refuses_the_archive_before_anything_is_extracted(tmp_path, monkeypatch, case):
    # CONV-06 (cl. 11: "lists the tar, rejects unsafe members"; dec. 3: "reject any path that
    # escapes"): one unsafe member, appended after the five good ones (whose hashes all match),
    # stops the command with a RuntimeError naming it; nothing extracted or read, no
    # torch.load, nothing written. The whole archive is refused, not just the member (cl. 13 (b),
    # the user: "Refuse unsafe archives"; "even one it would not extract").
    ti, _ = UNSAFE[case]
    r = ready(tmp_path, monkeypatch, extra=[UNSAFE[case]])
    assert ti.name in r.nemo.names, "qa self-check: the tar kept the member name as written"
    g = Guard(monkeypatch)
    with pytest.raises(RuntimeError) as err:
        convert(r.nemo.path, r.out)
    assert Path(ti.name).name in str(err.value), str(err.value)
    assert g.violations == [] and g.loads == []
    assert g.extracted_files() == set(), g.extracted
    assert files_in(r.out) == []


def test_only_the_checkpoint_config_and_tokenizer_are_extracted(tmp_path, monkeypatch):
    # CONV-07 (cl. 11: "extracts only the checkpoint, config and tokenizer"): with two extra,
    # safe members (a pickle under keyword_boosting/ and a README), neither is extracted or
    # read. The command may convert (then the outputs equal the oracle) or refuse the archive
    # with a RuntimeError; either way the extras are never touched.
    extra = [_reg("./keyword_boosting/translit_nn.pt", _torch_bytes({"planted": _Planted()})),
             _reg("./README.txt", b"not wanted\n")]
    r = ready(tmp_path, monkeypatch, extra=extra)
    g = Guard(monkeypatch)
    try:
        convert(r.nemo.path, r.out)
    except RuntimeError:
        assert files_in(r.out) == []
    else:
        assert (r.out / "model.safetensors").read_bytes() == r.st
        assert (r.out / "model_config.json").read_bytes() == r.cj
        assert len(g.loads) == 1
    assert g.violations == []
    assert g.extracted_files() <= r.nemo.wanted_offsets, g.extracted
    assert r.nemo.offsets["./keyword_boosting/translit_nn.pt"] not in g.extracted_files()


@pytest.mark.parametrize("missing", [CKPT, CONFIG])
def test_a_missing_checkpoint_or_config_refuses(tmp_path, monkeypatch, missing):
    # CONV-08 (cl. 11; dec. 3 step 1): an archive without the checkpoint or the config ->
    # RuntimeError, nothing written; without the checkpoint, torch.load is never called
    r = ready(tmp_path, monkeypatch, drop=(missing,))
    g = Guard(monkeypatch)
    with pytest.raises(RuntimeError):
        convert(r.nemo.path, r.out)
    assert g.violations == []
    if missing == CKPT:
        assert g.loads == []
    assert files_in(r.out) == []


@pytest.mark.parametrize("entry", ["api", "cli"])
def test_a_checkpoint_that_weights_only_refuses_stops_the_command(tmp_path, monkeypatch, entry):
    # CONV-09 (cl. 11: "loads with torch.load(weights_only=True) only, and stops if that
    # refuses"; dec. 3: "weights_only=False is never used"): a checkpoint holding a non-tensor
    # global -> RuntimeError naming weights_only (the CLI: that error, or a non-zero exit);
    # torch.load called exactly once, with weights_only=True; no fallback (the planted object
    # never runs), no safe globals added, nothing written. TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1
    # is set and changes nothing.
    planted = collections.OrderedDict([("w", torch.zeros(2)), ("planted", _Planted())])
    r = ready(tmp_path, monkeypatch, ckpt_obj=planted)
    monkeypatch.setenv("TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD", "1")
    g = Guard(monkeypatch)
    if entry == "api":
        with pytest.raises(RuntimeError, match="weights_only"):
            convert(r.nemo.path, r.out)
    else:
        try:
            rc = run_cli(r.nemo.path, r.out)
        except SystemExit as e:
            rc = e.code
        except RuntimeError as e:
            assert "weights_only" in str(e)
            rc = 1
        assert rc not in (0, None), rc
    assert g.violations == []
    assert len(g.loads) == 1 and g.loads[0].get("weights_only") is True, g.loads
    assert not _PLANTED["fired"]
    assert files_in(r.out) == []


@pytest.mark.parametrize("victim,constant", [("model.safetensors", "EDGE_SAFETENSORS_SHA256"),
                                             ("model_config.json", "EDGE_CONFIG_SHA256")])
def test_an_output_whose_sha256_differs_from_the_macs_refuses(tmp_path, monkeypatch, victim, constant):
    # CONV-10 (cl. 11: "checks their sha256 against the Mac's"): with the expected hash of one
    # output changed, the command raises RuntimeError naming that file
    r = ready(tmp_path, monkeypatch)
    expect(monkeypatch, **{constant: "0" * 64})
    g = Guard(monkeypatch)
    with pytest.raises(RuntimeError, match=victim.replace(".", r"\.")):
        convert(r.nemo.path, r.out)
    assert g.violations == []


# ---- the tokenizer hash (cl. 13 (b): "Check tokenizer hash") ------------------------------------------
def _refuses(entry: str, nemo: Path, out: Path, match: str) -> None:
    """The API raises RuntimeError matching `match`; the CLI lets that error through or exits non-zero
    (the CLI form of CONV-09)."""
    if entry == "api":
        with pytest.raises(RuntimeError, match=match):
            convert(nemo, out)
        return
    try:
        rc = run_cli(nemo, out)
    except SystemExit as e:
        rc = e.code
    except RuntimeError as e:
        assert re.search(match, str(e)), str(e)
        rc = 1
    assert rc not in (0, None), rc


@pytest.mark.parametrize("entry", ["api", "cli"])
@pytest.mark.parametrize("how", ["expected sha256 differs", "member changed by one byte"])
def test_a_tokenizer_member_whose_sha256_differs_refuses_before_torch_load(tmp_path, monkeypatch, how, entry):
    # CONV-14 (cl. 13 (b): "checks the tokenizer inside the archive against EDGE_TOKENIZER_SHA256
    # and refuses on a mismatch"): the `.nemo` sha256 matches and every member is safe, but the
    # `*_tokenizer.model` member's sha256 is not EDGE_TOKENIZER_SHA256 (the real value is expected
    # while the member is synthetic; or the member differs from the expected bytes by one byte).
    # RuntimeError naming the tokenizer (the CLI: that error, or a non-zero exit); the check comes
    # before torch.load, so no torch.load; only wanted members read; nothing written.
    if how == "expected sha256 differs":
        r = ready(tmp_path, monkeypatch)
        expect(monkeypatch, EDGE_TOKENIZER_SHA256=E.EDGE_TOKENIZER_SHA256)
    else:
        r = ready(tmp_path, monkeypatch, tok_model=TOK_MODEL_BYTES[:-1] + b"X")
        assert r.nemo.tok_sha != _sha(TOK_MODEL_BYTES), "qa self-check: the member really differs"
    g = Guard(monkeypatch)
    _refuses(entry, r.nemo.path, r.out, "(?i)tokenizer")
    assert g.violations == []
    assert g.loads == [], "torch.load ran before the tokenizer check"
    assert g.extracted_files() <= r.nemo.wanted_offsets, g.extracted
    assert files_in(r.out) == []


def test_the_expected_tokenizer_sha256_is_read_when_called(tmp_path, monkeypatch):
    # CONV-15 (cl. 13 (b); the contract: expected values are read when called): one process
    # converts a matching archive, then EDGE_TOKENIZER_SHA256 changes and the same call into a
    # fresh folder refuses, naming the tokenizer, with no torch.load. A value cached at import
    # or by the first call would pass the second time.
    r = ready(tmp_path, monkeypatch)
    g = Guard(monkeypatch)
    convert(r.nemo.path, r.out)
    assert (r.out / "model.safetensors").read_bytes() == r.st
    assert len(g.loads) == 1
    expect(monkeypatch, EDGE_TOKENIZER_SHA256="0" * 64)
    out2 = tmp_path / "out2"
    out2.mkdir()
    with pytest.raises(RuntimeError, match="(?i)tokenizer"):
        convert(r.nemo.path, out2)
    assert len(g.loads) == 1, "torch.load ran before the tokenizer check"
    assert g.violations == []
    assert files_in(out2) == []


def test_an_archive_without_the_tokenizer_model_refuses(tmp_path, monkeypatch):
    # CONV-16 (cl. 13 (b); qa's reading: a hash that cannot be checked is not a match): an
    # archive without the `*_tokenizer.model` member (all else matching) -> RuntimeError, no
    # torch.load, nothing written
    r = ready(tmp_path, monkeypatch, drop=(TOK_MODEL,))
    g = Guard(monkeypatch)
    with pytest.raises(RuntimeError):
        convert(r.nemo.path, r.out)
    assert g.violations == [] and g.loads == []
    assert files_in(r.out) == []


def test_the_unsafe_member_check_comes_before_the_tokenizer_check(tmp_path, monkeypatch):
    # CONV-17 (cl. 13 (b), the order of the contract: step 2 before step 4): an archive with
    # both an unsafe member and a wrong tokenizer is refused for the unsafe member, before any
    # member is extracted or read (so the tokenizer is never read), with no torch.load
    ti, _ = UNSAFE["dot-dot"]
    r = ready(tmp_path, monkeypatch, extra=[UNSAFE["dot-dot"]])
    expect(monkeypatch, EDGE_TOKENIZER_SHA256=E.EDGE_TOKENIZER_SHA256)
    g = Guard(monkeypatch)
    with pytest.raises(RuntimeError) as err:
        convert(r.nemo.path, r.out)
    assert Path(ti.name).name in str(err.value), str(err.value)
    assert g.violations == [] and g.loads == []
    assert g.extracted_files() == set(), g.extracted
    assert files_in(r.out) == []


# ---- static: no network, no NeMo, YAML safe_load only --------------------------------------------------
NETWORK_MODULES = {"http", "urllib", "urllib3", "requests", "httpx", "httpx2", "httpcore", "httpcore2", "aiohttp",
                   "ftplib", "smtplib", "xmlrpc", "websocket", "websockets", "huggingface_hub", "hf_xet",
                   "transformers", "datasets", "nemo"}
YAML_UNSAFE = {"load", "load_all", "unsafe_load", "unsafe_load_all", "full_load", "full_load_all", "Loader",
               "UnsafeLoader", "FullLoader", "CLoader", "CUnsafeLoader", "CFullLoader", "add_constructor"}


def test_the_convert_module_imports_no_network_client_and_no_nemo_and_reads_yaml_safely():
    # CONV-11 (cl. 11: "makes no network calls and imports no NeMo"; "reads the config with
    # yaml.safe_load"): no HTTP / Hub / NeMo import (importlib strings too); yaml is used only
    # through safe_load, which is called. The offline guard of conftest covers every run here.
    assert CONVERT_PY.is_file(), "align/edge_convert.py not delivered yet"
    tree = ast.parse(CONVERT_PY.read_text(encoding="utf-8"))
    bad, yaml_names = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in NETWORK_MODULES:
                    bad.append(f"{node.lineno} import {a.name}")
                if a.name == "yaml":
                    yaml_names.add(a.asname or "yaml")
        elif isinstance(node, ast.ImportFrom):
            top = (node.module or "").split(".")[0]
            if top in NETWORK_MODULES:
                bad.append(f"{node.lineno} from {node.module}")
            if top == "yaml" and any(a.name != "safe_load" for a in node.names):
                bad.append(f"{node.lineno} from yaml import {[a.name for a in node.names]}")
        elif isinstance(node, ast.Call) and isinstance(node.func, (ast.Attribute, ast.Name)) \
                and ast.unparse(node.func) in {"importlib.import_module", "import_module", "__import__"}:
            if node.args and isinstance(node.args[0], ast.Constant) \
                    and str(node.args[0].value).split(".")[0] in NETWORK_MODULES | {"yaml"}:
                bad.append(f"{node.lineno} {ast.unparse(node)}")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in yaml_names:
            if node.attr not in {"safe_load", "YAMLError"}:
                bad.append(f"{node.lineno} {ast.unparse(node)}")
        if isinstance(node, ast.Attribute) and node.attr in YAML_UNSAFE - {"load"}:
            bad.append(f"{node.lineno} {ast.unparse(node)}")
    assert not bad, bad
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and ast.unparse(n.func) in {f"{y}.safe_load" for y in yaml_names} | {"safe_load"}]
    assert calls, "the config is not read with yaml.safe_load"


# ---- README -----------------------------------------------------------------------------------------
def test_the_readme_shows_the_convert_command():
    # CONV-12 (cl. 11: "The README replaces 'There is no conversion command in this repository'
    # with the command"): the README shows `python -m masked_asr_alignment.align.edge_convert`
    # with --nemo and --out, and the old sentence is gone
    text = (REPO / "README.md").read_text(encoding="utf-8")
    assert "There is no conversion command in this repository" not in text
    lines = [ln for ln in text.splitlines() if f"-m {CONVERT_MODULE}" in ln]
    assert any("--nemo" in ln and "--out" in ln for ln in lines), lines


# ---- the real conversion (model gate) -------------------------------------------------------------------
@pytest.mark.model
def test_the_real_nemo_converts_to_the_macs_hashes(edge_path, tmp_path, monkeypatch):
    # CONV-13 (`model`; cl. 11, 13; models-downloaded.md §2): the real typhoon_asr_edge.nemo, with
    # the real constants, converts into tmp_path with model.safetensors b1d44889…7a30 and
    # model_config.json 37df1e8a…f1f9 (exact sha256, pinned key order, cl. 13 (a)); the real
    # tokenizer member passes the check against EDGE_TOKENIZER_SHA256 583a8eff…f1f9 (cl. 13 (b);
    # byte-identical to the downloaded copy per the conversion record); torch.load once,
    # weights_only=True; models/ untouched
    nemo = edge_path / NEMO_NAME
    if not nemo.is_file():
        pytest.skip(f"{nemo} not found")
    before = {p.name: p.stat().st_mtime_ns for p in edge_path.iterdir() if p.is_file()}
    out = tmp_path / "out"
    out.mkdir()
    g = Guard(monkeypatch)
    rec = convert(nemo, out)
    assert g.violations == []
    assert len(g.loads) == 1 and g.loads[0].get("weights_only") is True
    want = {"model.safetensors": E.EDGE_SAFETENSORS_SHA256, "model_config.json": E.EDGE_CONFIG_SHA256}
    assert rec["files"] == want
    assert {n: _sha((out / n).read_bytes()) for n in want} == want
    assert files_in(out) == sorted(want)
    assert {p.name: p.stat().st_mtime_ns for p in edge_path.iterdir() if p.is_file()} == before
    assert no_nemo_module() == []


# ---- qa self-checks -------------------------------------------------------------------------------------
def test_selfcheck_the_oracle_round_trips_and_fixes_the_metadata_order():
    # SELF-C01: the oracle bytes load back to the state dict and metadata, with META_ORDER;
    # two oracle calls give the same bytes (safetensors alone does not, see the docstring)
    from safetensors import safe_open
    from safetensors.torch import load

    sd = synthetic_state_dict()
    meta = metadata("a" * 64, "b" * 64)
    one, two = oracle_safetensors(sd, meta), oracle_safetensors(sd, meta)
    assert one == two
    back = load(one)
    assert set(back) == set(sd) and all(torch.equal(back[k], v) and back[k].dtype == v.dtype for k, v in sd.items())
    assert list(_header(one)[1]["__metadata__"]) == list(META_ORDER)
    assert _header(one)[1]["__metadata__"] == meta


@pytest.mark.model
def test_selfcheck_the_real_file_has_the_pinned_metadata_order(edge_path):
    # SELF-C02 (`model`): the converted file's JSON header (read as JSON only, nothing
    # unpickled) has `__metadata__` first, with keys in META_ORDER and the values of the
    # conversion record, and is compact JSON padded with spaces, as the oracle writes it
    with (edge_path / "model.safetensors").open("rb") as f:
        raw = f.read(1 << 20)
    n, header = _header(raw)
    assert list(header)[0] == "__metadata__"
    assert list(header["__metadata__"]) == list(META_ORDER)
    assert header["__metadata__"] == metadata(E.EDGE_NEMO_SHA256, E.EDGE_CKPT_SHA256)
    text = raw[8:8 + n]
    assert json.dumps(header, separators=(",", ":"), ensure_ascii=False).encode("utf-8") == text.rstrip(b" ")
