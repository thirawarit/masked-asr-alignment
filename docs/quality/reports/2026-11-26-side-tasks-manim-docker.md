Committed by a second qa-reviewer run from the staged copy; review content unchanged.

# Phase B: side tasks of 0005 §5 (Manim animations, Docker image)

- Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-side-tasks` (base 68dcbe4)
- Date: 2026-11-26/27
- Spec: 0005 §5 (accepted; the file is uncommitted in the main checkout), 0001 §5–6, 0002 change 1, ch. 2, ch. 5
- Lead decisions passed in the brief: the union statement for W is enough; no FLEURS clip for now; the extracted JSON stays git-ignored; "LaTeX is not needed, the animations use Text, not Tex" (**corrected below, B1**).

| Branch | Commit | Worktree | Verdict |
|---|---|---|---|
| `manim-animator/method-animations` | 02afab3 | `.claude/worktrees/agent-aac69da40f70ee46f` | **fail: B1** (N1–N4) |
| `devops-builder/docker` | 5a20a2f | `.claude/worktrees/agent-a323fa858aaa73deb` | **pass with notes** (N5–N10); build unverified (no daemon) |

First review of both branches, so no finding repeats an earlier round.

## 1. Scope, tests, attribution

| Check | manim | docker |
|---|---|---|
| `git diff 68dcbe4..<branch> --stat` | 9 files, all under `animations/` (+1481) | `Dockerfile`, `.dockerignore`, `docs/build/docker.md` (+392) |
| changes to `tests/` | none | none |
| merge base = 68dcbe4 | yes | yes |
| attribution lines in commits or files | none (caf5a8f, 02afab3) | none (5d17552, 5a20a2f) |
| `uv --directory <wt> run --frozen pytest` | 684 passed, 19 skipped (all skips: model gate off) | 684 passed, 19 skipped |

The docker commit's "665 passed, 38 skipped" was run with the data and models dirs absent. Same total (703), so it is consistent.

## 2. manim-animator/method-animations @ 02afab3

### Numbers on screen vs the records
Run `20261126-tvspeech-full-10b351a/scores.jsonl` (main checkout, read-only).

| On screen | Source in code | Recorded values | Check |
|---|---|---|---|
| Δ −0.895 (`digit_year`, NpKmGZ0nZWg_1160672_1170560 s1) | `metrics.delta` on `span_results_from_records` (scene_data.py:138) | cardinal −1.0830553 − digit −0.1877932 = −0.8952621 | ok, digit wins, silver digit |
| −88.53 / 92 = −0.962 and −8.23 / 92 = −0.089 (`cardinal_year`, 5c6hg2Vn43M_1431872_1435648 s0) | `recorded['sum_logprob']`, `['n_frames']`, `['span_score']` (span_mask.py:217–219) | −88.528802, −8.231710, n_frames 92 = |W| = 103 − 11 | ok |
| Δ +0.873 (same span) | `metrics.delta` | −0.0894751 − (−0.9622696) = +0.8727945 | ok |
| ΔDEC +15.32, CE 15.42 / 0.10 (`leak_year`, fBBH87Lb8OI_25264_54880 s1) | `metrics.decoder_delta`; `bpe_cross` false, so `dec_span_ce` (comparison.py:238–241) | 15.4183500 − 0.0954158 = +15.3229342 | ok, cardinal wins, silver cardinal |
| CTC Δ −0.488 "would pick digit", leak 0.972 > 0.5 | `metrics.delta`, `span_winner`; `digit_leak_p` | −0.9968440 − (−0.5089440) = −0.4879000; 0.9720166 | ok |
| leak 0.295 ≤ 0.5, 0.008 ≤ 0.5 (CTC-decided) | `digit_leak_p`, settings from `run_manifest.json` | 0.2946933, 0.0076645 | ok |

- No result number is hard-coded in a scene file (grep of all scene files; checked on the rendered frames).
- The `story` strings in clips.py:43–58 carry numbers, but no scene draws them.
- Display constants are labelled as such on screen (bar clip at 8 nats).

### Recomputed paths
- I re-ran `extract_alignment.py` independently, twice (MASKED_ASR_DATA_DIR / MASKED_ASR_MODELS_DIR = main checkout; output to my own media folder, later the scratchpad).
- All three clips: 9 values match the record (sum_logprob, span_score, per_char and sentence_loss for both readings, plus the leak posterior), max |diff| 0.00e+00. Windows, blank counts, frame counts and candidate texts are equal.
- That confirms the animator's "largest difference 0.0".

### Method statements vs the spec
- **W as the union.**
  - Correct: span_mask.py:168 says "W = union of the own windows", and `score_span` takes W from `align.window.common_window` (min start, max end).
  - In all three clips the own windows are equal; the scene says so (span_mask.py:166).
  - Per the lead, that is enough.
- **Tie band.** "tie band |Δ| < ε = 0.02" matches `metrics.span_winner` (strict). ε_dec = 0.5 is read from `run_manifest.json`.
- **Deciding scorer.**
  - CandidateComparison is titled "CTC-decided spans (no digit leak)".
  - DigitLeakDecoder: "digit_leak … the decoder decides (0002 change 1)". It strikes out the CTC Δ as "not deciding here" and shows ΔDEC with ε_dec.
  - The `result.scorer` field is read from the records.
  - This matches 0002 change 1 (CTC for clean spans, decoder for `digit_leak` spans) and ch. 2 (ΔDEC = CE(digit) − CE(cardinal), positive = cardinal).
- The decoder-alone upper-bound caveat is in the DigitLeakDecoder footer.

### Limits
- No `trust_remote_code`, no `standalone_align.py`, no network call in `animations/`.
- The model is loaded only through `align.emissions` / `align.model`, offline (`HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE` set by the script).
- No file under `data/` in the main checkout changed after the delivery (checked by mtime after my extraction and render runs).
- The only write in `animations/` is `extract_alignment.py:231` into `anim_data_dir()`, by default `<repo>/media/animation_data/` (git-ignored).

### Render
I followed the README steps with paths adapted: the animator's scene files, the main checkout's data and models, and output to my worktree's media folder and then the scratchpad.

| Scene | Render with this Mac's MacTeX | Render with LaTeX removed from PATH |
|---|---|---|
| AlignmentPathDigitYear | ok | ok |
| AlignmentPathCardinalYear | ok | ok |
| SpanMaskWindow | ok (-ql video and -s still) | ok |
| CandidateComparison | ok (-ql video and -s still) | **fails: `FileNotFoundError: 'latex'`** |
| DigitLeakDecoder | ok (-ql video and -s still) | **fails** (same NumberLine) |

### Blocking
- **B1. Two of the five scenes need LaTeX, which the README doesn't mention and the Docker image doesn't have.** `animations/comparison.py:104`, `:108`, `:255`.
  - What the code does:
    - These lines are `NumberLine(..., include_numbers=True, ...)` with no `label_constructor`.
    - In Manim 0.22.1, `NumberLine.label_constructor` defaults to `MathTex`. The tick numbers are `DecimalNumber(mob_class=MathTex)`.
    - So CandidateComparison and DigitLeakDecoder call `latex` and `dvisvgm`.
  - Why it rendered here:
    - It worked on this Mac only because MacTeX is installed (`/Library/TeX/texbin/latex`, `dvisvgm`).
    - With `/Library/TeX/texbin` taken off PATH and an empty media dir (no cached SVGs), CandidateComparison fails with `FileNotFoundError: [Errno 2] No such file or directory: 'latex'`.
    - The other three scenes render.
    - `Brace` and `BraceBetweenPoints` are built from a fixed SVG path, so they don't need LaTeX.
  - Consequences:
    - The lead's premise ("the animations use Text, not Tex") is wrong for these two scenes.
    - The README render steps fail on any machine without LaTeX.
    - The Docker image, as briefed and built (no LaTeX), cannot render these two scenes.
  - Fix, for research-lead to choose:
    - **(a) Recommended.** Pass `label_constructor=Text` to the three NumberLines. I checked this on a scratch copy (not the builder's files). Both scenes render with no LaTeX on PATH, and every number and axis is unchanged; only the tick-label font changes. The image stays as briefed.
    - **(b)** Keep MathTex, list LaTeX in the README, and add a TeX subset to the image (docker.md estimates 0.5–1 GB [ASSUMPTION]). In that case B1 moves to `devops-builder/docker`.
  - New test DOCK-07 fails on the two branches combined and passes under either fix. It skips on each branch alone.

### Non-blocking
- **N1. The guard is narrower than the claim.**
  - `extract_alignment.py:224–225` refuses only an output under `data/runs`. README:30 and the docstring (lines 18–19) say "Nothing is written under `data/`".
  - With `MASKED_ASR_ANIM_DATA` set inside `data/` (outside `runs/`), the script would write there.
  - The default path is safe. Suggest refusing anything under `data_dir()`.
- **N2. The relation sign at exactly ε.**
  - `comparison.py:165` and `:268` print `>` when |Δ| = ε (or ε_dec). There, `span_winner` gives a win, because the tie is strict.
  - It should print `≥`. The shown values don't hit this case.
- **N3. A hard-coded frame length.**
  - `span_mask.py:76` hard-codes "20 ms", while the JSON carries `frame_seconds` (0.02, so the value is correct). Line 168 already uses `d.frame_seconds`.
- **N4. Container use is not documented.** Unverified (no daemon).
  - In the image, MPS is unavailable, so `extract_alignment.py` would compute CPU emissions. Its 1e-9 check against the MPS-recorded run would very likely stop it (docker.md itself says CPU and MPS round differently).
  - The README should say that extraction runs on the host, and the container only renders.
  - With scenes mounted at `/scenes`, `clips.REPO` resolves to `/`. The default data folder is then `/media/animation_data`, which matches docker.md's `/media` mount only by coincidence. Suggest documenting `MASKED_ASR_ANIM_DATA` for the container.

## 3. devops-builder/docker @ 5a20a2f (static review; Docker was not started)

### Weights and data stay out
- **COPY lines.**
  - The only COPY from the context is the allowlist `pyproject.toml uv.lock .python-version README.md`, `src`, `tests` (Dockerfile:54–56).
  - The bind mounts in the first `uv sync` are `pyproject.toml`, `uv.lock` and `.python-version` (lines 48–50).
  - The other COPYs are `--from=uv` / `--from=builder`, and there is no ADD.
  - `src/` and `tests/` at 5a20a2f contain only `.py` files, so no audio, manifest or weight file can reach the image through the allowlist.
- **.dockerignore.**
  - Root `models/`, `data/` and `media/` are excluded. `.claude/` (all worktrees, settings.local.json) is excluded, as are `.git`, `.venv/`, `logs/`, `user_files/` and `external_files/`.
  - `src/masked_asr_alignment/data/` is kept, because Docker cleans `data/` to the root pattern `data`.
- **Image check.** The build-time check `test ! -e /models && test ! -e /data` (Dockerfile:118–119) asserts that nothing sits at the mount points.

### Credentials
- Excluded: `.env`, `.env.*` (at any depth), `config.y*ml`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.jks`, `*.keystore`, `id_rsa*`, `id_ed25519*`, `credentials.json`, `service-account*.json`, `.netrc`, `.pypirc`, `.git-credentials`, `token`, `*.token`, `hf_token*`, `.huggingface/`, `.ssh/`, `.aws/`, `.gcloud/` and `**/.cache/` (covers `~/.cache/huggingface/token`).
- No ARG or ENV holds a secret.

