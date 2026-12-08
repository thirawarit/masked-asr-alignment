# Phase B (short): Manim as an optional extra

- Date: 2026-12-08. Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-optional-manim` (base main ff3c9b0).
- Branches reviewed, all based on main ff3c9b0:
  - `devops-builder/optional-manim` @ 9365e8a (3f326f0, 083c3e3, c379f9a, 9365e8a)
  - `manim-animator/manim-setup-extra` @ 5aab56d (docs only)
  - this branch: the ANIM skip that the user chose
- User's decisions, 2026-12-08: "Make manim optional (Recommended)", "Delete it (Recommended)" (requirements.txt), "Skip without manim (Recommended)" (ANIM-01/02).
- Short form at the user's request. Earlier rounds: none for this change.

**Verdict: pass.** No blocking findings.

## Checks

| # | Check | Result |
|---|---|---|
| 1 | Changes to `tests/` by a builder | none on either builder branch |
| 2 | `uv.lock` diff vs main | only the project's own entry (uv.lock:908–949): `manim` moved to `[package.optional-dependencies] animations`, `marker = "extra == 'animations'"` on its requires-dist, `provides-extras` added. No other package's version, hash or marker changed, so the Linux torch (`+cpu`, CPU index) and the macOS torch (MPS) entries are unchanged. `uv lock --check --offline`: consistent with pyproject |
| 3 | `src/` imports of `manim`, `manimpango`, `cairo` | none (`git grep` at 9365e8a) |
| 4 | Full suite with the extra (devops worktree, a git checkout, model off) | **982 passed, 29 skipped, 0 failed** at c379f9a; the same with this branch's tests against that environment. DOCK static: **65/65** |
| 5 | Install without the extra (scratch export of the branch, `uv sync --frozen`) | 74 packages; `manim`, `manimpango`, `pycairo`, `moderngl`, `glcontext`, `skia-pathops` absent; `find_spec` is None for manim, manimpango, cairo. The package and its 35 submodules all import, none loads the Manim stack; torch 2.15.0, MPS available. With the extra: 99 packages, as docker.md says |
| 6 | Suite without the extra, data paths set, builder's tests | **971 passed, 35 skipped, 5 failed**: ANIM-01 ×5 (`ModuleNotFoundError: manim` in `tests/_anim_frame_runner.py:65`); ANIM-02 ×15 skipped as "font … is not installed here", which is misleading. Reproduces the builder's report |
| 7 | The same with this branch's tests | **971 passed, 40 skipped, 0 failed**: all 20 ANIM items skip with "manim is not installed (optional 'animations' extra; install with `uv sync --frozen --extra animations`)"; RUND-09 skips because the scratch copy is not a git checkout |
| 8 | Docker | daemon not running; the image is **not rebuilt** and the clean `python:3.13-slim` install is unverified (docker.md says so) |
| 9 | Scratch merge of the three branches (`git merge-tree --write-tree`) | clean; the three touch disjoint files |

## Test change on this branch (user-approved, not a loosening)

`tests/test_animation_frame.py`:
- `pytestmark` gains `skipif(importlib.util.find_spec("manim") is None, …)`. I used a `skipif` on `find_spec`, not `importorskip`, for two reasons. All 20 items stay listed, each with the reason. And collection never imports Manim, so with the extra the run is unchanged: same 20 items, same assertions, same skips (Waree and DejaVu Serif not installed on the Mac).
- `_installed_fonts()` calls `pytest.skip("manimpango is not installed …")` instead of returning an empty set. Manim requires manimpango, so the module-level skip normally comes first; this only matters if manimpango alone is missing.
- Catalog: ANIM-01/02 rows and the count history updated. No item added or removed (1011).

## Findings (non-blocking)

- N1 `README.md:29`, `docs/manim-setup.md:32` (5aab56d) and `docs/build/docker.md:75`: the Debian/Ubuntu line installs `libpango1.0-dev libcairo2-dev pkg-config` but no C compiler. `pycairo` and `manimpango` build from source on Linux, and the Dockerfile adds `build-essential` for that (Dockerfile:39). A minimal server may need `build-essential` (or `gcc`) as well.
- N2 `docs/manim-setup.md` (5aab56d): the macOS line drops `ffmpeg` from the old `brew install`, and so does the README. Both point to the table for ffmpeg, so this is acceptable. The table still lists LaTeX as needed for `MathTex`/`Tex`; that was already there and is harmless because no scene uses them.
- N3 `requirements.txt`: deleted at 9365e8a, together with its `.dockerignore` rule; no test references it. The only other mention is the history line `docs/team/pipeline-state.md:199`.
- N4 `animations/README.md:34` said plain `uv sync --frozen`; fixed on `manim-animator/manim-setup-extra`. Merge that branch along with devops'.
- N5 docker.md "Open questions" (9365e8a) still says ANIM-01 "fails instead of skipping". Once this branch is merged it skips, so devops can close that item.

## Docs accuracy

- README Quick start, README Animations, the docker.md "Manim is an optional extra" table and Troubleshooting rows, `docs/manim-setup.md` and `animations/README.md` all match `pyproject.toml` (`[project.optional-dependencies].animations = ["manim>=0.22.1"]`) and the Dockerfile. Both syncs use `--frozen --extra animations` (Dockerfile:58, 66), and the runtime sets `UV_NO_SYNC=1`, so a `uv run` in the container cannot drop Manim.
- docker.md's verified counts match mine: 982/29/0 with the extra, 971/35/5 without it, 74 and 99 packages.
