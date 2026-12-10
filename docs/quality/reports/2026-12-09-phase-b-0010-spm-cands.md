# Phase B (short): 0010 sentencepiece and spaced candidates

- Date: 2026-12-09. Reviewer: qa-reviewer, branch `qa-reviewer/phase-b-0010-spm-cands`.
- Base: `claude-opus-5-5/masked-asr-alignment` @ `b20893e`.
- Spec: 0010 clarifications 5, 8, 10 and 12 (12 is uncommitted in the main checkout; read there). Definitions of done: catalog "0010".
- Deliveries:
  - `devops-builder/sentencepiece` @ `a276cb6` (28db3f6, 82f3c33, a276cb6);
  - `thai-number-builder/edge-spaced-candidates` @ `d5971fd`.

## Verdict

| Branch | Verdict |
|---|---|
| `devops-builder/sentencepiece` @ a276cb6 | **pass** |
| `thai-number-builder/edge-spaced-candidates` @ d5971fd | **pass** |

There are no blocking findings, and neither branch has been reviewed in an earlier round.

## Scope

- `devops-builder/sentencepiece`: `Dockerfile`, `docs/build/docker.md`, `pyproject.toml`, `uv.lock`. All of these are in devops scope, and `tests/` is not touched.
- `thai-number-builder/edge-spaced-candidates`: `src/masked_asr_alignment/numbers/{__init__,candidates,normalize}.py` only. All of these are in numbers/ scope, and `tests/` is not touched.

## Counts (`pytest`, model gate off, animations extra installed; passed / failed / errors / skipped, 1337 items)

| Tree | Counts | Change from base |
|---|---|---|
| base `b20893e` | 1109 / 116 / 34 / 78 | none |
| `a276cb6` (builder worktree) | 1114 / 111 / 34 / 78 | +5: SPM-01 … 05 |
| `d5971fd` (builder worktree) | 1139 / 86 / 34 / 78 | +30: CANDS-E01 (9), E02, E03, E04 (14), E05, E06 (4) |
| scratch merge of both on `b20893e` | **1144 / 81 / 34 / 78** | +35, as expected |

- Both builder figures match the builders' reports. In each case no test went from passing to failing.
- The scratch merge was clean: `git merge-tree` and an octopus merge both succeeded. It was then reset; it was not kept.
- Without the `animations` extra the base gives 1099 / 116 / 34 / 88: 10 ANIM items skip because manim is missing. This comes from the environment, not from either delivery.
- Docker static tests on the merge give 68 passed / 21 skipped (`test_docker_static` 65 + `test_docker_cuda_static` 3), which matches devops.
- The 14 0009 PKG/CDOC failures (`test_cuda_packaging` 13, `test_cuda_docs` 1) were already present at base and are unchanged.

## devops-builder/sentencepiece

- **Pass:** SPM-01 … 05. SAFE-E07/E08 still pass.
- **Lock diff, checked by hand (`uv.lock`):**
  - one `{ name = "sentencepiece" }` line in the project's `dependencies`;
  - one `{ name = "sentencepiece", specifier = ">=0.2.3" }` line in its `requires-dist`;
  - one new `[[package]] sentencepiece 0.2.3` from PyPI, with an sdist and cp313/cp314/cp315 wheels and no `dependencies`.

  Nothing else changed: no other package changed version or hash, and nothing was removed. This complies with cl. 5 ("may touch only that package").
- `pyproject.toml`: one line added, `"sentencepiece>=0.2.3"`, in `[project].dependencies`.
- **`Dockerfile:125`:** the only change is that `sentencepiece` is added to the final import check. The 0009 items are unchanged: the Dockerfile has no other edits, and the CUDA tests are unchanged from base.
- **`docs/build/docker.md`:** the new "sentencepiece (0010)" section, a status line and an open question say the image was **not rebuilt** (no daemon). It also adds a glibc ≥ 2.27 bullet to the CUDA/server list; this is additive.
- Non-blocking finding N1: the image rebuild is still unverified. The page records this itself (docker.md "Open questions"). The fix is to rebuild when the daemon is available.

## thai-number-builder/edge-spaced-candidates

- **Pass:**
  - CANDS-E01 … E06 (30 items);
  - CANDS-E07;
  - every numbers/ test: `test_numbers_*`, 209 passed, none failing.
- **Model A is byte-identical.** I ran a scratch script over every transcript in the tvspeech, fleurs_th_th, partial_gigaspeech2 and tts_kanya manifests, plus 5 hand-made strings: 10,333 texts, 12,923 spans and 26,178 candidates. For each one it ran default `prenormalize`, `finalize_target`, `detect_spans`, `recover_spoken_spans` and `make_candidates(spaced=False)`. The JSON dump at base and at d5971fd has the same sha256 (`c8e9ba18…5095`).

  This also holds in the code. `zwsp_as_space=True` runs the old path (`normalize.py:126`). `spaced=False` selects `finalize_target`, and every new step sits under `if spaced:` (`candidates.py:208`, `:233`).
- **Checked against 0010 clarification 12**, with spot checks run on d5971fd:
  - All whitespace counts as a space. `_finalize_spaced` maps `SPACE_CHARS` or `isspace()` to " " (`normalize.py:154-164`). With NBSP, tab and newline, `ราคา\xa020\tบาท\nครับ` gives `ราคา ยี่สิบบาท ครับ`.
  - A removed word leaves its spaces. Latin, P* and S* are removed without a space, and the runs are collapsed after assembly (`candidates.py:238-239`).
    - `รุ่น iPhone 15 ราคา` gives `รุ่น สิบห้า ราคา`.
    - `ราคา, 20 บาท.` gives `ราคา ยี่สิบบาท`.
  - Defensive zero-width removal: `_finalize_spaced` drops `ZERO_WIDTH`, and none of them is whitespace. U+200B passed straight to `make_candidates(spaced=True)` is removed, not turned into a space.
  - A reading with whitespace raises ValueError (`candidates.py:236-237`). I checked this by patching `_readings`.
  - `prenormalize` does not collapse runs: `prenormalize("a   b", zwsp_as_space=False)` returns `"a   b"`, so span offsets are unchanged.
  - Per 8 (b) and 10, `prenormalize(..., zwsp_as_space=False)` removes all four zero-width characters.
- Non-blocking finding N2: the whitespace ValueError checks only the scored span's readings, not the context readings of other spans (`candidates.py:236`). This makes no difference today, because both come from `_readings` and CANDS-E02/E03 cover them.
- Non-blocking finding N3: cl. 12's last bullet says edge callers own the wiring. Nothing calls `spaced=True` or `zwsp_as_space=False` yet (`eval.run` and `align/`). That work belongs to evaluation-analyst and alignment-engineer, and ERUN-19 covers it.

## Catalog

- CANDS-E04 changed from (×12) to (×14). The test is parametrized 0 … 13.