### Offline, user, lock
- **Final stage ENV:**
  - `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `HF_HUB_DISABLE_XET=1`, `HF_HUB_DISABLE_TELEMETRY=1`
  - `UV_OFFLINE=1`, `UV_NO_SYNC=1`, `UV_FROZEN=1`, `UV_PYTHON_DOWNLOADS=never`
  - `MASKED_ASR_MODELS_DIR=/models`, `MASKED_ASR_DATA_DIR=/data`
- **User:** the final `USER app` is uid 1000, a non-root user.
- **Lock:**
  - Both `uv sync` calls use `--frozen`; there is no pip, no `uv add` and no download command.
  - uv is pinned to 0.7.8, the same version as the local uv; `uv.lock` is revision 2.
  - `.python-version` is `3.13`, and the base is `python:3.13-slim-trixie`.
- **Limits:** no `trust_remote_code` anywhere in the three files.

### CLI consistency
- Every flag in docker.md (`--manifest`, `--out`, `--clip-id`, `--limit`, `--prior-check-summary`, `--overwrite`) exists in `eval/run.py:669–676`. `--data-root` exists but is not needed.
- Audio paths resolve against `data_root()` (`data/audio.py:22–23`), as the doc says.
- `tests/conftest.py:98–117` blocks sockets, as the doc says.

### Manim libraries and fonts
- **Builder stage:** `build-essential`, `pkg-config`, `libcairo2-dev`, `libpango1.0-dev`. pycairo, manimpango, moderngl and glcontext are sdist-only in `uv.lock`.
- **Runtime stage:** `libcairo2`, `libpango-1.0-0`, `libpangocairo-1.0-0`, `libpangoft2-1.0-0`, `ffmpeg`, `fontconfig`, `fonts-thai-tlwg`, `fonts-dejavu-core`.
- The build fails if `fc-list :lang=th` is empty.
- `style.py` asks for macOS fonts first. In the image, `THAI_FONT` becomes `""` and Pango falls back to a TLWG font. `MONO_FONT` resolves to DejaVu Sans Mono.

### Unverified (no daemon)
These need a real build; they are not failures.
- the build itself;
- the sdist compiles on linux/arm64;
- the import check run as `app`;
- the Thai shaping in a rendered frame;
- the image size (7–9 GB [ASSUMPTION]);
- the CPU slowdown (3–10× [ASSUMPTION]);
- the test counts in the container;
- file ownership on the mounts.

### Non-blocking
- **N5. LaTeX: the doc and the image are consistent with the brief, but the brief was wrong.**
  - docker.md:36 and :142 say LaTeX is absent and MathTex/Tex fail. Open question 2 (docker.md:184) asks whether the scenes need LaTeX.
  - Answer: as delivered, two scenes do (B1).
  - Under fix (a), this branch needs no change except closing open question 2.
  - Under fix (b), it must add a TeX subset (latex + dvisvgm) to the runtime stage.
- **N6. Defence in depth for stray files.**
  - `.dockerignore` has no extension rules for weights or audio outside the root `data/` and `models/` (`*.safetensors`, `*.bin`, `*.pt`, `*.wav`, `*.flac`, `*.parquet`, `*.arrow`).
  - The COPY allowlist keeps them out of the image today. A stray file at the context root would still be sent to the daemon.
- **N7. The render recipe is incomplete.**
  - The recipe (docker.md:126–137) doesn't mention the extracted JSON (`MASKED_ASR_ANIM_DATA`) or that extraction must run on the host (see N4).
  - It still says the scenes directory is undecided; it is now `animations/`.
- **N8. Tag pinning (information).** The base images are pinned by tag, not by digest (docker.md open question 3).
- **N9. CUDA wheels (information).** About 2.7 GB of CUDA wheels ship in a CPU-only image (docker.md open question 1). That would be a dependency change for research-lead.
- **N10. My side effects in the builders' worktrees.**
  - Running pytest in the docker worktree created a `.venv` there, offline from the uv cache. It is untracked; uv writes a `.gitignore` inside it.
  - Pytest left git-ignored `__pycache__` files in the animator's worktree.
  - No tracked file changed.

## 4. New tests (DOCK-01 … DOCK-07, `tests/test_docker_static.py`)
These are static checks with no daemon. Results:

| Tree | Result |
|---|---|
| base 68dcbe4 (no Dockerfile) | 65 skipped |
| `devops-builder/docker` files | 64 passed, 1 skipped (DOCK-07 needs `animations/` too) |
| docker + `manim-animator/method-animations` `animations/` | DOCK-07 **fails** at comparison.py:104, 108, 255 (B1) |
| docker + scratch copy with `label_constructor=Text` (fix a) | DOCK-07 passes |
| mutation: `data/` and `**/.env` rules removed, `COPY . /app`, `USER root` | 6 fail, as intended (DOCK-01 ×4, DOCK-03, DOCK-04) |

## 5. Lead decisions on the open questions (recorded 2026-11-27)
research-lead passed these on to the second qa-reviewer run, which committed this report. Sections 1–4 above are the first run's review, unchanged.

- **B1:** fixed by option (a), `Text` labels (`label_constructor=Text`) on the NumberLines in `animations/comparison.py`. manim-animator is making the fix now. Under (a), the image keeps no LaTeX, and N5 reduces to closing docker.md open question 2. DOCK-07 is unchanged and must pass on the fixed branches combined.
- **N4:** the README states that extraction runs on the host, and the container only renders.
- **N9 (CUDA wheels):** devops-builder is switching to CPU-only torch on Linux. This follows the user's choice, quoted exactly: "Verification build, CPU-only torch on Linux".
- **Re-check:** done in round 1; see §6.

Suite on the base 292a002 with this test added (model off): 687 passed, 114 failed, 84 skipped (885 items). The 114 failures are the unbuilt 0005 §3/§4 items from before; all 65 DOCK items skip, because this base has no `Dockerfile`, `.dockerignore` or `animations/`.

## 6. Re-check, round 1 (2026-11-27)
- Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-side-tasks-2` @ b90d862 (base 292a002).
- I did not run anything in the builders' worktrees this round. Everything ran in a merged copy in the session scratchpad.
  - The copy was built from `git archive` of b90d862, overlaid with the docker branch's five files at af1a180 and `animations/` at b35d5b8.
  - The three file sets are disjoint, and main has not changed `pyproject.toml` or `uv.lock` since 68dcbe4. So the overlay is exactly the merge result.
  - The copy is not a git checkout, so RUND-09 skips; a real merge gives one more pass.

