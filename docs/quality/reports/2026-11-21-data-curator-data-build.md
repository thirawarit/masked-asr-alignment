# Phase B report: `data-curator/data-build`

- Reviewer: qa-reviewer
- Date: 2026-11-21
- Branch under review: `data-curator/data-build`
  - head: 3442235
  - base: ea7fb01 (main, with the merged Phase A tests)
- Review branch: `qa-reviewer/phase-b-data-build`, created from 3442235
- Specs checked:
  - 0001 §2 (data and clip rules) and §9 (reproducibility);
  - the 0000 download conditions;
  - the data interface in `docs/quality/catalog.md`.
- Round: 1. This is the first delivery of this branch, so no failure repeats an earlier round.

## Verdict: **pass with notes**
There are no blocking findings. All 13 data tests and all 21 project-limit tests pass, and the `data` tests ran on the real data rather than being skipped. The on-disk manifests match the raw sources. There are 6 non-blocking notes below.

## Scope of the diff
`git diff ea7fb01..3442235 --stat` shows 9 files, all under `src/masked_asr_alignment/data/`:
- `__init__.py`, `audio.py`, `build.py`, `clips.py`, `fleurs.py`, `manifest.py`, `paths.py`, `provenance.py`, `tvspeech.py`
- 706 insertions in total.

`git diff ea7fb01..3442235 -- tests/` is **empty**, so the builder made no test changes.

## Test results
Commands, run in the review worktree:
```
uv sync --frozen
MASKED_ASR_DATA_DIR=/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data uv run --frozen pytest
```

| Outcome | Items | Notes |
|---|---|---|
| Total | 348 | |
| Pass | 41 | 13 data, 21 project limits, 7 oracle self-checks |
| Skipped | 9 | all `model` tests; they need `MASKED_ASR_RUN_MODEL=1` (0002 cl. 11) |
| Fail | 298 | **all `ModuleNotFoundError`**, for modules other builders own: `numbers` 155, `eval` 74, `align` 38, `scoring` 22, `constants` 9 |

None of the failures is in `data`. The totals match data-curator's report (41 / 9 / 298).

### Data tests (`tests/test_data_loading.py`)
All 13 pass:

| ID | Test | Result |
|---|---|---|
| DATA-01 | `drop_long_clips` boundary: 30.0 kept, 30.01 dropped | pass |
| DATA-02 | nothing to drop | pass |
| DATA-03 | `safe_extract` extracts regular files inside `dest` | pass |
| DATA-04 | refuses `../` traversal | pass |
| DATA-05 | refuses an absolute symlink | pass |
| DATA-06 | every extract call in `src/` passes `filter="data"` | pass (it failed before this delivery because `fleurs.py` did not exist) |
| DATA-07 | `check_extraction` accepts a matching TSV | pass |
| DATA-08 (×3) | `check_extraction` rejects a missing file, an extra file, or the same count with a different file | pass |
| DATA-09 | pyarrow is importable | pass |
| DATA-10 | FLEURS has 1,460 clips; 13 are over 30 s; 1,447 are kept | pass (`data`, ran) |
| DATA-11 | TVSpeech: 570 clips with unique ids, all ≤ 29.74 s, none dropped | pass (`data`, ran: 0.35 s, read the real parquet) |

### Project limits (`tests/test_project_limits.py`)
All 21 pass:
- LIM-00: the package exists.
- LIM-01: no `trust_remote_code`.
- LIM-02 (×15 patterns): no network inference.
- LIM-03: no pickle or `torch.load`.
- LIM-04: `from_pretrained` never turns off safetensors.
- LIM-05: no `standalone_align`.
- LIM-06: Hub downloads are pinned.

A separate grep of `src/` for `requests|httpx|urllib|socket|HF_TOKEN|token|hf_hub|snapshot_download|pickle|torch.load|trust_remote_code|subprocess|eval(|exec(|os.system` finds nothing.

## Spec review

| Check | Where | Result |
|---|---|---|
| Tar safety | `fleurs.py:65-111` | OK. A pre-scan refuses absolute, traversing, backslash and drive names; symlinks, hard links and special files; members that resolve outside `dest`; and duplicate names. Extraction then runs `extractall(..., filter="data")`. Every extracted path is re-checked to be a regular file inside `dest`. |
| TSV and count checks | `fleurs.py:114-127`, `186-197` | OK. The file names are compared to TSV column 2 as a multiset, with a count check. Members must be `<split>/<file>`; the check repeats after extraction and on every rebuild. WAV headers (mono, 16 kHz, frames = `num_samples`) are checked in `load_fleurs` (`fleurs.py:213-221`). |
| Clips over 30 s, strictly greater | `clips.py:57` | OK. The rule is `s > max_seconds`; non-finite and negative durations raise. The smallest dropped clip is 30.36 s, and the largest kept clips are 29.70 s (FLEURS) and 29.744 s (TVSpeech). No clip lasts exactly 30.0 s, so DATA-01 is the only test of that boundary. |
| Raw transcripts, byte for byte | `fleurs.py:227`, `tvspeech.py:75` | OK. Spot check: 0 of 1,447 FLEURS transcripts differ from TSV column 3 (split on raw `\t`, without the csv module), and 0 of 1,447 differ for column 4. 0 of 570 TVSpeech transcripts differ from the parquet `sentence` at their `audio_row`, and the ids match too. |
| TVSpeech licence | `tvspeech.py:23`; meta `license` | OK. The string is `"CC-BY, version unknown"`, with `hub_id` and the pinned revision `b5cca17…`, as 0001 §2 requires. |
| Manifest and meta contents (§9) | `build.py:25-62`, `manifest.py` | OK. Each meta file records the `hub_id`, the pinned `source_revision`, the licence, the source/kept/dropped counts in total and per split, and **the dropped ids with their durations**. It also records the sha256, size and revision of every raw source file, checked against the `hf download` metadata (`provenance.py`). See N2 for what is missing. |
| Pinned revisions | `provenance.py:30-41` | OK. The build fails if a raw file's recorded commit is not the pinned one, or if an LFS file's sha256 doesn't match. No network is used. |
| No network, tokens, pickle or `trust_remote_code` | all of `data/` | OK (LIM tests and the grep). |

