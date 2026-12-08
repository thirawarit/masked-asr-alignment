# Phase B: devops-builder/verification-build (0005 §7, Docker verification build)

- Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-verification-build` (base main 27b5dfa).
- Spec: 0005 §5 (side task) and §7 ("Verification build, CPU-only torch on Linux"). Earlier round: `2026-11-26-side-tasks-manim-docker.md` (DOCK-01 … 07; N8, N11, N12).

| Branch | Commit | Base | Verdict |
|---|---|---|---|
| `devops-builder/verification-build` | e3ea5b8 (one commit) | main 27b5dfa | **pass**, with notes N13–N16; no blocking finding |
| same, re-check round 1 (§8) | 65a9e0d (one commit on e3ea5b8) | main 27b5dfa | **pass**: N8, N13, N14, N15 resolved; new notes N17 (stale after the qa merge) and N18 (information) |

§7 asks for three things: build the image, run the suite in the container, and record the base-image digests. All three are delivered. The image itself checks out against the facts I could reach read-only (§3).

## 1. Scope, tests, attribution

| Check | Result |
|---|---|
| `git diff 27b5dfa..devops-builder/verification-build --stat` | `docs/build/docker.md` only (+93 −43) |
| changes to `tests/` | none |
| attribution lines in the commit message | none |
| private paths, credentials or tokens in docker.md | none. I searched for `/Users/`, the user name, `/private/`, `/tmp/claude`, `hf_…`, `ghp_`, `api_key`, `password`, `token=` and private-key headers, with no hit. The doc uses only the `<main>` and `<repo>` placeholders. |
| image env (`docker image inspect`) | no secret. `GPG_KEY=7169605F…` is the public Python release-signing fingerprint, inherited from the `python` base image. |

## 2. Suites

### Host, on the builder's worktree (`uv --directory <builder worktree> run --frozen pytest`, model off)

| Run | Items | Passed | Skipped | Failed |
|---|---|---|---|---|
| full suite | 893 | **874** | 19 (`model`) | **0** |
| `tests/test_docker_static.py` alone (DOCK-01 … 07) | 65 | **65** | 0 | 0 |

These match the expected 874/19/0, and all 65 DOCK items still pass.

### Container, from the builder's logs (not re-run; I did not rebuild)

I read `suite-nomount.log`, `suite-mounted.log` and `suite-model.log` in the session scratchpad.

| Run | Items | Passed | Skipped | Failed | Matches docker.md |
|---|---|---|---|---|---|
| 1. image only, no mounts, model off | 871 | 747 | 122 | 2 (RUND-09, RPT-00) | yes |
| 2. data, models, repo tree read-only, model off | 893 | 872 | 20 (19 `model`, CTC-11) | 1 (RUND-09) | yes |
| 3. as 2, `MASKED_ASR_RUN_MODEL=1` | 893 | 891 | 1 (CTC-11) | 1 (RUND-09) | yes |

- **Run 2 really had the tree mounted.** Its log shows no DOCK, report-format, `data` or `synthetic` skip, so `Dockerfile`, `.dockerignore`, `animations/`, `docs/`, `/data` and `/models` were all visible. The logs do not echo the command lines, so the exact `-v` set is otherwise unverified.
- **The 871 item count (docker.md:124) is right.** On the host, `test_report_format.py` has 40 items: 14 tests over 2 reports (28), 1 FLEURS-only item, 9 caveat cases and 2 unparametrized tests. With no `docs/`, each parametrized set collapses into one skipped item, which gives 16 + 2 = 18 items, and 40 − 18 = 22 = 893 − 871.
- **docker.md:103 is right.** `git diff --stat 0c05269 27b5dfa` lists only `docs/team/pipeline-state.md`.

## 3. Image, read-only checks (no rebuild, no pull, no push)

| Fact claimed | Check | Result |
|---|---|---|
| ID `sha256:e9b2268a…c02d`, 2.64 GB, linux/arm64 | `docker image inspect` | `sha256:e9b2268ad4a04d048350d783a10822f02ec7edd2fa627bec91faa2b89873c02d`, 2,638,077,020 B, linux/arm64; user `app` |
| built from 27b5dfa | git blob hash of every file under `/app` in the image, diffed against `git ls-tree -r 27b5dfa` | **identical**: 74 files (`src/`, `tests/`, four root files) and no extra file. e3ea5b8 differs from 27b5dfa only in docker.md, so the image matches the branch too. |
| CUDA guard | `docker run --rm --network none … python -c` | `torch 2.15.0+cpu`, `torchaudio 2.11.1+cpu`, `torch.version.cuda` None, CUDA and MPS unavailable, 96 distributions, no `nvidia*`/`cuda*`/`triton*`, `align.model.device()` returns `cpu` |
| no LaTeX | `shutil.which` and `ls` in the container | `latex`, `pdflatex`, `xelatex`, `lualatex`, `dvisvgm` and `tex` are absent; no `texmf`/`texlive` tree |
| no `git`, `docs/`, `Dockerfile` or `animations/` in the image | same | all absent, which is the cause of the two container-only failures |
| base digests | `build.log:11, 36, 90` | `python:3.13-slim-trixie@sha256:168d3a5d…82a7`, `uv:0.7.8@sha256:0178a92d…1cdf`, `dockerfile:1.7@sha256:a57df69d…a33e`, all as in docker.md |
| download sizes | `build.log` layer lines | python layers 30.20 + 11.86 + 1.27 MB ≈ 43.3 MB; uv 16.49 MB; frontend 11.24 MB; python index 10.37 kB. All as in docker.md. |
| 131 s, phase times, empty cache | `build.log` | `real 131.34`; builder apt 42.5 s, runtime apt 49.4 s, first `uv sync` 58.0 s, `manimpango` built at 23.6 s; 0 `CACHED` steps |
| VM 14 CPUs, 7.75 GiB | `docker info` | 14 CPUs, 8,318,976,000 B = 7.75 GiB, server 29.8.0 |
| the `libcuda1`/`libnvidia-encode1` names in the log | `build.log:294–296` | listed under apt "Suggested packages" only, not installed |

### Render (from the two frames only)
- `render-last.png` (container) against `mac-last.png`: Latin text is in a serif face, and the right column and the caption run off the 854 px frame, as reported.
- The values shown match my earlier record: digit −0.188, cardinal −1.083, W = 30 frames.
- Thai text, including marks above and below, shapes correctly.
- See N13 for one inaccuracy in how docker.md describes the clipping.

### Unverified
- The render details: 13 animations in 7.8 s, the h264 854×480 15 fps 16.5 s mp4, and no `Tex/` cache in the media folder. I had the frames only. The image has no LaTeX, which is consistent.
- The exact `docker run` mount sets of the three suite runs (the logs do not echo them; see §2).
- The Mac MPS items, which docker.md:23–26 says were not re-run.
- The rebuild time (N14).

## 4. Findings

### Blocking
None.

### Non-blocking
- **N13. The render-clipping text understates it (docker.md:223).**
  - It names only the digit row's value (−5.63) and says "the numbers stay readable".
  - In `render-last.png`, the cardinal row's best-path log-prob shows as "−32.4", where the Mac frame has "−32.49": its last digit is cut.
  - The caption also loses its end ("…the digit path 8.").
  - Suggest naming both rows, and saying that the last digit of the cardinal value is cut.
- **N14. The rebuild figure is not measured (docker.md:83).**
  - The doc says a change to `src/` or `tests/` "only reruns the last `uv sync` (about 2 s) and the final check".
  - Per Dockerfile:57–59 and :87–88, such a change also reruns `COPY --from=builder /opt/venv` and `/app` in the runtime stage, and re-exports those layers. The venv is the bulk of the 2.64 GB.
  - Suggest marking it `[ASSUMPTION]` or measuring a rebuild.
- **N15. Wording on qa's notes (docker.md:98 and :276).**
  - :98 says N8 "recommends no change". N8 was marked information only and made no recommendation either way. The open question is fine as written.
  - :276 suggests a skip "on a missing `docs/reports/`". That would loosen RPT-00 on the host (see P2 below). The proposal below uses a narrower condition.
- **N16. My side effect.** `uv --directory` created an untracked `.venv` in the builder's worktree (uv writes a `.gitignore` inside it). No tracked file changed. It is the same effect as N10 in the earlier round.

### Earlier notes
- **N12: resolved.** docker.md:103 names the base commit, and the counts at :112–117 are current. I re-ran the host row and match it, and the container rows match the logs.
- **N8: open (information).** The digests are now recorded (docker.md:87–100). The `FROM` lines keep tags. Whether to pin is docker.md open question 1, for research-lead.
- **N11 (manim tie band in `comparison.py`): unchanged, out of scope.** This delivery touches only docker.md. The container render was `AlignmentPathDigitYear`, so N11 was not re-checked.
- **Recurrence.** No finding of an earlier round recurs as a failure.
  - RUND-09 has a new failure mode: in the earlier round's non-git copy it skipped (`returncode != 0`). In the image there is no `git` binary at all, so it raises.
  - RPT-00 failing with no `docs/` is new; that run did not exist before.

## 5. The two container-only failures: assessment and proposal (no test changed this round)

Both are environment failures, not code failures.
- RUND-09: the driver's own fallback, `run.py:116–127`, catches `OSError` and writes `git_commit: "unknown"`.
- RPT-00: docs/ is outside the image's allowlist by design.

The question was whether an environment skip keeps the host behaviour exactly as strict. It can, if the skip condition is the image's signature rather than the symptom.

### P1. RUND-09 (`tests/test_eval_run.py:309–317`)
- **Today:** `subprocess.run(["git", "rev-parse", "HEAD"], cwd=pkg, …)` raises `FileNotFoundError` when no `git` binary is on `PATH`. The test handles only a nonzero exit code.
- **Proposal:**
  - Catch **only** `FileNotFoundError` around that call.
  - In that branch, re-raise if the package sits in a git checkout (`(pkg.parents[2] / ".git").exists()`; in a worktree `.git` is a file, and `exists()` covers both).
  - Otherwise first `assert m["git_commit"] == "unknown"`, then `pytest.skip("git is not installed and this tree is not a git checkout")`.
- **Host strictness: unchanged.**
  - On the host, `git` is on `PATH`, so the branch is never entered, and line 317 runs as today.
  - A host checkout that loses `git` from `PATH` still fails, because `.git` exists.
  - `PermissionError` and other `OSError`s still fail.
  - `cwd` is the imported package's own folder, so a missing `cwd` cannot be the cause.
- **In the image:** it gains a real check. The driver's `"unknown"` fallback is asserted before the skip, and no test covers that fallback today. I searched `tests/` for `"unknown"` and found none.

### P2. RPT-00 (`tests/test_report_format.py:230–235`)
- **Today:** `assert KNOWN_REPORTS <= names` fails when `docs/` is absent. Its 38 siblings collapse to 16 empty-parameter skips.
- **Proposal:** skip only when the whole `docs/` folder is absent: `if not (REPO_ROOT / "docs").is_dir(): pytest.skip("no docs/ in this tree (the Docker image holds only src/ and tests/)")`.
- **Host strictness: unchanged.**
  - On the host, `docs/` always exists (decisions, quality, this report), so the skip never fires.
  - An empty, missing or renamed `docs/reports/`, or one known report deleted, still fails.
  - That matters, because RPT-00 is the only guard against the siblings silently skipping on an empty parameter set.
- **Why not docker.md's "missing `docs/reports/`" condition.** On a host where someone deleted `docs/reports/`, RPT-00 would skip along with every sibling, and the whole report-format check would vanish without a failure. That is a loosening.

### P3 (optional, cosmetic, qa-owned)
- The DOCK skip reason `tests/test_docker_static.py:35` reads "(0005 §5 side task not merged)".
- In the image, the true reason is that the image holds only `src/` and `tests/`.
- Suggest "no Dockerfile/.dockerignore in this tree (not merged yet, or running inside the image)". The condition stays the same.

### Expected counts if P1 and P2 are adopted
| Where | Items | Passed | Skipped | Failed |
|---|---|---|---|---|
| host, model off (unchanged) | 893 | 874 | 19 | 0 |
| container run 1 | 871 | 747 | 124 | 0 |
| container run 2 | 893 | 872 | 21 | 0 |
| container run 3 | 893 | 891 | 2 | 0 |

- The alternative is to add `git` to the runtime image and record the build commit there, for example with a build arg or label. That changes the image and the driver's provenance, so it is not proposed here.
- The catalog is not changed in this round. If P1 and P2 are approved, RUND-09 and RPT-00 keep their ids, and their catalog rows gain the skip condition.

## 6. Open questions for research-lead (first round; all answered, see §7)
1. Adopt P1 and P2 (and optionally P3)? They change test code under qa's ownership, so they need your approval and the user's.
2. N8 / docker.md open question 1: pin the base images by digest, or keep tags? qa has no recommendation either way.
3. docker.md open question 2: who fixes the container font fallback that clips text, and how? The options are a sans fallback in manim-animator's `style.py`, or a font package in the image (devops-builder). Until then, container renders are not fit for a report figure.

## 7. The user's decisions, and P1–P3 implemented (2026-12-02)

### The user's answers, verbatim (relayed by research-lead)
- Tests: "P1: RUND-09 git check, P2: RPT-00 reports check, P3: DOCK skip wording". The approved options read:
  - P1: "Skip only if git is missing AND there is no .git in the tree, after asserting that the run manifest records git_commit "unknown". This adds a check that doesn't exist today."
  - P2: "Skip only when the whole docs/ folder is absent. On the host, an empty or deleted docs/reports/ still fails."
  - P3: "Cosmetic: the DOCK tests' skip reason in the image says "side task not merged"; reword it."
- N8, base images: "Pin to digests (Recommended)". devops-builder pins them on `devops-builder/verification-build` (re-check in §8).
- Fonts: "Font fallback in style.py (Recommended)". manim-animator does it on `manim-animator/container-font`, which is not reviewed here.

### Changes (this branch; tests and catalog only)
- **P1:** `tests/test_eval_run.py:309–327` (RUND-09).
  - Only `FileNotFoundError` from `subprocess.run(["git", …])` is caught.
  - If `pkg.parents[2] / ".git"` exists, the error is re-raised.
  - Otherwise the test asserts `m["git_commit"] == "unknown"`, then skips with "git is not installed and this tree is not a git checkout".
- **P2:** `tests/test_report_format.py:230–240` (RPT-00) skips only when `REPO_ROOT / "docs"` is not a folder.
- **P3:** `tests/test_docker_static.py:35`. The reason now reads "no Dockerfile/.dockerignore in this tree (not merged yet, or running inside the image)". The condition is unchanged.
- **Catalog:** RUND-09 and RPT-00 rows, the DOCK intro, the branch line and the count history. **Total 893 items**, unchanged: no item was added or removed.

### Host strictness, checked
| Probe | Expected | Result |
|---|---|---|
| host suite, model off, this branch | 874 / 19 / 0 | **874 passed, 19 skipped, 0 failed** |
| RUND-09 in this git checkout with `PATH=/nonexistent` (no `git`) | fail, not skip | **fails** (`FileNotFoundError` re-raised) |
| RPT-00 in a scratch copy of `tests/` with an **empty** `docs/reports/` | fail | **fails** (`assert KNOWN_REPORTS <= names`) |
| RPT-00 in the same copy with **no** `docs/` | skip | **skips** with the P2 reason |

### In the image (`masked-asr-alignment:dev`, ID `e9b2268a…c02d`, not rebuilt)
- Every run used `--network none`, with this branch's `tests/` mounted read-only over `/app/tests`.
- In runs 2 and 3, `<main>/data` and `<main>/models` were also mounted read-only, together with this branch's `Dockerfile`, `.dockerignore`, `docs/` and `animations/` (the same as 27b5dfa).

| Run | Items | Passed | Skipped | Failed |
|---|---|---|---|---|
| 1. tests only | 871 | 747 | 124 | **0** |
| 2. read-only mounts, model off | 893 | 872 | 21 (19 `model`, CTC-11, RUND-09) | **0** |
| 3. as 2, `MASKED_ASR_RUN_MODEL=1` (125 s) | 893 | 891 | 2 (CTC-11, RUND-09) | **0** |

- In all three runs, the RUND-09 skip comes after its `"unknown"` assertion. That assertion passes, so the driver's fallback (`run.py:116–127`) is now tested in the image.
- The counts match the expectation in §5.

## 8. Re-check, round 1: `devops-builder/verification-build` @ 65a9e0d (2026-12-02)
- One commit on e3ea5b8: `Dockerfile` (+11 −8) and `docs/build/docker.md` (+66 −16).
- Nothing changed under `tests/` or `src/`. No attribution lines.

| Branch | Commit | Verdict |
|---|---|---|
| `devops-builder/verification-build` | 65a9e0d | **pass**: N8, N13, N14 resolved; N15 resolved except that open question 1 is now stale (N17) |

No finding of round 0 recurs. No blocking finding.

### Checks
| Check | Result |
|---|---|
| digests equal those recorded at e3ea5b8 | **yes**. `# syntax=docker/dockerfile:1.7@sha256:a57df69d…a33e`, `uv:0.7.8@sha256:0178a92d…1cdf`, and both `python:3.13-slim-trixie@sha256:168d3a5d…82a7` lines (builder and runtime): full 64-hex match with `build.log:11, 36, 90` and the docker.md table. |
| removed build args `PYTHON_VERSION`, `DEBIAN_RELEASE`, `UV_VERSION` | `git grep` at 65a9e0d finds **no reference** anywhere in the tree. `APP_UID`/`APP_GID` stay. docker.md "Build arguments" was updated to match. |
| DOCK-01 … 07 at 65a9e0d | **65 / 65 pass**. DOCK-05 still checks a real value: it takes the text after `python:` (`3.13-slim-trixie@sha256:…`) and requires it to start with `3.13`. |
| host suite at 65a9e0d, model off | **874 passed, 19 skipped, 0 failed** |
| image ID unchanged (`docker image inspect`, read-only) | **yes**. `sha256:e9b2268ad4a04d048350d783a10822f02ec7edd2fa627bec91faa2b89873c02d`, 2,638,077,020 B. `Created` is still `2026-12-02T07:39:02.829Z`, so the pinned rebuild reused the first build's image. |
| cache-only rebuild, 5.7 s, every step `CACHED` | **unverified** (no rebuild log given). The unchanged ID and `Created` timestamp are consistent with it. |
| N13 (docker.md:247–253) | **resolved**. Both rows are named, the cardinal "−32.4" for −32.49 is stated, and the caption is "cut after 'the d'", which matches `render-last.png`. Container renders are now "not report figures" until the font fix lands. |
| N14 (docker.md:81–86) | **resolved**. The rebuild after a `src/`/`tests/` change is marked "not measured" and `[ASSUMPTION]`, and the steps it reruns are listed correctly. The per-step times (1.8 s, 4.8 s, 1.9 s, 4.0 s) match `build.log` steps #20, #21, #24 and #25. |
| N15 (docker.md:101 and open questions) | **resolved**. The "recommends no change" text is gone; pinning cites the user's decision. Open question 1 now cites a proposal "with the user"; see N17. |
| N8 | **closed**: pinned, with an "Updating the base images" procedure and a digest history table. |
| H100 note (docker.md:277–292) | **matches the decision.** It is headed "A future direction only. Not supported now, and nothing in the image or the code changes for it" and quotes "Note it for later (Recommended)". The Dockerfile diff changes only the `FROM`/`# syntax` references and comments. `src/` is untouched, and the CUDA guard and CPU-only lock stay. The four needs it lists (CUDA torch build, separate lock or target, CUDA device selection in `align/`, NVIDIA Container Toolkit) are the ones in 0005 §8. [DEPENDS ON UNAPPROVED: 0005 §8 is uncommitted on main; I read the working copy.] |
| private paths, secrets | none in the diff (the same search as §1) |

### New notes
- **N17 (docker.md, stale after the merge of this qa branch).**
  - docker.md describes the container counts at 27b5dfa: RUND-09 "fails in the container in every configuration" (:137), run tables with 1–2 failures, and open question 1 "a proposal is with the user" (:322).
  - Once `qa-reviewer/phase-b-verification-build` is merged, the container gives 747/124/0, 872/21/0 and 891/2/0.
  - Suggest that devops-builder updates those lines and closes open question 1 after that merge. Correct at its base, so not blocking.
- **N18 (information, DOCK-05).** DOCK-05 checks the tag text only. With `tag@digest`, Docker uses the digest, so a digest bumped to a different Python minor version with the tag left unchanged would pass DOCK-05. No static test can resolve a digest offline. Step 3 of the update procedure (a `--no-cache` build) and the import check are the real guard. No change proposed.

### Open questions for research-lead
1. N17: should devops-builder refresh the container counts in docker.md after this qa branch merges, or is the lead updating the pipeline state enough?