| Branch | Commit | Verdict |
|---|---|---|
| `manim-animator/method-animations` | b35d5b8 (one commit on 02afab3) | **pass**: B1 fixed, N1–N4 fixed |
| `devops-builder/docker` | af1a180 (5153d4e, 7b64105, af1a180 on 5a20a2f) | **pass with notes**: N5, N6, N7, N9 fixed; N8 open (information); the build is still **unverified (no daemon)** |

Neither finding of round 0 recurs. No new blocking finding.

### 6.1 Scope, tests, attribution
| Check | manim | docker |
|---|---|---|
| `git diff <old>..<new> --stat` | `animations/` only: README.md, comparison.py, extract_alignment.py, span_mask.py (+39 −14) | `Dockerfile`, `.dockerignore`, `docs/build/docker.md`, `pyproject.toml`, `uv.lock` (+207 −308) |
| changes to `tests/` | none | none |
| attribution lines (commit messages, files) | none | none (the `.claude/` hits are the `.dockerignore` rules) |
| `trust_remote_code` | none | none |

### 6.2 Merged suite (292a002 + af1a180 + b35d5b8 + b90d862, on the Mac)
- `uv sync --frozen` installed 99 packages, the same versions as on 292a002, including torch 2.15.0 from PyPI.
- `MASKED_ASR_DATA_DIR` and `MASKED_ASR_MODELS_DIR` point at the main checkout.

