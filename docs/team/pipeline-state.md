## Pipeline State — v17 (2026-11-26)
Current stage: BUILD for 0004 decision 3 (group-level CI), inside Stage 5; next: dispatch evaluation-analyst
Done: user "merge and commit first": merged `qa-reviewer/phase-a-0004-group-ci` (merge eeebffb, --no-ff, via a helper agent because the lead session has no shell); main suite 601 items: 89 fail (all missing 0004 functionality) / 493 pass / 19 skip; 0004, asr-models.md v2 and this file committed after the merge
Done: qa Phase A first delivery (`qa-reviewer/phase-a-0004-group-ci` @ 167a856, tests/ + docs/quality/ only, no attribution lines): 70 new items (GRP, CBOOT, GCI, RGRP), 579 total; real code 67 fail (missing eval.groups, cluster bootstrap, metrics.group_cis, eval.resummarize, summary keys) / 493 pass / 19 skip; reference impl only in the scratchpad (560 pass / 19 skip with it); proposed interfaces in docs/quality/catalog.md
Done: user decided the minimum group count ("Undefined below 10 (Recommended)") → 0004 §5.1; lead decisions Q2–Q5 → 0004 §5.2 (separate group_ci section; resummarize refuses a changed manifest sha256; TVSpeech ids must match the pattern; first-appearance group order, exact [0.754, 0.960])
Done: qa Phase A update (225672b, tests/ + docs/quality/ only, no attribution lines): +22 items, 601 total; real code 89 fail (all missing functionality) / 493 pass / 19 skip; with the scratchpad reference impl 582 pass / 19 skip; PLAN-17/18 closed; lead decision: mean Δ group CI gated on n_groups_ctc (0004 §5.2)
Waiting for: evaluation-analyst build of 0004 decision 3 (definition of done: GRP, CBOOT, GCI, RGRP tests); then qa Phase B → merge → TVSpeech re-report with both CIs → FLEURS run; merge of `evaluation-analyst/tvspeech-run-2` (8c96153); the PLAN-03 criterion [DECIDE], then evaluation-analyst build → qa Phase B → merge; then FLEURS run; merge of `evaluation-analyst/tvspeech-run-2` (8c96153, draft report; will be re-reported with group CIs and the upper-bound caveat); still open: the PLAN-03 criterion [DECIDE]
Done: user approved 0004 §3 grouping keys ("Approve as proposed (Recommended)") and the overlap outcome ("Caveat, then continue (Recommended)"); 0004 v2 fully Accepted (uncommitted)
Done: asr-model-scout overlap check (docs/research/asr-models.md v2 §7, uncommitted on the main checkout): verdict unknown; card says "TVSpeech is 100 % clean" with no method; GigaSpeech2 shared-channel overlap possible; decoder 462/462 reported as an upper bound; read TVSpeech metadata through the Hub dataset-viewer API (metadata only, no inference)
Done: data-curator grouping-key note (reply only, no files): TVSpeech key `clip_id.rsplit("_", 2)[0]` (18 videos / 16 scored); FLEURS `fleurs_sentence_id` (495 groups), no speaker id, gender all FEMALE
Done: user answered the gate before FLEURS (verbatim): leak rule "Keep 0.5 (Recommended)"; tie values "Fix as is (Recommended)"; CI level "Add as a second CI (Recommended)"; overlap "Check it (Recommended)" → docs/decisions/0004-tvspeech-calibration-and-group-ci.md (uncommitted)
Done: evaluation-analyst TVSpeech run (`evaluation-analyst/tvspeech-run-2` @ 8c96153, docs/reports/2026-11-25-tvspeech-run.md only, Draft, no attribution lines): run 20261125-tvspeech-full-b69f3be at commit b69f3be, git_dirty false, 570/570 clips, 0 clip errors, exit 0, 276 s; prior check passed (gap 0.00; decoder 58/58 digit, 404/404 cardinal); silver combined 455/461 (98.7 %), CTC 441/462, decoder 462/462; cardinal win rate price 1.00 (12), time 1.00 (5), phone no data, date 0.43 (69), plain 0.93 (377), overall 0.86 (463); leak posterior not bimodal on TVSpeech (253/470 spans in 0.15–0.88); 463 spans from only 16 source videos; suite 490 pass / 19 skip
Leftover: empty branch `evaluation-analyst/tvspeech-run` at b69f3be from the stopped first dispatch (no commits, no worktree); no partial run folders
Lead decision: Stage 5 step 1 runs TVSpeech only and stops. FLEURS waits for the user, because 0001 §6 and 0002 change 5 fix ε and ε_dec on TTS and TVSpeech before any FLEURS run, and keeping or changing them is the user's call
Done: user merged `evaluation-analyst/eval-build` (e35e47e), `data-curator/constants-and-fixtures` (411fcbb) and `qa-reviewer/phase-b-eval-build` (4d2c1eb); main suite 509 items: 490 pass / 19 skip (model gate), 0 fail
Done: qa re-check (fa8dcb0, tests/ + docs/quality/ only, no attribution lines): both branches pass with notes; B1, N2, N3, N4 fixed; RUND-22..27 added; merged temp checkout 509 items: 490 pass / 19 skip without the model, 509 pass with it; remaining notes R1 (gate ignores git_dirty, as decided), R2 (no git → commit "unknown" matches), N5, N6
Done: evaluation-analyst fix round 1 (5800114, eval/run.py + eval/bootstrap.py only, no attribution lines): B1 fix (a), N2 settings check in the FLEURS gate, N4 gate fields, N3 __all__; merged temp checkout 501 items: 482 pass / 19 skip without the model, 501 pass with it
Done: qa Phase B (`qa-reviewer/phase-b-eval-build` @ a478e26, tests/ + docs/quality/ only, no attribution lines): eval build FAIL on B1 (summary.json shows n_single_digit = 0; the true count is only in exclusions), data branch pass with notes (N5, N6); all safety checks OK; merged temp checkout: 501 items, 499 pass / 2 fail (RUND-06, E2E-03, both B1) with the model; EVM-44 test data fixed per cl. 14; PLAN-03 is now model-gated test E2E-01; TTS through eval.run: combined 6/6, CTC 5/6, decoder 6/6
Lead decisions (qa questions): B1 fix (a), true single-digit counts per format group and overall (0001 §8); FLEURS gate also checks that the TVSpeech run used the same eps, eps_dec, leak threshold and commit (N2), requires n_selected == n_manifest and shows n_error (N4); an undefined prior check is a STOP, as built, and qa adds a test (N1); N3 bootstrap __all__ fixed; N5/N6 left as notes
Pending user decision: PLAN-03 criterion (qa proposal: all 6 scored with one span of the right format; combined 6/6 with no tie; CTC alone misses only digit_leak spans, at most 1 of 6; alternatives: (a) combined 6/6 only, (b) also decoder alone 6/6)
Done: evaluation-analyst eval build (9db9dd3 metrics/bootstrap/run_io, 68baf0a run driver): only src/masked_asr_alignment/eval/ touched, no attribution lines, nothing in data/runs/; suite 428 / 1 / 16 without the model, 444 / 1 / 0 with it; the one failure is EVM-44, which conflicts with 0002 cl. 14; end-to-end check: TTS combined 6/6, CTC alone 5/6; 5 TVSpeech clips: 10 spans scored, silver 8/8 (1 tie, 1 latin_adjacent), prior gap 0; 0.57 s/clip TTS, 1.12 s/clip TVSpeech
Lead decisions (evaluation-analyst questions): EVM-44: the spec wins, qa fixes the test data to at least 10 decoder-decided spans and keeps the assertions; tv_arabic_digits and bpe_cross are scored, flagged and counted, not dropped; approximations under format "n/a"; the real single-digit count must reach summary.json (qa checks); exact sentence ties, variants over the token limit, clip_error (stop after more than 10) and the file-based FLEURS gate accepted as built; PLAN-03 pass criterion: qa proposes, the user decides
Resumed 2026-11-25: user "approve" after the second pause (a first dispatch earlier the same day was stopped before any commit); both agents re-dispatched with the same briefs
Done: data-curator constants-and-fixtures (74e07da; 3d4606e clips.py plain import, 74e07da data.fixtures `load_tts_fixtures`/`TtsFixture`/`build_tts_manifest` + `manifest.write_manifest_records`): only src/masked_asr_alignment/data/ touched, no attribution lines; wrote data/synthetic/tts_kanya/manifest.jsonl + manifest.meta.json, wavs and cases.json unchanged; suite 353 pass / 76 fail (eval missing) / 16 skip; qa Phase B waits for the eval delivery so both are reviewed together
Lead decisions (data-curator questions): min20 keeps the spaced text from the sanity run ("ใช้เวลา 20 นาที"); spaces are removed by normalization (0001 §3.5) and the decoder gets the same unspaced text (0002 change 3), so scored targets are identical and any BPE crossing shows up either way; fixture formats stay fixed in `fixtures.CASES` as the known truth, and qa may test that `detect_spans` agrees (a mismatch is a failure to report, not to hide); the licence string is enough for git-ignored, local, test-only files; the PLAN-03 pass criterion is for qa to propose at Phase B, the user decides
Done: user merged `alignment-engineer/align-scoring-build` (ef12aab) and `qa-reviewer/phase-b-align-scoring` (0ec6065); main suite 445 items: 353 pass / 76 fail (eval missing only) / 16 skip (model gate)
Done: qa Phase B on align/scoring: pass with notes (N1–N4), no blocking issues, all safety checks OK, sanity run reproduced exactly; suite 445 items
Lead decisions (qa questions): loader keeps the commit check, the run manifest records the weights sha256 from the download records (N3); decoder-token-limit overflows are their own counted exclusion `decoder_too_long` in eval (N4); data-curator adds a TTS fixture manifest under data/synthetic/ with the clips.py fallback change, so PLAN-03 becomes a test
Done: alignment-engineer build (2f20090): 340 pass / 76 fail (eval missing) / 9 skip; with model 349 / 76 / 0; sanity: combined scorer 6/6 TTS, CTC alone 5/6; peak 4.4 GB MPS, 0.43–0.77 s per clip
Lead decisions (alignment-engineer questions): BOOTSTRAP_SEED = 20261121; decoder sentence CE excludes <|endoftext|> (DEC-13); align.model.head_symbols/load_model_a/load_tokenizer/models_dir public for evaluation-analyst; encode_target rejects whitespace, decoder_delta needs both main scores; year spans include ปี per 0001 §4
Tracked: after the merge, data-curator replaces the clips.py fallback with `from masked_asr_alignment.constants import MAX_CLIP_SECONDS` (30.0)
Done: user merged `thai-number-builder/numbers-build` (185baaa), `qa-reviewer/phase-b-numbers-build` (ded698c) and `data-curator/numbers-coverage-scouting` (87d0556); main suite 261 pass / 155 fail (missing align, scoring, eval, constants) / 9 skip
Done: qa re-check (ee1cfa6): pass with notes; 425 items, 261 pass / 155 ModuleNotFoundError / 9 skip; one known wrong scored span (ปีที่สี่สิบล้าน → 40,000,000, recorded in 0003)
Done: thai-number-builder B1 + N1 fix (cd2ace2): 247 pass / 155 fail (missing modules) / 9 skip with F3 tests; TVSpeech 12 / 8 / 0 / 74 / 692 (+53 single-digit ordinals, left out); scored silver set unchanged except N3 → 4000
Done: qa Phase B on numbers @ 862d973: FAIL on B1 (วันที่ + number word split by newmm); claims and dry-run counts confirmed; suite 411 items: 244 pass / 9 skip / 158 fail (155 missing modules, 3 B1)
Done: thai-number-builder ":" → จุด fix (862d973); dry-run counts unchanged; lead verified only numbers/ touched, no attribution lines
Done: thai-number-builder revision (60936e1, rebased on 8dd8493): 0003 rules 1–6; 205 pass / 155 fail (missing align, scoring, eval, constants) / 9 skip; dry run FLEURS price 6 / time 21 / phone 0 / date 112 / plain 316; TVSpeech 12 / 8 / 0 / 73 / 640; TVSpeech date silver 36 digit / 33 cardinal
Done: data-curator scouting (1a3b898, docs only, nothing downloaded): no open corpus has natural phone numbers; best is Porjai Central (CC-BY-SA-4.0, 7.48 GB, read prompts: 393 phone recordings of 15 numbers, ~33k price rows, ~330 clock times mostly โมง/ทุ่ม); Stage A proposal 1.92 GB (4 Porjai shards + BOTNOI test, non-commercial, 8 kHz); lead recommends holding downloads for Gate 4 per 0003 decision 7
Done: user approved 0003 decisions 1–7 and merged `qa-reviewer/plan-13-15` (merge 8dd8493); MAN-01..10 pass on the main checkout (11 tests)
Done: thai-number-builder build (07a28f0): 164 numbers + limits tests pass, 184 total pass; dry run: phone 0 spans in both sets, price 0 FLEURS / 12 TVSpeech → 0003
Lead decisions (qa questions): PLAN-16 interface `write_run_manifest(..., data_manifests: Mapping[str, Path])` storing {dataset: {path, sha256}} accepted, for evaluation-analyst; MAN tests keep failing (not skipping) when raw/ exists but interim/ is missing, so a missing data build is visible
Done: user merged `data-curator/data-build` and `qa-reviewer/phase-b-data-build`; 0002 decision G accepted; `__pycache__/` added to .gitignore
Done: data-curator build (3442235): FLEURS 1,447 kept / 13 dropped, TVSpeech 570; manifests in data/interim/manifests/; qa Phase B: pass with notes (N1–N6 non-blocking), 41 pass / 9 skip / 298 fail (missing modules only)
Done: user merged `qa-reviewer/phase-a-0001-tests` (merge ea7fb01); 0002 decision F accepted
Done: qa-reviewer round 2 (23524ba): 348 tests; lead re-ran plain `uv run --frozen pytest`: 29 pass, 9 skipped (model gate), 310 fail (309 missing modules, DATA-06 no FLEURS loader); only tests/ and docs/quality/ touched; based on f2b44a7
Done: 0002 decision E accepted; docs + pyproject.toml/uv.lock committed on the main branch
Done: qa-reviewer 0002 update (c51d510): 334 tests in 17 files; branch touches only tests/ and docs/quality/
Done: 0002 accepted; pyarrow 26.0.1 + dev pytest 9.2.0 added to pyproject.toml/uv.lock (uncommitted, main checkout)
Done: qa-reviewer Phase A (8bfa7e3): 261 tests, 233 fail on missing modules as expected; needs pytest dev group + pyarrow in pyproject/uv.lock
Done: alignment-engineer decoder smoke test (d1d9773): decoder right on 6/6 TTS clips incl. both years; TTS fixtures copied to data/synthetic/tts_kanya/ (0001 decision 5)

