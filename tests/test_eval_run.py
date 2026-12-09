"""The run driver `eval.run` on small synthetic inputs, with a fake model.

0001 §2-§9 as amended by 0002 (changes 1, 4, 6; cl. 4, 13, 14) and 0003
(decisions 3-4), plus the lead decisions for the eval build (Phase B brief):
- weights sha256 copied from the download records; constants and dropped ids
  in the run manifest; PLAN-16 data-manifest sha256;
- `decoder_too_long` is a counted exclusion; a variant over the limit keeps its
  CTC scores with empty decoder fields;
- `clip_error` is counted, and the run stops after more than 10;
- `latin_adjacent`, `bpe_cross` and `tv_arabic_digits` spans are scored, flagged
  and counted; approximations are counted under format "n/a"; single-digit spans
  are never scored, and the count reported per format is the true count;
- the FLEURS gate is file-based; the CLI exits with 3 on a TVSpeech STOP.

Owner: evaluation-analyst. Interface (docs/quality/catalog.md):
    masked_asr_alignment.eval.run.run_dataset(manifest, out_dir, *, data_root=None,
        clip_ids=None, limit=None, eps, eps_dec, leak_threshold, n_resamples, seed,
        prior_check_summary=None, max_clip_errors=10, overwrite=False, progress=None)
        -> RunOutcome(out_dir, dataset, results, summary, exclusions, prior_check,
                      report_gate, timing, files)
    masked_asr_alignment.eval.run.main(argv) -> int     # 3 on a TVSpeech STOP

How the fake works (no model, no data). The test replaces these public
functions, which the driver looks up when it runs:
- `align.model.load_model_a` / `head_symbols`: a stub with the 80 head symbols
  and a settable decoder token limit;
- `data.audio.load_audio`: a constant signal (0.2 marks a "leak" clip; clip ids
  containing "err" raise);
- `align.emissions.clip_log_probs`: uniform log-probs over the 80 symbols, so
  every CTC Δ is exactly 0 (a CTC tie); on a "leak" clip the digit "2" has
  probability 0.6 in every frame, so `digit_leak` flags the span;
- `scoring.decoder_score.token_char_offsets` / `decoder_token_logprobs`: one token
  per character (a character in `heavy` counts as several tokens with the same
  offsets) and log p = -1 per token (-0.5 on silence). The decoder's span CE is
  then the token count of the span, so the shorter reading wins.
The models folder is a fake one holding only the two weights' download records.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from _edge_helpers import model_a_argv, model_a_kw
from _helpers import VOCAB_SYMBOLS, mod

ENC_SHA = "1" * 64
HEAD_SHA = "2" * 64
FILES = {"scores.jsonl", "exclusions.jsonl", "summary.json", "run_manifest.json"}

FLEURS = {
    "f_room": "ห้องหมายเลข 20 อยู่ที่ชั้นสาม",          # plain, CTC decides (tie)
    "f_leak_year": "ในปี 2567 มีการเลือกตั้งทั่วประเทศ",   # date, digit_leak -> decoder: digit
    "f_single": "ราคา 5 บาท",                          # single-digit only: never scored
    "f_two": "ราคา 5 บาท และ 250 บาท",                 # one single-digit + one scored price
    "f_latin": "รุ่น iPhone 15 ขายดี",                  # latin_adjacent: scored, left out of the win rate
    "f_vocab": "ราคา ½ ของ 250 บาท",                   # §3.6 vocabulary skip
    "f_none": "ไม่มีตัวเลข",                            # no spans
}
# Fake TVSpeech clip ids follow the real pattern <video id>_<ms>_<ms> (0004 §5.2: an id
# that does not match ^(.+)_(\d+)_(\d+)$ raises). They avoid "err" and "leak", which
# steer the fake. Before 0004 they were t_card, t_dig_year, t_approx, t_arabic, t_dig_wrong.
T_CARD = "vidCard0001_100_200"
T_DIG_YEAR = "vidYear0002_300_400"
T_APPROX = "vidAppr0003_500_600"
T_ARABIC = "vidArab0004_700_800"
T_DIG_WRONG = "vidWron0005_900_1000"
TV_PASS = {
    T_CARD: "ห้องหมายเลขยี่สิบอยู่ที่ชั้นสาม",           # cardinal-spoken 20 (+ single-digit สาม)
    T_DIG_YEAR: "ในปีสองห้าหกเจ็ดมีการเลือกตั้ง",       # digit-spoken 2567
    T_APPROX: "มีคนสามสี่คนมาที่ร้าน",                  # approximation, not a span
    T_ARABIC: "ถนนพระราม 9 ยาวสองร้อยเมตร",           # tv_arabic_digits; cardinal-spoken 200
}
# A digit-spoken 20: the fake decoder prefers the shorter cardinal, so it is wrong.
TV_WRONG = {T_DIG_WRONG: "ห้องหมายเลขสองศูนย์อยู่ที่ชั้นสาม"}


def run_mod():
    return mod("eval.run")


class Fake:
    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        self.tmp = tmp_path
        self.max_tokens = 448
        self.heavy: dict[str, int] = {}
        consts = mod("constants")
        amodel = mod("align.model")
        self.models = tmp_path / "models"
        for dirname, fname, rev, sha in (
            (amodel.ENCODER_DIRNAME, "model.safetensors", consts.ENCODER_REVISION, ENC_SHA),
            (amodel.HEAD_DIRNAME, "head.safetensors", consts.HEAD_REVISION, HEAD_SHA),
        ):
            d = self.models / dirname / ".cache" / "huggingface" / "download"
            d.mkdir(parents=True)
            (d / f"{fname}.metadata").write_text(f"{rev}\n{sha}\n1700000000.0\n", encoding="utf-8")
        monkeypatch.setenv("MASKED_ASR_MODELS_DIR", str(self.models))
        self.data = tmp_path / "data"
        (self.data / "interim" / "manifests").mkdir(parents=True)
        monkeypatch.setattr(amodel, "load_model_a", self.load_model_a)
        monkeypatch.setattr(amodel, "head_symbols", lambda: list(VOCAB_SYMBOLS))
        monkeypatch.setattr(mod("data.audio"), "load_audio", self.load_audio)
        monkeypatch.setattr(mod("align.emissions"), "clip_log_probs", self.clip_log_probs)
        dec = mod("scoring.decoder_score")
        monkeypatch.setattr(dec, "token_char_offsets", self.token_char_offsets)
        monkeypatch.setattr(dec, "decoder_token_logprobs", self.decoder_token_logprobs)

    # -- fakes -------------------------------------------------------------------------------
    def load_model_a(self):
        cfg = SimpleNamespace(max_target_positions=self.max_tokens)
        return SimpleNamespace(symbols=list(VOCAB_SYMBOLS), device="cpu", whisper=SimpleNamespace(config=cfg))

    def load_audio(self, clip, root=None, target_sr=16000):
        if "err" in clip.clip_id:
            raise RuntimeError(f"fake audio failure for {clip.clip_id}")
        return np.full(clip.n_samples, 0.2 if "leak" in clip.clip_id else 0.1, dtype=np.float32)

    def clip_log_probs(self, audio, sr):
        t = mod("align.window").n_clip_frames(len(audio) / sr)
        v = len(VOCAB_SYMBOLS)
        if math.isclose(float(audio[0]), 0.2, abs_tol=1e-6):
            lp = torch.full((t, v), math.log(0.4 / (v - 1)))
            lp[:, VOCAB_SYMBOLS.index("2")] = math.log(0.6)
        else:
            lp = torch.full((t, v), math.log(1.0 / v))
        return lp.to(torch.float32)

    def token_char_offsets(self, text):
        out = []
        for i, ch in enumerate(text):
            out.extend([(i, i + 1)] * self.heavy.get(ch, 1))
        return out

    def decoder_token_logprobs(self, audio, sr, text):
        offs = self.token_char_offsets(text)
        lp = -0.5 if not np.any(audio) else -1.0
        return [lp] * len(offs), offs

    # -- inputs ------------------------------------------------------------------------------
    def manifest(self, name: str, dataset: str, texts: dict[str, str], seconds: float = 5.0,
                 dropped: list[dict] | None = None, sentence_ids: dict[str, str] | None = None) -> Path:
        # FLEURS clips always carry a `fleurs_sentence_id`, as the real manifest does
        # (0004 §3: the FLEURS group key). By default each clip is its own sentence.
        clips = mod("data.clips")
        n = int(seconds * 16000)
        if sentence_ids is None and dataset.startswith("fleurs"):
            sentence_ids = {cid: f"sent-{cid}" for cid in texts}
        rows = [
            clips.Clip(clip_id=cid, dataset=dataset, split="test", transcript=t, duration_s=seconds,
                       sample_rate=16000, n_samples=n, audio_path=f"raw/fake/{cid}.wav", license="test",
                       source_revision="fake",
                       fleurs_sentence_id=None if sentence_ids is None else sentence_ids[cid])
            for cid, t in texts.items()
        ]
        path = self.data / "interim" / "manifests" / f"{name}.jsonl"
        mod("data.manifest").write_manifest(path, rows)
        if dropped is not None:
            meta = {"dataset": dataset, "dropped": dropped}
            path.with_name(f"{name}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return path

    def run(self, manifest: Path, out: str, **kw):
        kw.setdefault("n_resamples", 50)
        # 0010: model A by name once the driver also runs edge (retirement option K); a no-op before
        for k, v in model_a_kw().items():
            kw.setdefault(k, v)
        return run_mod().run_dataset(manifest, self.tmp / out, data_root=self.data, **kw)


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return Fake(tmp_path, monkeypatch)


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def _fleurs(fake, **kw):
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS,
                        dropped=[{"clip_id": "test/long1.wav", "duration_s": 31.2}])
    return man, fake.run(man, "out_fleurs", **kw)


# ---- outputs, records, round trip --------------------------------------------------------
def test_run_writes_exactly_its_four_files_and_nothing_else(fake):
    # RUND-01 (§9; no writes under data/): the run writes only into out_dir
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS)
    before = _tree(fake.tmp)
    out = fake.run(man, "out")
    after = _tree(fake.tmp)
    new = set(after) - set(before)
    assert new == {f"out/{f}" for f in FILES}
    assert {k: after[k] for k in before} == before
    assert {p.name for p in out.files.values()} == FILES


def test_scored_spans_and_their_records(fake):
    # RUND-02 (§6, 0002 ch. 1): 4 spans are scored; one record per candidate with the
    # required keys; the digit_leak span is decided by the decoder
    _, out = _fleurs(fake)
    got = {(r.clip_id, r.span_id) for r in out.results}
    assert got == {("f_room", "s0"), ("f_leak_year", "s0"), ("f_two", "s1"), ("f_latin", "s0")}
    by = {r.clip_id: r for r in out.results}
    assert by["f_leak_year"].digit_leak and by["f_leak_year"].scorer == "decoder"
    assert not by["f_room"].digit_leak and by["f_room"].scorer == "ctc"
    assert by["f_latin"].latin_adjacent
    recs = mod("eval.run_io").read_score_records(out.files["scores"])
    req = mod("eval.run_io").REQUIRED_RECORD_KEYS
    assert all(req <= set(r) for r in recs)
    mains = [(r["clip_id"], r["span_id"], r["reading"]) for r in recs if r["main"]]
    assert len(mains) == len(set(mains)) == 2 * len(out.results)
    assert {r["clip_id"] for r in recs} == {"f_room", "f_leak_year", "f_two", "f_latin"}


def test_records_rebuild_the_results_and_the_summary(fake):
    # RUND-03 (§9): the report can be rebuilt from scores.jsonl
    _, out = _fleurs(fake)
    io = mod("eval.run_io")
    back = io.span_results_from_records(io.read_score_records(out.files["scores"]))
    assert sorted(back, key=lambda r: (r.clip_id, r.span_id)) == sorted(
        out.results, key=lambda r: (r.clip_id, r.span_id))
    c = mod("constants")
    again = mod("eval.metrics").summarize(back, c.EPS, c.EPS_DEC, n_resamples=50, seed=c.BOOTSTRAP_SEED)
    assert again == out.summary


def test_the_leak_span_winner_follows_the_decoder(fake):
    # RUND-04 (0002 ch. 1): CTC ties on the fake emissions; the decoder's span CE is
    # shorter for the digit reading of 2567, so the decoder-decided winner is digit
    _, out = _fleurs(fake)
    metrics, c = mod("eval.metrics"), mod("constants")
    r = next(r for r in out.results if r.clip_id == "f_leak_year")
    assert metrics.span_winner(metrics.delta(r), c.EPS) == "tie"
    assert metrics.winner(r, c.EPS, c.EPS_DEC) == "digit"


# ---- counted exclusions (lead decision 2) ------------------------------------------------
def test_exclusion_counts_per_format(fake):
    # RUND-05 (0002 cl. 4, 13; 0001 §3.6, §3.7): single-digit spans are counted, never
    # scored; latin_adjacent spans are scored and counted; the vocabulary skip is counted
    _, out = _fleurs(fake)
    counts = out.exclusions["counts"]
    assert counts["single_digit"] == {"price": 2, "overall": 2}
    assert counts["latin_adjacent"] == {"plain": 1, "overall": 1}
    assert counts["vocab_skip"] == {"price": 1, "overall": 1}
    for reason in ("decoder_too_long", "clip_error", "candidate_error", "approximation"):
        assert counts[reason]["overall"] == 0
    assert not any(r.single_digit for r in out.results)
    clips = out.exclusions["clips"]
    assert (clips["n_manifest"], clips["n_selected"], clips["n_no_spans"], clips["n_vocab_skip"],
            clips["n_scored"]) == (7, 7, 1, 1, 4)
    lines = [json.loads(x) for x in out.files["exclusions"].read_text(encoding="utf-8").splitlines()]
    assert sum(x["reason"] == "single_digit" for x in lines) == 2


def test_summary_json_reports_the_true_single_digit_count(fake):
    # RUND-06 (0002 cl. 4; lead decision 2): single-digit spans are never scored, so
    # `metrics.summarize` never sees them. summary.json must still not report a false
    # count: wherever it gives n_single_digit for a group, that is the count from the
    # exclusions table (here price 2, overall 2).
    _, out = _fleurs(fake)
    doc = json.loads(out.files["summary"].read_text(encoding="utf-8"))
    sd = doc["exclusions"]["counts"]["single_digit"]
    shown = {g: s["n_single_digit"] for g, s in doc["summary"].items() if "n_single_digit" in s}
    assert shown == {g: sd.get(g, 0) for g in shown}


def test_tvspeech_flags_are_counted_and_scored(fake):
    # RUND-07 (0003 dec. 3-4; lead decision 2): an approximation is counted under
    # "n/a" and is not a span; a tv_arabic_digits span is scored and counted
    man = fake.manifest("tvspeech", "tvspeech", TV_PASS)
    out = fake.run(man, "out_tv")
    counts = out.exclusions["counts"]
    assert counts["approximation"] == {"n/a": 1, "overall": 1}
    assert counts["tv_arabic_digits"] == {"plain": 1, "overall": 1}
    assert counts["single_digit"] == {"plain": 1, "overall": 1}
    assert out.exclusions["clips"]["n_tv_arabic_digits"] == 1
    assert {r.clip_id for r in out.results} == {T_CARD, T_DIG_YEAR, T_ARABIC}
    assert all(r.label in ("digit", "cardinal") for r in out.results)


# ---- run manifest (§9; PLAN-16; lead decision on qa N3) ----------------------------------
def test_run_manifest_contents(fake):
    # RUND-08: git commit, pinned revisions, ε / ε_dec / leak threshold, dropped ids
    # from the data meta, the data manifest sha256, the weights sha256 copied from
    # the download records, and the spec constants
    man, out = _fleurs(fake)
    c = mod("constants")
    m = json.loads(out.files["manifest"].read_text(encoding="utf-8"))
    assert m["model_revisions"] == {c.ENCODER_ID: c.ENCODER_REVISION, c.HEAD_ID: c.HEAD_REVISION}
    assert (m["eps"], m["eps_dec"], m["leak_threshold"]) == (c.EPS, c.EPS_DEC, c.LEAK_THRESHOLD)
    assert m["dropped_clip_ids"] == ["test/long1.wav"]
    assert m["data_manifests"]["fleurs_th_th"]["sha256"] == hashlib.sha256(man.read_bytes()).hexdigest()
    w = m["weights"]
    assert (w[c.ENCODER_ID]["sha256"], w[c.ENCODER_ID]["revision"]) == (ENC_SHA, c.ENCODER_REVISION)
    assert (w[c.HEAD_ID]["sha256"], w[c.HEAD_ID]["revision"]) == (HEAD_SHA, c.HEAD_REVISION)
    for name in ("EPS", "EPS_DEC", "LEAK_THRESHOLD", "PRIOR_GAP_POINTS", "BOOTSTRAP_SEED", "N_BOOTSTRAP",
                 "CI_LEVEL", "MAX_CLIP_SECONDS"):
        assert m["constants"][name] == getattr(c, name)
    assert m["constants"]["MIN_DECODER_SPANS_FOR_CI"] == 10


def test_run_manifest_git_commit_is_the_code_commit(fake):
    # RUND-09 (§9): the commit of the checkout the code runs from
    _, out = _fleurs(fake)
    m = json.loads(out.files["manifest"].read_text(encoding="utf-8"))
    pkg = Path(run_mod().__file__).resolve().parent
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=pkg, capture_output=True, text=True)
    except FileNotFoundError:
        # P1 (user-approved 2026-12-02): no git binary. In a git checkout that is a
        # failure, as before; outside one (the Docker image), the driver must fall
        # back to "unknown" (run.py `_git_state`), and only then the test skips.
        if (pkg.parents[2] / ".git").exists():
            raise
        assert m["git_commit"] == "unknown"
        pytest.skip("git is not installed and this tree is not a git checkout")
    if head.returncode != 0:
        pytest.skip("the package is not in a git checkout")
    assert m["git_commit"] == head.stdout.strip()


# ---- decoder_too_long, clip errors (lead decisions on qa N4 and clip_error) --------------
def test_decoder_too_long_is_counted_and_the_run_continues(fake):
    # RUND-10: a main candidate over the decoder limit excludes its span under its
    # format; a variant over the limit keeps its CTC scores with empty decoder fields;
    # the other spans are scored. With "โ" = 40 tokens and a 44-token limit, the
    # phone candidates (โทร...) are over, and so is only the โมง variant of 10:00.
    fake.heavy = {"โ": 40}
    fake.max_tokens = 4 + 40
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", {
        "p_phone": "โทร 081-234-5678", "p_time": "เวลา 10:00 น.", "p_room": FLEURS["f_room"]})
    out = fake.run(man, "out_long")
    assert out.exclusions["counts"]["decoder_too_long"] == {"phone": 1, "overall": 1}
    assert {r.clip_id for r in out.results} == {"p_time", "p_room"}
    assert out.exclusions["n_variant_decoder_too_long"] == 1
    recs = mod("eval.run_io").read_score_records(out.files["scores"])
    assert not any(r["clip_id"] == "p_phone" for r in recs)
    mong = [r for r in recs if r["clip_id"] == "p_time" and not r["main"] and "โมง" in r["text"]]
    assert len(mong) == 1
    assert mong[0]["dec_span_ce"] is None and mong[0]["dec_sentence_ce"] is None
    assert mong[0]["sum_logprob"] is not None and mong[0]["n_frames"] > 0
    assert all(r["dec_span_ce"] is not None for r in recs if r["main"])


def test_ten_clip_errors_are_counted(fake):
    # RUND-11 (lead decision 3): up to 10 clip errors are counted and logged; the run finishes
    texts = {f"err{i}": FLEURS["f_room"] for i in range(10)} | {"ok": FLEURS["f_room"]}
    out = fake.run(fake.manifest("fleurs_th_th", "fleurs_th_th", texts), "out_err")
    assert out.exclusions["counts"]["clip_error"] == {"plain": 10, "overall": 10}
    assert out.exclusions["clips"]["n_error"] == 10
    assert [r.clip_id for r in out.results] == ["ok"]


def test_more_than_ten_clip_errors_stop_the_run(fake):
    # RUND-12 (lead decision 3): the 11th clip error stops the run
    texts = {f"err{i}": FLEURS["f_room"] for i in range(11)}
    with pytest.raises(RuntimeError):
        fake.run(fake.manifest("fleurs_th_th", "fleurs_th_th", texts), "out_err11")


# ---- prior check and the FLEURS gate (0002 ch. 6; lead decision 3) -----------------------
def test_tvspeech_prior_check_passes_and_the_cli_exits_0(fake):
    # RUND-13: decoder right on both groups -> gap 0, not flagged; main() returns 0
    man = fake.manifest("tvspeech", "tvspeech", TV_PASS)
    out = fake.run(man, "out_tv")
    pc = out.prior_check
    assert (pc["n_digit_spoken"], pc["n_cardinal_spoken"]) == (1, 2)
    assert pc["gap_points"] == pytest.approx(0.0) and pc["flag"] is False and pc["stop"] is False
    doc = json.loads(out.files["summary"].read_text(encoding="utf-8"))
    assert doc["prior_check"]["flag"] is False
    assert json.loads(out.files["manifest"].read_text(encoding="utf-8"))["prior_check_flag"] is False
    rc = run_mod().main(["--manifest", str(man), "--out", str(fake.tmp / "cli_tv"),
                         "--data-root", str(fake.data), "--overwrite", *model_a_argv()])
    assert rc == 0


def test_tvspeech_prior_check_flag_stops_and_the_cli_exits_3(fake):
    # RUND-14: the decoder gets the digit-spoken 20 wrong -> digit-spoken 1/2 vs
    # cardinal-spoken 2/2 -> 50 points > 10 -> flagged; the run says STOP, main() returns 3
    man = fake.manifest("tvspeech", "tvspeech", TV_PASS | TV_WRONG)
    out = fake.run(man, "out_tv")
    pc = out.prior_check
    assert pc["accuracy_digit_spoken"] == pytest.approx(0.5)
    assert pc["gap_points"] == pytest.approx(50.0)
    assert pc["flag"] is True and pc["stop"] is True
    assert json.loads(out.files["manifest"].read_text(encoding="utf-8"))["prior_check_flag"] is True
    rc = run_mod().main(["--manifest", str(man), "--out", str(fake.tmp / "cli_tv"),
                         "--data-root", str(fake.data), "--overwrite", *model_a_argv()])
    assert rc == 3


def _gate(fake, prior_summary):
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", {"f_room": FLEURS["f_room"]})
    out = fake.run(man, "out_fleurs_gate", prior_check_summary=prior_summary, overwrite=True)
    doc = json.loads(out.files["summary"].read_text(encoding="utf-8"))
    assert doc["fleurs_report_gate"] == out.report_gate
    assert json.loads(out.files["manifest"].read_text(encoding="utf-8"))["fleurs_report_gate"] == out.report_gate
    assert out.prior_check is None
    return out.report_gate


def test_fleurs_without_a_prior_check_is_not_reportable(fake):
    # RUND-15
    assert _gate(fake, None)["reportable"] is False


def test_fleurs_after_a_full_unflagged_tvspeech_run_is_reportable(fake):
    # RUND-16
    tv = fake.run(fake.manifest("tvspeech", "tvspeech", TV_PASS), "out_tv")
    assert _gate(fake, tv.files["summary"])["reportable"] is True


def test_fleurs_after_a_flagged_tvspeech_run_is_not_reportable(fake):
    # RUND-17
    tv = fake.run(fake.manifest("tvspeech", "tvspeech", TV_PASS | TV_WRONG), "out_tv")
    assert _gate(fake, tv.files["summary"])["reportable"] is False


def test_fleurs_after_a_partial_tvspeech_run_is_not_reportable(fake):
    # RUND-18: the first 2 of 4 TVSpeech clips pass the check, but the run is not full
    tv = fake.run(fake.manifest("tvspeech", "tvspeech", TV_PASS), "out_tv", limit=2)
    assert tv.prior_check["flag"] is False
    assert _gate(fake, tv.files["summary"])["reportable"] is False


# ---- fix round 1: undefined STOP, settings check (lead decisions on qa N1, N2, N4) --------
TV_CARDINAL_ONLY = {T_CARD: TV_PASS[T_CARD], T_ARABIC: TV_PASS[T_ARABIC]}


def test_undefined_prior_check_is_a_stop(fake):
    # RUND-22 (0002 ch. 6; lead decision on qa N1): no digit-spoken span -> the check
    # is undefined (flag None); that is a STOP, main() returns 3, and FLEURS after it
    # is not reportable
    man = fake.manifest("tvspeech", "tvspeech", TV_CARDINAL_ONLY)
    out = fake.run(man, "out_tv")
    pc = out.prior_check
    assert pc["n_digit_spoken"] == 0 and pc["n_cardinal_spoken"] == 2
    assert pc["flag"] is None and pc["gap_points"] is None and pc["stop"] is True
    rc = run_mod().main(["--manifest", str(man), "--out", str(fake.tmp / "cli_tv"),
                         "--data-root", str(fake.data), "--overwrite", *model_a_argv()])
    assert rc == 3
    assert _gate(fake, out.files["summary"])["reportable"] is False


def test_summary_json_records_the_run_settings(fake):
    # RUND-23 (§9; lead decision on qa N2): summary.json records eps, eps_dec, the
    # leak threshold, the git commit and the dirty flag
    _, out = _fleurs(fake)
    doc = json.loads(out.files["summary"].read_text(encoding="utf-8"))
    m = json.loads(out.files["manifest"].read_text(encoding="utf-8"))
    c = mod("constants")
    assert (doc["eps"], doc["eps_dec"], doc["leak_threshold"]) == (c.EPS, c.EPS_DEC, c.LEAK_THRESHOLD)
    assert doc["git_commit"] == m["git_commit"]
    assert doc["git_dirty"] == m["git_dirty"]


def test_fleurs_gate_shows_matching_settings_and_the_tvspeech_counts(fake):
    # RUND-24 (lead decisions on qa N2, N4): after a full unflagged TVSpeech run with
    # the same settings, settings_match is True, and the TVSpeech clip counts are shown
    tv = fake.run(fake.manifest("tvspeech", "tvspeech", TV_PASS), "out_tv")
    gate = _gate(fake, tv.files["summary"])
    assert gate["reportable"] is True
    assert gate["settings_match"] is True and gate["settings_mismatches"] == {}
    assert (gate["tvspeech_n_selected"], gate["tvspeech_n_manifest"], gate["tvspeech_n_error"]) == (4, 4, 0)


@pytest.mark.parametrize(
    ("tv_kw", "key"),
    [({"eps": 0.03}, "eps"), ({"eps_dec": 0.7}, "eps_dec"), ({"leak_threshold": 0.6}, "leak_threshold")],
)
def test_fleurs_gate_refuses_a_tvspeech_run_with_other_settings(fake, tv_kw, key):
    # RUND-25 (0001 §6: ε fixed before FLEURS; lead decision on qa N2): a passing,
    # full TVSpeech run made with another ε, ε_dec or leak threshold does not open the gate
    tv = fake.run(fake.manifest("tvspeech", "tvspeech", TV_PASS), "out_tv", **tv_kw)
    assert tv.prior_check["flag"] is False
    gate = _gate(fake, tv.files["summary"])
    assert gate["reportable"] is False and gate["settings_match"] is False
    assert key in gate["settings_mismatches"]
    assert gate["settings_mismatches"][key]["tvspeech"] == tv_kw[key]


def test_fleurs_gate_refuses_a_tvspeech_run_from_another_commit(fake):
    # RUND-26 (lead decision on qa N2): the same run, but its summary names another
    # git commit -> not reportable, with git_commit as the mismatch
    tv = fake.run(fake.manifest("tvspeech", "tvspeech", TV_PASS), "out_tv")
    doc = json.loads(tv.files["summary"].read_text(encoding="utf-8"))
    doc["git_commit"] = "0" * 40
    other = fake.tmp / "tv_other_commit.json"
    other.write_text(json.dumps(doc), encoding="utf-8")
    gate = _gate(fake, other)
    assert gate["reportable"] is False
    assert set(gate["settings_mismatches"]) == {"git_commit"}


def test_reported_summary_is_what_summary_json_holds(fake):
    # RUND-27 (lead decision 2, fix (a)): RunOutcome.summary stays the plain
    # summarize output; RunOutcome.reported_summary is summary.json's "summary",
    # with the true n_single_digit and its source
    _, out = _fleurs(fake)
    doc = json.loads(out.files["summary"].read_text(encoding="utf-8"))
    assert json.loads(json.dumps(out.reported_summary)) == doc["summary"]
    assert out.summary["price"]["n_single_digit"] == 0  # summarize never sees them
    assert out.reported_summary["price"]["n_single_digit"] == 2
    assert out.reported_summary["overall"]["n_single_digit"] == 2
    assert all("n_single_digit_source" in g for g in doc["summary"].values())
    for group, row in out.summary.items():
        rest = {k: v for k, v in out.reported_summary[group].items()
                if k not in ("n_single_digit", "n_single_digit_source")}
        assert rest == {k: v for k, v in row.items() if k != "n_single_digit"}


# ---- guards ---------------------------------------------------------------------------------
def test_a_finished_run_is_not_overwritten_silently(fake):
    # RUND-19
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", {"f_room": FLEURS["f_room"]})
    fake.run(man, "out")
    with pytest.raises(FileExistsError):
        fake.run(man, "out")
    fake.run(man, "out", overwrite=True)


def test_one_run_is_one_dataset(fake):
    # RUND-20 (§8): a manifest mixing datasets is refused
    clips = mod("data.clips")
    rows = [clips.Clip(clip_id=c, dataset=d, split="test", transcript=FLEURS["f_room"], duration_s=5.0,
                       sample_rate=16000, n_samples=80000, audio_path="raw/x.wav", license="t",
                       source_revision="r") for c, d in (("a", "fleurs_th_th"), ("b", "tvspeech"))]
    path = fake.data / "interim" / "manifests" / "mixed.jsonl"
    mod("data.manifest").write_manifest(path, rows)
    with pytest.raises(ValueError):
        fake.run(path, "out")


def test_the_output_folder_is_always_given():
    # RUND-21 (no default under data/runs/): run_dataset takes out_dir with no default,
    # and the CLI requires --out
    import inspect

    sig = inspect.signature(run_mod().run_dataset)
    assert sig.parameters["out_dir"].default is inspect.Parameter.empty
    with pytest.raises(SystemExit) as e:
        run_mod().main(["--manifest", "x.jsonl"])
    assert e.value.code == 2