| Run | Passed | Failed | Skipped |
|---|---|---|---|
| model gate off | 751 | 114 | 20 (19 `model`, RUND-09) |
| `MASKED_ASR_RUN_MODEL=1` (MPS) | 770 | 114 | 1 (RUND-09) |
| `tests/test_docker_static.py` alone | 65 | 0 | 0 |

- All 114 failures are in `test_eval_variants.py`, `test_eval_run_variants.py` and `test_report_format.py`: the 0005 §3/§4 items whose build and report markers are not merged yet. They are the same 114 as on 292a002, and none is caused by these branches.
- All 19 `model` items pass with the new lock on MPS.
- **DOCK-07 passes** on docker + manim combined, so B1 is closed by the test as well as by the render.

### 6.3 manim-animator/method-animations @ b35d5b8
- **B1 (fixed):**
  - `comparison.py:85–99` adds `_axis()`, a `NumberLine(include_numbers=False, label_constructor=Text)` with its own `txt()` tick labels. The three former `include_numbers=True` axes use it (`:122`, `:125`, `:271`).
  - Render with `PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin` (`which latex dvisvgm` finds nothing) and a fresh `--media_dir` in the scratchpad:
    - all five scenes render (`-ql`), plus 1080p stills (`-s -qh`) of CandidateComparison and DigitLeakDecoder;
    - the media folder has no `Tex/` cache, so LaTeX was never called.