### Pending user decisions
| # | Question or item | Raised by | Since |
|---|---|---|---|
| 1 | Merge branch `data-curator/dataset-proposal` (74d0b07, adds docs/research/datasets.md) | research-lead | 2026-11-20 |
| 2 | Merge branch `data-curator/gate1-downloads` (849168a, adds docs/research/datasets-downloaded.md) | research-lead | 2026-11-20 |
| 3 | Merge branch `alignment-engineer/model-a-smoke-test` (d1d9773, adds align/smoke_test.py; exploratory, not QA-checked) | research-lead | 2026-11-21 |

### Gate 1 model download + smoke test (done 2026-11-21)
- Model A @ pinned revisions → models/ (encoder model.safetensors 3.06 GB incl. decoder, head 117 MB), SHA256 verified; downloaded with HF_HUB_DISABLE_XET=1 after Xet stalled
- MPS emissions 0.23 s/clip; forced_align CPU-only; peak footprint 2.8 GB
- Blocking finding: head writes Arabic digits for years/dates ("digit leak") → 0001 §7

### Gate 1 downloads (done 2026-11-20)
- FLEURS th_th test + dev @ 70bb2e8: 1,460 clips, 4.85 h, 16 kHz, 842.5 MB, hashes verified → data/raw/fleurs_th_th/
- TVSpeech test @ b5cca17: 570 clips, 3.75 h, 16 kHz, max 29.74 s, 431.6 MB, hash verified → data/raw/tvspeech/

