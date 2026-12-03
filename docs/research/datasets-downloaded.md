# Datasets downloaded (Gate 1, Minimal option)

- Date: 2026-11-20
- Owner: data-curator (Phase 2, download only; no loader code or manifests yet)
- Authority: `docs/decisions/0000-gate-1-model-and-data.md` (Accepted), decision 2
- Location: main checkout `data/raw/` (git-ignored by `/data/` in `.gitignore`). Not in any worktree.
- Tool: `hf` CLI 2.4.0 from the main checkout's `.venv`, `--repo-type dataset`, pinned `--revision`, `--include` filters, `--local-dir`.
  No dataset loading script was run, no `trust_remote_code`, no pickle files.

## Budget check

| Dataset | Dry-run size | Files |
|---|---|---|
| FLEURS `th_th` test + validation | 842.5 MB | 4 |
| TVSpeech | 431.6 MB | 2 |
| **Total** | **1.274 GB** | 6 |

Approved: about 1.5 GB (cap +10 % = 1.65 GB). Within budget.

## 1. FLEURS Thai (`google/fleurs`)

- Revision: `70bb2e84b976b7e960aa89f1c648e09c59f894dd`
- License: CC-BY-4.0 (Hub tag `license:cc-by-4.0`). Not gated.
- Destination: `data/raw/fleurs_th_th/`
- Include patterns:
  - `data/th_th/test.tsv`
  - `data/th_th/dev.tsv`
  - `data/th_th/audio/test.tar.gz`
  - `data/th_th/audio/dev.tar.gz`
- In the raw repo, the validation split is named `dev`.

| File | Bytes | SHA-256 (matches Hub LFS oid) |
|---|---|---|
| `data/th_th/audio/test.tar.gz` | 593,463,305 | `a3c8bbfa…bc0a82e` |
| `data/th_th/audio/dev.tar.gz` | 247,248,092 | `505c9e40…78377685` |
| `data/th_th/test.tsv` | 1,284,689 | (not LFS) |
| `data/th_th/dev.tsv` | 540,430 | (not LFS) |

Read-only checks (tarballs read in memory, **not extracted**):

| Split | Clips | Unique sentence ids | Hours | Sample rate | Channels | Encoding | Max clip | Clips > 30 s |
|---|---|---|---|---|---|---|---|---|
| test | 1,021 | 349 | 3.42 | 16 kHz (all) | mono | WAV, 32-bit float | 46.56 s | **10** |
| dev (validation) | 439 | 149 | 1.43 | 16 kHz (all) | mono | WAV, 32-bit float | 40.74 s | **3** |

- Every TSV row has 7 columns: id, file name, raw transcription, transcription, characters, num_samples, gender.
- Each tarball has exactly the WAV files listed in its TSV, plus one directory entry. No absolute or `..` paths.
- TSV `num_samples` equals the WAV header frame count for every clip.

## 2. TVSpeech (`typhoon-ai/TVSpeech`)

- Revision: `b5cca17eb2933e96badabb96531545ed1f1bc318`
- License: README says "Creative Commons Attribution (CC-BY)" with no version. No license tag in repo metadata. Not gated.
- Destination: `data/raw/tvspeech/`
- Include patterns: `data/*.parquet`, `README.md`

| File | Bytes | SHA-256 (matches Hub LFS oid) |
|---|---|---|
| `data/test-00000-of-00001.parquet` | 431,630,957 | `2ce4d808…bb217f58` |
| `README.md` | 6,354 | (not LFS) |

Read-only checks (parquet read with pyarrow, audio headers with soundfile):

| Split | Clips | Hours | Sample rate | Channels | Encoding | Max clip | Clips > 30 s |
|---|---|---|---|---|---|---|---|
| test | 570 | 3.75 | 16 kHz (all) | mono | WAV, PCM 16-bit (embedded bytes) | 29.74 s | 0 |

- Parquet columns: `audio_id` (string), `path` (string), `audio` (struct of `bytes` and `path`), `sentence` (string). 6 row groups.
- Median clip 27.2 s, p90 29.4 s, so most clips are close to the 30 s limit.

## 3. On disk

| Directory | Size on disk |
|---|---|
| `data/raw/fleurs_th_th/` | about 843 MB |
| `data/raw/tvspeech/` | about 438 MB |

`hf --local-dir` also creates a small `.cache/huggingface/` metadata folder in each directory.

**Metadata restore, 2026-12-03.**
- The `hf download` metadata under `data/raw/fleurs_th_th/.cache/` and `data/raw/tvspeech/.cache/` went missing around 09:50 (cause unknown).
- It was restored at 15:32 with a metadata-only check, which the user approved verbatim as "Re-fetch metadata (Recommended)". The check made HEAD requests and a paths-info call at the pinned revisions `google/fleurs@70bb2e84…` and `typhoon-ai/TVSpeech@b5cca17e…`: about 30 KB transferred, no payload.
- All six files matched: the LFS sha256 for `test.tar.gz`, `dev.tar.gz` and the parquet, and the git blob sha1 for `test.tsv`, `dev.tsv` and `README.md`.
- The metadata timestamps are now the restore time. The script is in that session's scratchpad, not in the repo.

## 4. Notes for the build stage (4.1)

- Gate 1 decision 4 assumed all clips are 30 s or shorter. That is **false for FLEURS**: 13 clips (10 test, 3 dev) are longer, up to 46.6 s.
  They need a decision: drop them, chunk them, or skip them for model A.
- FLEURS audio is 32-bit float WAV inside `.tar.gz`. The loader must either read the tarballs safely in memory or extract them with path checks (e.g. `tarfile` `filter="data"`).
- No resampling is needed: all audio is already 16 kHz mono.
- The project has no parquet reader dependency (`pyarrow` is not in `pyproject.toml`). For this check it came from a throwaway `uv run --no-project --with pyarrow` environment.