- **Shown values, spot-checked** on the stills and a frame at 8 s of CandidateComparison, against the records in §2:

  | Clip | Shown values | Matches §2 |
  |---|---|---|
  | digit_year | digit −0.188, cardinal −1.083, Δ −0.895, leak 0.295 ≤ 0.5, W = 30 frames | yes |
  | cardinal_year | −0.962 / −0.089, Δ +0.873, leak 0.008 ≤ 0.5, W = 92 frames | yes |
  | leak_year | leak 0.972 > 0.5; CTC −0.509 / −0.997, Δ −0.488 struck out; CE 15.42 / 0.10; ΔDEC +15.32 | yes |

  - The extraction, which I re-ran on the host on MPS into the scratchpad, gives "9 values match the record, max |diff| 0.00e+00" for all three clips.
- **N2 (fixed):**
  - `comparison.py:181` and `:283` print `≥` when the margin is not inside the tie band, which matches the strict tie in `span_winner`.
  - The leak line keeps `>`.
- **N3 (fixed):** `span_mask.py:76` uses `d.frame_seconds * 1000`, which prints "20 ms".
- **N1 (fixed):**
  - `extract_alignment.py:223–229` refuses any output whose resolved path is the data root in use, the checkout's `data/`, or anything below either. The check runs before `mkdir` and before any model import; the model imports sit inside the per-clip function.
  - Checked with a scratch data root:
    - `MASKED_ASR_ANIM_DATA=<fake data root>/anim` and `=<merged>/data/anim` both exit with "refusing to write under the data folder …";
    - neither folder was created;
    - no model was loaded.
  - No file under the main checkout's `data/` is newer than a marker I created before my extraction and renders.