### Decisions
| Date | Decision | Record |
|---|---|---|
| 2026-11-25 | 0004: leak threshold stays 0.5; ε 0.02 and ε_dec 0.5 fixed before FLEURS; group-level cluster-bootstrap CI added as a second CI (keys pending); training-overlap check by asr-model-scout | docs/decisions/0004-tvspeech-calibration-and-group-ci.md |
| 2026-11-20 | Gate 1 accepted: model A only; Minimal data (≈1.5 GB); non-commercial research, share-alike OK, no gated/account data; no test set for now | docs/decisions/0000-gate-1-model-and-data.md |
| 2026-11-21 | 0003 accepted: "N ปี" → plain, date = calendar only; clock-time pair as built; TVSpeech Arabic digits kept and flagged `tv_arabic_digits`; "สามสี่" pairs are approximations unless a date cue precedes (excluded, counted); 4-digit year rule only without a following unit; more currencies, เหรียญ only as เหรียญสหรัฐ; continue build + data-curator scouting, revisit at Gate 4 | docs/decisions/0003-number-formats-and-coverage.md |
| 2026-11-21 | 0002 decision G accepted: clarification 17 (§3.5 also removes U+200B, U+200C, U+200D, U+FEFF) | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | 0002 decision F accepted: clarifications 12–16 (deciding scorer's tie only in span-vs-sentence; bpe_cross denominator; bootstrap skips empty resamples, CI undefined below 10 decoder spans; bpe_cross out of decoder flip share; bpe_cross if either candidate crosses) | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | 0002 decision E accepted: clarifications 7–11 (decoder cross-check vs its own sentence CE; mean Δ per scorer; bpe_cross share two ways; agreement excludes either-scorer ties; model tests gated by MASKED_ASR_RUN_MODEL=1) | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | 0002 accepted: Whisper decoder scores all spans, decides digit_leak spans; summed span CE; ε_dec 0.5 [to calibrate]; clarifications 1–6; pyarrow + pytest added | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | Gate 2 accepted: digit-leak spans flagged and excluded, plus a Whisper-decoder smoke test; add pyarrow; main measure = mean per frame over the common window W; drop the 13 clips over 30 s; TTS clips kept as local fixtures | docs/decisions/0001-scoring-method.md |

### History
| Date | From stage | To stage | Why |
|---|---|---|---|
| 2026-11-20 | — | START | Team created; roster v1 approved |
| 2026-11-20 | START | SCOUTING | User: "start stage 1 scouting". Dispatched asr-model-scout and data-curator (Phase 1, propose only; no downloads) |
| 2026-11-20 | SCOUTING | GATE_1 | Both proposals complete. Answered internally: Mac is M4 Pro, 24 GB RAM (covers all candidates) |
| 2026-11-20 | GATE_1 | METHOD_SPEC | User: "go with your recommendations" |
| 2026-11-21 | METHOD_SPEC | GATE_2 | Downloads and smoke test done; 0001 drafted (Proposed) |
| 2026-11-21 | GATE_2 | TEST_SPEC | User: "approve". Dispatched qa-reviewer Phase A; alignment-engineer decoder smoke test (approved in 0001 decision 1) |
| 2026-11-21 | TEST_SPEC | BUILD | User: "merge and approve". Merged Phase A tests (ea7fb01, 348 tests); dispatched data-curator build |
| 2026-11-26 | GATE_MERGE (0004 tests) | BUILD (0004) | User: "merge and commit first". Merged qa Phase A tests (eeebffb); docs committed |
| 2026-11-25 | GATE before FLEURS | TEST_SPEC (0004) | User approved 0004 incl. §3 keys and the overlap caveat; dispatched qa-reviewer Phase A |
| 2026-11-25 | EXPERIMENT step 1 | GATE before FLEURS | TVSpeech run done, prior check passed; calibration questions for the user |
| 2026-11-25 | BUILD done | EXPERIMENT step 1 | User: "go next". Dispatched evaluation-analyst: full TVSpeech run and draft report, no FLEURS |
| 2026-11-25 | BUILD step 4 | BUILD done | User: "merge and commit first". Eval build, data fixtures and their qa tests merged |
| 2026-11-25 | BUILD step 3 done | BUILD step 4 | User: "approve" (after two pauses). Dispatched evaluation-analyst (eval build) and data-curator (constant import + TTS fixtures) |
| 2026-11-22 | BUILD step 3 | BUILD step 3 done | User: "merge and commit". Align/scoring build and its qa tests merged |
| 2026-11-22 | BUILD step 2 | BUILD step 3 | User: "approve". Dispatched alignment-engineer |
| 2026-11-21 | BUILD step 2 | BUILD step 2 done | User: "merge and commit". Numbers build, its qa tests and the data scouting merged; 0003 committed |
| 2026-11-21 | BUILD step 1 | BUILD step 2 | User: "merge, approve and commit". Data build merged; dispatched thai-number-builder |