### On-disk spot checks (main checkout, read-only)

| Check | Result |
|---|---|
| `fleurs_th_th.jsonl` | 1,447 records, 1,447 unique ids. The meta shows 1,460 source, 1,447 kept, 13 dropped (test: 1,011 kept, 10 dropped; dev: 436 kept, 3 dropped). |
| The 13 dropped ids | **Exactly** the TSV rows with `num_samples/16000 > 30` (30.36 to 46.56 s). None of them is in the manifest. Kept plus dropped equals all the TSV rows. |
| FLEURS audio paths | 8 of 8 random samples resolve to regular files, with matching frames at 16 kHz. `interim/fleurs_th_th/test` has 1,021 files and `dev` has 439, with no symlinks; only the two `.extracted.json` markers sit beside them. |
| `tvspeech.jsonl` | 570 records. The meta shows 570, 570, 0 and a maximum of 29.744 s. Every record points at `raw/tvspeech/data/test-00000-of-00001.parquet`. 5 of 5 random `audio_row` reads decode to the recorded length and rate. |
| Git | `data/interim/…` is git-ignored (`.gitignore:26 /data/`). |

## Findings

All findings are non-blocking.

| # | Severity | Where | Finding |
|---|---|---|---|
| N1 | non-blocking (accepted, tracked by research-lead) | `clips.py:9-12` | **Silent `MAX_CLIP_SECONDS = 30.0` fallback** when `constants.py` can't be imported. The `except ImportError` would also hide a `constants.py` that exists but lacks the name. CON-06 cannot catch drift while both values are 30.0. Remove the fallback once `constants.py` lands. |
| N2 | non-blocking | `build.py:39-60` | The meta has no **git commit of the code** that built the manifests; it has only `built_at_utc`. §9 puts the git commit in the run manifest (eval), but recording it here too would make the manifests traceable on their own. |
| N3 | non-blocking | `tvspeech.py:29-35` | When `root` is `None` and the path doesn't follow the `raw/tvspeech/data/` layout, `audio_path` falls back to an **absolute** path, which is machine-specific. `build.py` always passes `root`, so the build is not affected. |
| N4 | non-blocking (data observation; owner: thai-number-builder) | FLEURS raw transcripts | **9 kept FLEURS transcripts contain U+200B (zero-width space).** `"​".isspace()` is `False`, so a "remove spaces" step based on `str.isspace()` or `" "` keeps it. U+200B is not in model A's vocabulary, so the §3.6 assertion would skip those 9 clips. This is correct to keep in the raw data; the normalizer has to handle it. See question 1. |
| N5 | non-blocking (lead decision text) | catalog lead decision | Column 4 differs from column 3 by more than lowercasing Latin text. It also removes `"`, `(`, `)`, `.`, `,`, `'`, `:` and U+200B (278 of 1,460 rows differ from `col3.lower()`). **Number tokens, separators included, are identical in all 1,460 rows**, so building spans on column 3 is safe. Separately, I count 293 TSV rows with digits (286 kept, 98 unique sentence ids), not 137. See question 2. |
| N6 | non-blocking | `fleurs.py:177-183` | On a marker mismatch the split folder under `interim/` is deleted and re-extracted. This is intended and limited to `interim/fleurs_th_th/<split>`; I'm noting it because it is the only delete in the module. |

## Interface conformance
These match the catalog's data interface:
- `clips.drop_long_clips(durations, max_seconds=MAX_CLIP_SECONDS)`
- `fleurs.safe_extract(tar, dest)`
- `fleurs.check_extraction(extracted, tsv)`
- `tvspeech.load_tvspeech(parquet_path, root=None)`, which returns `Clip` objects with `clip_id`, `transcript` and `duration_s`.

Extra public helpers are `audio.load_audio`, `tvspeech.read_tvspeech_audio`, `manifest.read_manifest` and `paths.data_root`. They are documented in `data/__init__.py` as helpers, outside the catalog interface.

## Open questions (to research-lead)
1. **U+200B (N4).** Does 0001 §3.5 ("remove spaces") cover zero-width spaces, so that the normalizer strips them? If yes, qa-reviewer adds a NORM test (PLAN-15).
2. **The "137 clips" figure (N5).** My counts are 293 rows with digits, 286 kept and 98 unique sentence ids. Which population is 137 meant to count? The figure is recorded in the catalog with my numbers beside it.
3. **Git commit in the data meta (N2).** Should data-curator record the building commit in `*.meta.json`, or is the eval run manifest enough?