- **N4 (fixed):** README:30 and :36–40 state that extraction runs on the host (MPS, 1e-9 check, not in the container), that rendering reads only the extracted JSON (`MASKED_ASR_ANIM_DATA`), and that no LaTeX is needed.

### 6.4 devops-builder/docker @ af1a180
- **N9 (fixed), lock diff (5153d4e)**, compared package by package with a TOML script (scratch, on no branch):
  - Removed: exactly 19 packages, the 18 CUDA packages (`cuda-bindings`, `cuda-pathfinder`, `cuda-toolkit`, 15 `nvidia-*`) and `triton`. Nothing was added.
  - `torch`:
    - The PyPI 2.15.0 entry keeps its 5 macOS wheels with byte-identical URLs and hashes, and the same sdist. Only its 10 manylinux wheels were dropped.
    - A new `2.15.0+cpu` entry from `https://download.pytorch.org/whl/cpu` has hashes on every wheel. It has no `size`, as docker.md says.
  - `torchaudio`: likewise. The 1 macOS wheel is identical, and there is a new `2.11.1+cpu` entry.
  - Also changed, and expected:
    - `masked-asr-alignment`: torch and torchaudio dependencies split by `sys_platform == 'linux'`;
    - `resolution-markers`: Linux split out;
    - `pyobjc-framework-cocoa`: the `pyobjc-core` marker now also excludes Linux. This is marker-only; the version and hashes are unchanged.
  - No other package changed, and `revision` is unchanged.
  - `pyproject.toml` adds `[tool.uv.sources]` for torch and torchaudio, with marker `sys_platform == 'linux'`, and an explicit `pytorch-cpu` index. That index is used only at lock and build time; there is no network call at run time.
- **CUDA guard:**
  - Dockerfile:118 asserts `torch.version.cuda is None` in the build-time import check, which runs as `app`.
  - The Dockerfile comment and the docker.md troubleshooting row explain it.
  - The guard itself is **unverified (no daemon)**.
- **N6 (fixed):**
  - 24 `**/*.<ext>` rules cover weights, audio, video, datasets and archives.
  - With DOCK's matcher, none of the 82 files under `src/`, `tests/`, `animations/` or the 4 root files the build needs is excluded, and all 11 stray-file probes are excluded.
  - DOCK-01 and DOCK-02 pass.
- **N5 (fixed):** docker.md "No LaTeX, and none is needed" names fix (a), and its open question 2 is closed.
- **N7 (fixed):** docker.md "Render the method animations" says:
  - extraction runs on the host, with `MASKED_ASR_ANIM_DATA` set;
  - the container mounts `animations/` at `/app/animations`;
  - the image sets `MASKED_ASR_ANIM_DATA=/media/animation_data`;
  - `/data:ro` is only for the hash check.
- **N8 (open, information):** the base images are still pinned by tag. docker.md open question 1 defers digests to the verification build.
- **Unverified (no daemon):** everything in §3 "Unverified", plus:
  - the CPU wheel resolution and the `torch.version.cuda is None` guard in a real build;
  - the 2–3 GB size estimate;
  - the container render recipe at `/app/animations` (read-only mount, `--media_dir /media`).

### 6.5 New non-blocking notes
- **N11 (manim, cosmetic):**
  - The tie-band rectangle (`_tie_band`, `comparison.py:102–105`) is drawn over the middle tick label: "0.0" on the Δ axis and "0" on the ΔDEC axis are half covered in both stills.
  - The value stays readable and no number is wrong. Suggest a shorter band or labels in front (`set_z_index`).
- **N12 (docker, docs):**
  - docker.md gives Mac counts of 684/19, 703 and 665/38. Those are for the 68dcbe4 base.
  - After the merge into main, until the 0005 §3/§4 build and report markers land, a real git checkout should give the counts below. They are inferred from §6.2, with RUND-09 passing in a git checkout:
    - with data and models, model off: 752 passed, 114 failed, 19 skipped;
    - model on: 771 passed, 114 failed.
  - The container expectation changes the same way.
  - Suggest stating the base commit next to each count.
