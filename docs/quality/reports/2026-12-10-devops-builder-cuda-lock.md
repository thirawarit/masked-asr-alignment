# Phase B: `devops-builder/cuda-lock` @ 4a4f75c (0009 Clarifications 9 to 11)

- Date: 2026-12-10. Short round, as the user asked: "short qa then merge when it's done", "please do qa only necessary".
- Reviewer branch: `qa-reviewer/phase-b-cuda-lock`, from `qa-reviewer/cuda-lock-tests` @ bf9160c (the tests for Clarifications 10 and 11, base 868d079).
- Delivery: branch `devops-builder/cuda-lock` (the only ref at 4a4f75c; its worktree is `.claude/worktrees/agent-a7c62cc46d0b6b2f7`). Commits 7efb2bd (`cuda/`) and 4a4f75c (README, docker.md).
- **Verdict: PASS.** No blocking findings.

## 1. Scope of the diff
`git diff 868d079..4a4f75c --stat`: `README.md` (+44/−18 in total), `cuda/pyproject.toml` (new), `cuda/uv.lock` (new), `docs/build/docker.md` (+1).

- `tests/`: not touched (`git diff --exit-code 868d079 4a4f75c -- tests/` is empty). No violation.
- `pyproject.toml`, `uv.lock`, `src/`, `Dockerfile`, `.dockerignore`: not touched (same command, empty). The root pyproject.toml and uv.lock are byte-identical to 868d079 (Cl. 10 "What doesn't change").

## 2. Full suite on a scratch merge (Mac, static, model off)
`git merge --no-commit --no-ff 4a4f75c` into bf9160c, then `uv run --frozen pytest`, then `git merge --abort`.

| Tree | Passed | Failed | Skipped | Items |
|---|---|---|---|---|
| 868d079 (lead's figure, main checkout environment) | 1224 | 61 | 90 | 1375 |
| bf9160c + 4a4f75c (scratch merge) | **1237** | **47** | **90** | 1374 |

Every change is intended:
- −1 item: `test_cuda_packaging.py` goes from 18 to 17 items (bf9160c, the Cl. 10/11 rewrite).
- The 14 failures on 868d079 that belong to this delivery now pass. Those are the old PKG ×13 and CDOC-01. All 17 new PKG items pass (PKG-01 … 12), as do CDOC-01 … 03. CDK-01 … 12 and CDOC-04/05 skip (no CUDA image; decision 7 has not started).
- Arithmetic: 1224 − 5 (old PKG passes) + 17 (new PKG) + 1 (CDOC-01) = 1237. 61 − 14 = 47. The skips stay at 90.
- The 47 failures left are all `tests/test_edge_metrics.py` (8) and `tests/test_edge_run.py` (39), which is 0010 work not yet built. They are not from this delivery, which touches no `src/` or `tests/` file, and they were already among the 61 on 868d079.
- No other test changed from pass to fail.

## 3. Locks (offline)
- `UV_OFFLINE=1 uv lock --check` (root): passes ("Resolved 104 packages").
- `UV_OFFLINE=1 uv lock --check --project cuda`: passes ("Resolved 95 packages").
- PKG-12 (drift guard, Cl. 11 item 4) passes: every package that both locks share has the root's version.

## 4. README and docker.md against Clarifications 10 and 11
These were skimmed for blocking problems only. None found.
- Install `uv sync --frozen --project cuda`, run `uv run --frozen --project cuda …`, and the smoke check `MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen --project cuda pytest -m model -rs` match Cl. 10 and Cl. 11 item 2. The 5-clip run and the provenance check also use `--project cuda`.
- No `--extra cuda` is left in README or docker.md.
- The claims match the delivered files and the checks above: Linux x86_64 only, cu132 builds, the root package editable by path, the other packages at the root's versions, `cuda/.venv` apart from the root `.venv`, and the root lock and Docker image unchanged.
- docker.md: the new note says `cuda/` does not enter the CPU image. That is correct: the COPY allowlist (DOCK-03) does not list it.

Non-blocking, and older than this delivery: the README test totals ("1011 items … 982 passed, 29 skipped") are out of date. 0009 Clarification 7 already gives that update to devops-builder.

## Earlier rounds
This is the first Phase B of this delivery. The PKG and CDOC-01 failures on 868d079 were the planned "fail until devops step 2" items from 0009 Phase A, not a repeated defect.
