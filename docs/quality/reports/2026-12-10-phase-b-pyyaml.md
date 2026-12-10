# Phase B (short): pyyaml as a direct dependency

- Date: 2026-12-10. Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-pyyaml`.
- Base: `claude-opus-5-5/masked-asr-alignment` @ `fef368a`.
- Spec: 0010 clarification 13 (c). The user's answer, verbatim: "Yes, add it (Recommended)". devops-builder adds pyyaml to `pyproject.toml` and the lock; qa runs a short check.
- Delivery: `devops-builder/pyyaml` @ `1f955f4` (one commit on `fef368a`), worktree `.claude/worktrees/agent-a66cba498cfed1602`.

## Verdict

**Pass.** There are no blocking findings. This branch has not been reviewed in an earlier round.

## Checks

| # | Check | Result |
|---|---|---|
| 1 | The diff against `fef368a` touches only `Dockerfile`, `docs/build/docker.md`, `pyproject.toml` and `uv.lock` | pass: 4 files, +17 / -3. No `tests/` or `src/` change |
| 2 | The lock diff is exactly 2 added lines, with no version or hash change and the same package count | pass |
| 3 | `uv lock --check --offline` in the builder worktree | pass: "Resolved 104 packages" |
| 4 | Suite outcomes unchanged against `fef368a` | pass: all 1368 items have the same outcome (JUnit comparison, 0 changed, none added or removed) |
| 5 | Docker static tests | pass: 68 passed / 21 skipped (`test_docker_static` + `test_docker_cuda_static`), the same as in the 2026-12-09 round |

The builder worktree matches `1f955f4` exactly. I compared a `git archive` export of the commit with the worktree, ignoring `.venv` and caches, and found no difference. So the runs below test the committed tree.

## Details

- **`pyproject.toml:14`:** one line added, `"pyyaml>=6.0.3"`, in `[project].dependencies`, in alphabetical order.
- **`uv.lock`** (`--numstat`: 2 added, 0 removed):
  - `{ name = "pyyaml" }` in the project's `dependencies` (`uv.lock:915`);
  - `{ name = "pyyaml", specifier = ">=6.0.3" }` in its `requires-dist` (`uv.lock:944`).

  `[[package]]` count: 104 at base and 104 on the branch. The `pyyaml` entry is still 6.0.3 (`uv.lock:1736-1737`), and since no line was removed, no version or hash changed. `pyyaml` was already locked through `huggingface-hub` (`uv.lock:540`) and `transformers` (`uv.lock:2340`). This matches docker.md's claim.
- **`Dockerfile:125`:** the only change is that `yaml` is added to the final import check, between `sentencepiece` and `masked_asr_alignment`. The `uv sync --frozen` steps are unchanged.
- **`docs/build/docker.md`:** the "Files" line, a status line ("Not rebuilt since `pyyaml` became a direct dependency"), the import-check list, a new "pyyaml (0010)" section that quotes the user's answer verbatim, and an open item for the rebuild. All of it is accurate against the diff.
- **Project limits:** nothing new. No `src/` change, and no network call (the lock was regenerated offline, and the check above is offline).

## Counts (`pytest`, model gate off; passed / failed / errors / skipped)

Without the `animations` extra (plain `uv sync --frozen`, 1368 items):

| Tree | Counts | Change from base |
|---|---|---|
| base `fef368a` (this worktree) | 1138 / 106 / 34 / 90 | none |
| `1f955f4` (builder worktree, `uv --directory … run --frozen pytest`) | **1138 / 106 / 34 / 90** | none: 0 items changed outcome |

- The branch figure matches the builder's report.
- The main-checkout reference with the extra is 1148 / 106 / 34 / 80. The 10-item difference is the ANIM items that skip without manim. It comes from the environment, not from this delivery.
- All 106 failures and 34 errors were already present at base. They are Phase A tests for work not yet delivered, plus the 0009 PKG/CDOC items:
  - `test_edge_convert` 23, `test_edge_loader` 22, `test_edge_pieces` 13, `test_edge_safety` 12, `test_edge_constants` 8, `test_edge_metrics` 8, `test_edge_run` 5 (+ 34 errors), `test_edge_packaging` 1 (sentencepiece encoding);
  - `test_cuda_packaging` 13, `test_cuda_docs` 1.
- `test_edge_convert.py` imports `yaml` at module level (`tests/test_edge_convert.py:69`). It now imports a direct dependency instead of a transitive one, which is what 13 (c) asked for.

## Non-blocking

- N1: the image has not been rebuilt (the Docker daemon is down), so the new `import yaml` in the build's final check is verified only statically. docker.md records this itself under "Open questions". The fix is to rebuild when the daemon is running. The same open item exists for sentencepiece (2026-12-09, N1) and for Manim as an extra (2026-12-08).
