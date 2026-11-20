## Pipeline State — v4 (2026-11-20)
Current stage: METHOD_SPEC (Stage 2), with approved downloads running
Waiting for: data-curator (download FLEURS th_th test/validation + TVSpeech), alignment-engineer (download model A + smoke test / feasibility note); then research-lead drafts `docs/decisions/0001-scoring-method.md`

### Pending user decisions
| # | Question or item | Raised by | Since |
|---|---|---|---|
| 1 | Merge branch `data-curator/dataset-proposal` (74d0b07, adds docs/research/datasets.md) | research-lead | 2026-11-20 |

### Decisions
| Date | Decision | Record |
|---|---|---|
| 2026-11-20 | Gate 1 accepted: model A only; Minimal data (≈1.5 GB); non-commercial research, share-alike OK, no gated/account data; no test set for now | docs/decisions/0000-gate-1-model-and-data.md |

### History
| Date | From stage | To stage | Why |
|---|---|---|---|
| 2026-11-20 | — | START | Team created; roster v1 approved |
| 2026-11-20 | START | SCOUTING | User: "start stage 1 scouting". Dispatched asr-model-scout and data-curator (Phase 1, propose only; no downloads) |
| 2026-11-20 | SCOUTING | GATE_1 | Both proposals complete. Answered internally: Mac is M4 Pro, 24 GB RAM (covers all candidates) |
| 2026-11-20 | GATE_1 | METHOD_SPEC | User: "go with your recommendations" |
