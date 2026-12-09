"""0010: the run driver on edge, with a fake edge model (decisions 1, 5, 7-14).

Owner: evaluation-analyst (eval/), with alignment-engineer's align/ and scoring/
functions underneath. The fake (`_edge_helpers.EdgeFake`) patches `align.edge.load_edge`,
`align.emissions.edge_log_probs`, `align.pieces.encode` and `data.audio.load_audio`, and
makes model A and the 0002 decoder raise if called. Its tokenizer gives one piece per
character, a space joins the following piece, "บาทต่อ" is one piece (it crosses a price
span's right edge) and "½" is <unk>. Uniform emissions make every Δ 0 (a tie); on a clip
whose id holds "leak", digit piece 2035 has 0.6 in every frame.

Interface proposed by qa (docs/quality/catalog.md, "0010"):

    masked_asr_alignment.eval.run.run_dataset(manifest, out_dir, *, model="edge",
        eps=None, eps_dec=None, leak_threshold=None, ...)            # other keywords unchanged
        # model "edge" (the default, decision 1) or "model_a" (only if the lead keeps model A
        # runnable, retirement option K). For edge: eps and leak_threshold default to
        # constants.EDGE_EPS / EDGE_LEAK_THRESHOLD, read when called; eps_dec must be None.
        # ValueError, before the model loads and with nothing written, when:
        #   - an edge threshold is None and not given (calibration runs pass both);
        #   - the dataset is FLEURS and EDGE_EPS or EDGE_LEAK_THRESHOLD is None, or the run's
        #     eps / leak_threshold differ from them (decision 11: fixed before any edge FLEURS run).
        # Never calls model A or the 0002 decoder. Candidates: make_candidates(..., spaced=True);
        # pieces: align.pieces.encode_target (an <unk> skips the clip: `vocab_skip`); scores:
        # scoring.span_score.score_span_edge; leak: digit_leak_pieces(threshold=leak_threshold).
        # Counted items (exclusions.counts[reason][format] + overall): `too_few_frames` (a main
        # candidate does not fit: span excluded, run continues), `digit_leak` (scored, left out
        # of the main win rate), `piece_cross` (scored), `vocab_skip`, and the others as before.
    eval.run.main(argv): adds --model {edge,model_a} (default edge), --eps, --leak-threshold.
    Records (scores.jsonl) add: model ("edge"), n_pieces, per_piece, piece_cross,
        span_piece_cross; scorer is "ctc"; the decoder fields are null.
    summary.json and run_manifest.json add: model ("edge"), model_id (EDGE_ID), model_revision
        (EDGE_REVISION), frame_seconds (0.08), frames_per_second (12.5); eps_dec is null.
        run_manifest.json: model_revisions == {EDGE_ID: EDGE_REVISION}; weights ==
        {EDGE_ID: load_edge().record}; constants has EDGE_EPS, EDGE_LEAK_THRESHOLD,
        EDGE_BLANK_ID, EDGE_FRAME_SECONDS and none of model A's EPS, EPS_DEC, LEAK_THRESHOLD.
    FLEURS on edge (decision 13 (a)): summary.json `main_split` "test"; `summary` (and
        `group_ci`) over test-split clips only; `validation_summary` over the dev clips;
        `validation_caveat` the decision 13 sentence.
    The FLEURS gate compares `model` and `model_revision` too (decision 12: never pooled).
    eval.winners and eval.resummarize accept an edge run (eps_dec null when model is "edge",
        still refused for model A); winners' span_duration uses the run's frame_seconds.
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest

import _edge_helpers as E
from _edge_helpers import EdgeFake
from _helpers import mod

FILES = {"scores.jsonl", "exclusions.jsonl", "summary.json", "run_manifest.json"}

FLEURS = {
    "test/room.wav": "ห้องหมายเลข 20 อยู่ที่ชั้นสาม",          # plain, scored
    "test/leak_year.wav": "ในปี 2567 มีการเลือกตั้งทั่วประเทศ",   # date, digit_leak: scored, left out of the win rate
    "test/cross.wav": "ราคา 250 บาทต่อชิ้น",                   # price, piece_cross: scored
    "test/unk.wav": "ราคา ½ ของ 250 บาท",                      # <unk>: vocab_skip (price)
    "test/rare.wav": "ฅน 20 คน",                               # ฅ: not one of model A's 80 symbols; scored on edge
    "test/short.wav": "ห้องหมายเลข 20 อยู่ที่ชั้นสาม",         # 0.5 s, 7 frames: too_few_frames (plain)
    "test/none.wav": "ไม่มีตัวเลข",                             # no spans
    "dev/price.wav": "ราคา 30 บาท ต่อชิ้น",                    # validation split: price, scored
}
SPLITS = {cid: cid.split("/")[0] for cid in FLEURS}
SECONDS = {"test/short.wav": 0.5}

TV = {
    "vidCard0001_100_200": "ห้องหมายเลขยี่สิบอยู่ที่ชั้นสาม",   # cardinal-spoken 20 (+ single-digit สาม)
    "vidleak0002_300_400": "ในปีสองห้าหกเจ็ดมีการเลือกตั้ง",    # digit-spoken 2567, leak clip
    "vidSpac0003_500_600": "ราคา ยี่สิบ บาท ต่อชิ้น",           # cardinal-spoken price, spaced
}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return EdgeFake(tmp_path, monkeypatch)


def _fleurs(fake, out="out_fleurs", **kw):
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS, clip_seconds=SECONDS, splits=SPLITS,
                        dropped=[{"clip_id": "test/long1.wav", "duration_s": 31.2}])
    return man, fake.run(man, out, **kw)


def _tv(fake, out="out_tv", **kw):
    man = fake.manifest("tvspeech", "tvspeech", TV)
    return man, fake.run(man, out, **kw)


def _json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _records(out) -> list[dict]:
    return mod("eval.run_io").read_score_records(out.out_dir / "scores.jsonl")


def _tree(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


# ---- model choice, no model A, no decoder (decisions 1, 5) ---------------------------------------
def test_edge_is_the_default_model():
    # ERUN-01 (decision 1: "Edge replaces model A as the project's model")
    params = inspect.signature(mod("eval.run").run_dataset).parameters
    assert params["model"].default == "edge"


def test_an_edge_run_writes_its_four_files_and_never_calls_model_a_or_the_decoder(fake):
    # ERUN-02 (decisions 1, 5; 0001 §9): the run completes with model A and the 0002 decoder
    # poisoned, writes exactly its 4 files in out_dir, and loads edge once
    before = _tree(fake.tmp)
    _, out = _fleurs(fake)
    assert _tree(fake.tmp) - before == {f"out_fleurs/{f}" for f in FILES}
    assert fake.load_calls == 1


def test_edge_records(fake):
    # ERUN-03 (decisions 9, 12; 0001 §6): one record per candidate, model "edge", scorer "ctc",
    # no decoder values; every candidate of a span on the same W; per_piece = sum / n_pieces;
    # the crossing price span is span_piece_cross, the room span is not (qa reading: its
    # pieces reach out only by the space before the span)
    _, out = _fleurs(fake)
    recs = _records(out)
    assert recs and all(r["model"] == "edge" and r["scorer"] == "ctc" for r in recs)
    assert all(r["dec_span_ce"] is None and r["dec_sentence_ce"] is None for r in recs)
    by_span: dict[tuple, list[dict]] = {}
    for r in recs:
        by_span.setdefault((r["clip_id"], r["span_id"]), []).append(r)
        assert isinstance(r["n_pieces"], int) and r["n_pieces"] > 0
        assert r["per_piece"] == pytest.approx(r["sum_logprob"] / r["n_pieces"])
        assert " " not in r["text"][r["span_start"]:r["span_end"]]
    for key, rs in by_span.items():
        assert len({tuple(r["window"]) for r in rs}) == 1, key
    cross = {r["span_piece_cross"] for r in recs if r["clip_id"] == "test/cross.wav"}
    room = {r["span_piece_cross"] for r in recs if r["clip_id"] == "test/room.wav"}
    assert cross == {True} and room == {False}
    texts = {r["text"] for r in recs if r["clip_id"] == "test/room.wav" and r["main"]}
    assert texts == {"ห้องหมายเลข สองศูนย์ อยู่ที่ชั้นสาม", "ห้องหมายเลข ยี่สิบ อยู่ที่ชั้นสาม"}


def test_counted_items_per_format(fake):
    # ERUN-04 (decisions 7, 8, 9, 10): too_few_frames (span excluded, run continues), digit_leak
    # and piece_cross (scored, counted), vocab_skip by <unk>; ฅ is scored (the 80-character
    # check is not used for edge)
    _, out = _fleurs(fake)
    c = _json(out.out_dir / "summary.json")["exclusions"]["counts"]
    assert c["too_few_frames"]["plain"] == 1 and c["too_few_frames"]["overall"] == 1
    assert c["digit_leak"]["date"] == 1 and c["digit_leak"]["overall"] == 1
    assert c["piece_cross"]["price"] == 1 and c["piece_cross"]["overall"] == 1
    assert c["vocab_skip"]["price"] == 1 and c["vocab_skip"]["overall"] == 1
    scored = {r["clip_id"] for r in _records(out)}
    assert {"test/rare.wav", "test/cross.wav", "test/leak_year.wav"} <= scored
    assert not {"test/short.wav", "test/unk.wav"} & scored
    items = [json.loads(x) for x in (out.out_dir / "exclusions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(x["reason"] == "too_few_frames" and x["clip_id"] == "test/short.wav" for x in items)


def test_leak_spans_are_scored_but_left_out_of_the_main_figures(fake):
    # ERUN-05 (decision 10): the leak span's records are written with digit_leak and its
    # posterior; summary.json counts it and its share; n_main leaves it out
    _, out = _fleurs(fake)
    leak = [r for r in _records(out) if r["clip_id"] == "test/leak_year.wav"]
    assert leak and all(r["digit_leak"] is True for r in leak)
    assert leak[0]["digit_leak_p"] == pytest.approx(0.6, abs=1e-4)
    o = _json(out.out_dir / "summary.json")["summary"]["overall"]
    assert o["n_digit_leak"] == 1 and o["n_main"] == o["n_spans"] - 1
    assert o["digit_leak_share"] == pytest.approx(1 / o["n_spans"])
    assert o["n_piece_cross"] == 1
    assert "per_piece_flip_share" in o


# ---- labels: model, revision, frame rate (decision 12) --------------------------------------------
def test_summary_and_manifest_name_the_model_revision_and_frame_rate(fake):
    # ERUN-06 (decision 12: "Every report states the model, revision and frame rate"; decision 1)
    _, out = _fleurs(fake)
    s, man = _json(out.out_dir / "summary.json"), _json(out.out_dir / "run_manifest.json")
    for doc in (s, man):
        assert doc["model"] == "edge"
        assert doc["model_id"] == E.EDGE_ID
        assert doc["model_revision"] == E.EDGE_REVISION
        assert doc["frame_seconds"] == pytest.approx(0.08)
        assert doc["frames_per_second"] == pytest.approx(12.5)
        assert doc["eps_dec"] is None
    assert man["model_revisions"] == {E.EDGE_ID: E.EDGE_REVISION}
    assert man["weights"] == {E.EDGE_ID: E.FAKE_RECORD}
    k = man["constants"]
    assert k["EDGE_EPS"] == pytest.approx(fake.eps) and k["EDGE_LEAK_THRESHOLD"] == pytest.approx(fake.leak)
    assert k["EDGE_BLANK_ID"] == 2048 and k["EDGE_FRAME_SECONDS"] == pytest.approx(0.08)
    assert not {"EPS", "EPS_DEC", "LEAK_THRESHOLD"} & set(k)
    assert {"device", "dtype", "torch_version", "cuda_version", "gpu_name", "tf32"} <= set(man)  # 0009, decision 15


# ---- thresholds (decision 11) --------------------------------------------------------------------
def test_edge_runs_use_the_edge_thresholds_not_model_a_s(fake, monkeypatch):
    # ERUN-07 (decision 11: "Model A's ε = 0.02 is not carried over. ε_dec no longer applies"):
    # with model A's constants poisoned, the run uses EDGE_EPS and EDGE_LEAK_THRESHOLD
    c = mod("constants")
    monkeypatch.setattr(c, "EPS", 0.777)
    monkeypatch.setattr(c, "EPS_DEC", 9.9)
    monkeypatch.setattr(c, "LEAK_THRESHOLD", 0.999)
    _, out = _fleurs(fake)
    s = _json(out.out_dir / "summary.json")
    assert s["eps"] == pytest.approx(fake.eps)
    assert s["leak_threshold"] == pytest.approx(fake.leak)
    assert s["eps_dec"] is None
    assert s["summary"]["overall"]["n_digit_leak"] == 1  # 0.6 > 0.5; with 0.999 it would be 0


def test_a_fleurs_edge_run_refuses_unfixed_thresholds(tmp_path, monkeypatch):
    # ERUN-08 (decision 11: fixed on TTS and TVSpeech "before any edge FLEURS run"): with
    # EDGE_EPS / EDGE_LEAK_THRESHOLD None, a FLEURS run raises ValueError, even with explicit
    # values, before the model loads and with nothing written
    fake = EdgeFake(tmp_path, monkeypatch, fixed=False)
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS, clip_seconds=SECONDS, splits=SPLITS)
    for kw in ({}, {"eps": 0.05, "leak_threshold": 0.5}):
        with pytest.raises(ValueError):
            fake.run(man, "out", **kw)
    assert fake.load_calls == 0
    assert not (tmp_path / "out").exists() or not any((tmp_path / "out").iterdir())


@pytest.mark.parametrize("kw", [{"eps": 0.051}, {"leak_threshold": 0.45}])
def test_a_fleurs_edge_run_refuses_other_thresholds(fake, kw):
    # ERUN-09 (decision 11: "not changed afterwards"): a FLEURS edge run cannot override them
    man = fake.manifest("fleurs_th_th", "fleurs_th_th", FLEURS, clip_seconds=SECONDS, splits=SPLITS)
    with pytest.raises(ValueError):
        fake.run(man, "out", **kw)
    assert fake.load_calls == 0


def test_calibration_runs_before_the_thresholds_are_fixed(tmp_path, monkeypatch):
    # ERUN-10 (decision 11: ε and the leak threshold are fixed on TTS and TVSpeech): with the
    # constants unset, a TVSpeech run needs explicit values (ValueError without) and then runs
    # without model A or the decoder; ε_dec must not be passed
    fake = EdgeFake(tmp_path, monkeypatch, fixed=False)
    man = fake.manifest("tvspeech", "tvspeech", TV)
    with pytest.raises(ValueError):
        fake.run(man, "out0")
    with pytest.raises(ValueError):
        fake.run(man, "out1", eps=0.05, leak_threshold=0.5, eps_dec=0.5)
    out = fake.run(man, "out2", eps=0.03, leak_threshold=0.6)
    s = _json(out.out_dir / "summary.json")
    assert (s["eps"], s["leak_threshold"], s["eps_dec"]) == (0.03, 0.6, None)
    assert s["model"] == "edge"


def test_a_model_a_tvspeech_run_does_not_open_the_fleurs_gate(fake):
    # ERUN-11 (decision 12: model A and edge results are never pooled; decision 11): a FLEURS
    # edge run gated on a model A TVSpeech summary is not reportable, with `model` named
    _, first = _fleurs(fake, out="probe")
    commit = _json(first.out_dir / "summary.json")["git_commit"]
    a_summary = fake.tmp / "a_tv_summary.json"
    a_summary.write_text(json.dumps({
        "dataset": "tvspeech", "eps": fake.eps, "eps_dec": None, "leak_threshold": fake.leak, "git_commit": commit,
        "prior_check": {"flag": False, "gap_points": 0.0},
        "exclusions": {"clips": {"n_manifest": 570, "n_selected": 570, "n_error": 0}},
    }), encoding="utf-8")
    _, out = _fleurs(fake, out="gated", prior_check_summary=a_summary)
    gate = _json(out.out_dir / "summary.json")["fleurs_report_gate"]
    assert gate["reportable"] is False
    assert "model" in gate["settings_mismatches"]


# ---- FLEURS split (decision 13 (a)) ----------------------------------------------------------------
def test_fleurs_main_result_is_the_test_split(fake):
    # ERUN-12 (decision 13 (a): "The main FLEURS edge result uses the test split only. The
    # validation split is reported separately, with the caveat")
    _, out = _fleurs(fake)
    s = _json(out.out_dir / "summary.json")
    assert s["main_split"] == "test"
    assert s["summary"]["overall"]["n_spans"] == 4  # room, leak_year, cross, rare
    assert s["validation_summary"]["overall"]["n_spans"] == 1  # dev/price
    assert s["validation_caveat"] == E.VALIDATION_CAVEAT
    test_ids = {r["clip_id"] for r in _records(out) if r["clip_id"].startswith("test/")}
    assert test_ids == {"test/room.wav", "test/leak_year.wav", "test/cross.wav", "test/rare.wav"}
    assert "dev/price.wav" in {r["clip_id"] for r in _records(out)}


# ---- reading the run back (decisions 1, 7) ----------------------------------------------------------
def test_records_rebuild_edge_results(fake):
    # ERUN-13 (0001 §9; decision 12): scores.jsonl rebuilds edge SpanResults (model, per-piece,
    # piece_cross) and summarize gives the TVSpeech summary again
    _, out = _tv(fake)
    res = mod("eval.run_io").span_results_from_records(_records(out))
    assert res and all(r.model == "edge" and r.scorer == "ctc" for r in res)
    assert all(r.per_piece_digit is not None and r.per_piece_cardinal is not None for r in res)
    s = _json(out.out_dir / "summary.json")
    again = mod("eval.metrics").summarize(res, s["eps"], None, n_resamples=s["n_resamples"], seed=s["seed"])
    for key in ("n_spans", "n_main", "n_digit_leak", "n_piece_cross", "win_rate_cardinal", "mean_delta"):
        assert again["overall"][key] == s["summary"]["overall"][key], key


@pytest.mark.parametrize("which", ["tvspeech", "fleurs"])
def test_resummarize_reads_an_edge_run(fake, which):
    # ERUN-14 (decision 1; 0004 §5.2): re-summarizing an edge run (eps_dec null) works and gives
    # the same clip summary; for FLEURS the main result is the test split there too
    man, out = (_tv(fake) if which == "tvspeech" else _fleurs(fake))
    doc = mod("eval.resummarize").resummarize(out.out_dir, man, fake.tmp / f"resum_{which}.json")
    s = _json(out.out_dir / "summary.json")
    assert doc["eps_dec"] is None
    assert doc["summary"]["overall"]["n_spans"] == s["summary"]["overall"]["n_spans"]
    assert doc["summary"]["overall"]["win_rate_cardinal"] == s["summary"]["overall"]["win_rate_cardinal"]


def test_winners_of_an_edge_run_use_80_ms_frames(fake):
    # ERUN-15 (decision 7: frames_to_seconds recomputed; 0008 unchanged otherwise): the winners
    # file of an edge run (eps_dec null) gives span durations from W at 0.08 s per frame
    man, out = _fleurs(fake)
    target = mod("eval.winners").export_winners(out.out_dir, man, fake.tmp / "winners.jsonl")
    rows = [json.loads(x) for x in Path(target).read_text(encoding="utf-8").splitlines()]
    room = next(r for r in rows if r["clip_id"] == "test/room.wav")
    w = next(r["window"] for r in _records(out) if r["clip_id"] == "test/room.wav" and r["main"])
    span = next(s for s in room["spans"] if s["status"] != "single_digit")
    assert span["span_duration"] == pytest.approx(round((w[1] - w[0]) * 0.08, 3))


def test_the_cli_runs_edge_by_default(fake):
    # ERUN-16 (decision 1): `main` without --model runs edge; --model accepts edge and model_a
    man = fake.manifest("tvspeech", "tvspeech", TV)
    rc = mod("eval.run").main(["--manifest", str(man), "--out", str(fake.tmp / "cli"),
                               "--data-root", str(fake.data)])
    assert rc in (0, 3)
    assert _json(fake.tmp / "cli" / "summary.json")["model"] == "edge"
    with pytest.raises(SystemExit):
        mod("eval.run").main(["--manifest", str(man), "--out", str(fake.tmp / "cli2"), "--model", "model_b"])


# ---- model A history stays readable (decision 1) ---------------------------------------------------
def test_records_without_a_model_are_model_a(tmp_path):
    # ERUN-17 (decision 1: model A's runs stay as history, readable): a record set without the
    # `model` key (every run before 0010) rebuilds as model A, with the 0002 scorer rule
    base = {
        "dataset": "fleurs_th_th", "clip_id": "c1", "span_id": "s0", "format": "plain", "main": True,
        "span_text": "20", "value": 20, "span_start": 0, "span_end": 4, "window": [0, 5], "sum_logprob": -5.0,
        "n_frames": 5, "n_blank": 1, "n_chars": 4, "per_char": -1.25, "sentence_loss": 10.0, "scorer": "ctc",
        "dec_span_ce": 3.0, "dec_n_tokens": 2, "dec_mean_ce": 1.5, "dec_sentence_ce": 9.0,
        "dec_prior_subtracted": 1.0, "bpe_cross": False, "span_bpe_cross": False, "digit_leak": False,
        "digit_leak_p": 0.01, "latin_adjacent": False, "multi_span": False, "single_digit": False, "label": None,
        "tv_arabic_digits": False,
    }
    recs = [dict(base, reading="digit", text="abcd", span_score=-1.0),
            dict(base, reading="cardinal", text="abc", span_score=-0.9)]
    res = mod("eval.run_io").span_results_from_records(recs)
    assert [r.model for r in res] == ["model_a"]


@pytest.mark.data
def test_recorded_model_a_runs_stay_readable(data_path):
    # ERUN-18 (decision 1): every recorded run under data/runs/ still reads back, as model A
    runs = sorted(p for p in (data_path / "runs").glob("*/scores.jsonl")) if (data_path / "runs").is_dir() else []
    if not runs:
        pytest.skip("no recorded runs under data/runs/")
    io = mod("eval.run_io")
    for p in runs:
        res = io.span_results_from_records(io.read_score_records(p))
        assert res and all(r.model == "model_a" for r in res), p.parent.name
