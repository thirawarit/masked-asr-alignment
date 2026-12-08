## Team Roster — v1 (2026-11-20)

Owner: `research-lead`. This file is the source of truth for the pipeline order.

| Order | Agent | Role | Inputs | Outputs | Status |
|---|---|---|---|---|---|
| 1a | asr-model-scout | Shortlist and recommend an open Thai ASR model (research only) | user_files/requirements.md | docs/research/asr-models.md | active |
| 1b | data-curator (Phase 1) | Propose open Thai speech datasets with spoken numbers (in parallel with 1a) | user_files/requirements.md | docs/research/datasets.md | active |
| — | GATE 1 | User picks the model and datasets and approves any downloads | — | docs/decisions/ | — |
| 2 | research-lead | Draft the method spec (formats, mask rule, normalization, cross-check, tie rule) | Gate 1 decisions | docs/decisions/0001-scoring-method.md | active |
| — | GATE 2 | User approves the method spec | — | — | — |
| 3 | qa-reviewer (Phase A) | Write the tests from the approved spec | approved spec | tests/, docs/quality/catalog.md | active |
| — | MERGE GATE | User merges the test branch | — | — | — |
| 4.1 | data-curator (Phase 2) | Download approved data, build manifests | Gate 1 approval | src/…/data/, data/ (ignored) | active |
| 4.2 | thai-number-builder | Number spans and candidate transcripts | spec, manifests | src/…/numbers/ | active |
| 4.3 | alignment-engineer | Forced alignment and masked span scoring | spec, model choice, candidates | src/…/align/, src/…/scoring/ | active |
| 4.4 | evaluation-analyst | Pairwise comparison, aggregates, cross-check | spec, score records | src/…/eval/ | active |
| — | after each of 4.x | qa-reviewer (Phase B) checks the branch → MERGE GATE (user merges) → next builder | delivered branch | docs/quality/reports/ | active |
| 5 | evaluation-analyst | Run the experiment and write the report | merged pipeline | docs/reports/ | active |
| — | GATE 4 | User reviews the results | — | — | — |
| side | manim-animator | Animations, on request after Gate 2 | spec, merged outputs | animations/ | active |
| side | devops-builder | Docker, on request after Gate 2 | pyproject.toml, uv.lock | Dockerfile, .dockerignore, docs/build/docker.md | active |

Rules:
- Code-writing agents work in their own worktree on the branch `<agent>/<task>`. They never push or merge; the user merges.
- If the same failure survives two fix rounds, `research-lead` stops and asks the user.

### Change log
| Date | Change | Approved by user on |
|---|---|---|
| 2026-11-20 | v1: team created (research-lead + 8 specialists) | 2026-11-20 (plan approval) |
