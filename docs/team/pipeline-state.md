## Pipeline State — v10 (2026-11-22)
Current stage: BUILD (Stage 4), step 3 of 4 done; step 4 (evaluation-analyst) not started
Waiting for: user go-ahead to dispatch evaluation-analyst (build step 4: eval/) and data-curator (clips.py constant import + TTS fixture manifest)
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
| 2026-11-22 | BUILD step 3 | BUILD step 3 done | User: "merge and commit". Align/scoring build and its qa tests merged |
| 2026-11-22 | BUILD step 2 | BUILD step 3 | User: "approve". Dispatched alignment-engineer |
| 2026-11-21 | BUILD step 2 | BUILD step 2 done | User: "merge and commit". Numbers build, its qa tests and the data scouting merged; 0003 committed |
| 2026-11-21 | BUILD step 1 | BUILD step 2 | User: "merge, approve and commit". Data build merged; dispatched thai-number-builder |
