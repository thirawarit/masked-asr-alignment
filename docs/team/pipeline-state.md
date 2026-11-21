## Pipeline State — v7 (2026-11-21)
Current stage: TEST_SPEC (Stage 3)
Waiting for: qa-reviewer's round-2 follow-up (clarifications 7–11); then MERGE GATE for `qa-reviewer/phase-a-0001-tests`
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
