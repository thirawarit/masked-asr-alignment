# Phase B: `data-curator/tsv-input` (0006), 2026-12-03

- Branch: `data-curator/tsv-input` (1002899, 492b540); base main a299c11. Round 1 (no earlier report for this branch).
- Spec: `docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md` (Accepted), catalog TSV-01 … 27.
- **Verdict: PASS.** No blocking findings.

## Scope of the diff
- 5 files: `README.md`, `docs/research/datasets.md`, `docs/research/datasets-downloaded.md`, `src/masked_asr_alignment/data/build.py`, `src/masked_asr_alignment/data/tsv_input.py` (new).
- `tests/`: no change. `clips.py`: no change, so no new `Clip` field (TSV-16 / GRP-08 pass).
- Tests not gamed: no test-specific branches; the loader works on the real folder (see below).
- Project limits: no `trust_remote_code`, no network calls in the new code.

## Suite (builder worktree, model off)
`uv --directory <builder worktree> run --frozen pytest`: **957 items, 928 passed, 29 skipped, 0 failed**. This matches the builder's report. All 44 TSV items pass, including TSV-23 (`data`).

## Code against 0006 dec. 2–4 and the catalog
| Rule | Where | Result |
|---|---|---|
| Transcript byte for byte | `tsv_input.py:72-87` (csv, `QUOTE_NONE`, `newline=""`) | ok (TSV-05, TSV-25); real data: all 8,305 equal the raw TSV field |
| 2 fields, unique non-empty ids, non-empty text | `tsv_input.py:75-84` | ok (TSV-06/07/08/24) |
| 1:1 ids and WAVs | `tsv_input.py:107-114` | ok (TSV-09/10) |
| Name rule `[a-z0-9_]+`, not `tvspeech`, not `fleurs*` | `tsv_input.py:30-36`; CLI `build.py:139-144` | ok (TSV-02/03/04/20) |
| `audio_path` relative to root; folder or audio dir outside root is an error | `tsv_input.py:39-43, 102-104, 131` | ok (TSV-14/27) |
| Meta: TSV sha256 + sha256 per WAV; goes through `_summarize` | `build.py:87-107` | ok (TSV-17) |
| `--dataset all` unchanged, excludes TSV; `--tsv-input` and `--dataset` exclusive | `build.py:124, 133-155` | ok (TSV-21); the default `None` -> `"all"` gives the same behaviour |

## Real manifest (main checkout, read-only)
- `data/interim/manifests/partial_gigaspeech2.jsonl`: 8,305 lines; `read_manifest` loads 8,305 clips.
- TSV sha256 `5ea2494b…8d73` = meta `sources.tsv.sha256` = meta `source_revision`. Source 8,305 / kept 8,305 / dropped 0. 8,305 WAV hashes; licence "unknown (user-provided)".
- Clip ids are in TSV order, and every transcript equals its TSV field.
- Spot-check (seed 0): `100-100744-194`, `100-100826-19`, `100-100081-43`. Each `audio_path` is `raw/partial-gigaspeech2/matched_audio/<id>.wav` and exists; `n_samples` and the rate equal the header; mono; the WAV sha256 equals the meta.

## Docs
- `--help` works and lists the options that the README line names.
- `datasets.md` §10 matches the code and the real data.

## Findings
Blocking: none.

Non-blocking:
- **N1**: `tsv_input.py:46-50`. `tsv=` is not checked against the data root. The loader accepts a TSV outside the root. `build_tsv_input` then fails in `relative_to_root` (`build.py:101`) with a bare `relative_to` ValueError, not the clear message from `_inside`. No test covers this (TSV-27 covers the folder and `audio_dir` only). Suggest `_inside(tsv_path, root, "TSV")`.
- **N2 (information, about lead Q2)**: Python's csv reader treats `\r` as a line end. A CRLF line ending is therefore **dropped**, not kept as the builder reported. A bare `\r` inside a transcript splits the line, and the load then fails loudly with a field-count error. Nothing is silently changed. The real TSV has no `\r`.
- **N3**: `datasets-downloaded.md:80-84` (the metadata restore note) is not about 0006. It is in an allowed folder, but it is outside this task's scope.

## Lead decisions recorded (no change needed)
- Q1: no mono or 16 kHz check, because `data/audio.load_audio` averages stereo and resamples.
- Q2: CRLF handling stays an information note (see N2).
