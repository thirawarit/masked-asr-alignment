# masked-asr-alignment

Which reading of a Thai number did the speaker use? This project scores both readings against the audio with a Thai ASR model and picks the one that fits better.

## What this is

A number such as 20 can be read **digit by digit** (สองศูนย์, "two zero") or as a **cardinal** (ยี่สิบ, "twenty"). For each number span in a clip, the project builds both readings into the full transcript, force-aligns each one to the audio, and compares a loss that is masked to the span. The lower loss wins. It then reports win rates and mean loss differences per number format (price, time, phone, date, plain), with bootstrap confidence intervals and a sentence-level cross-check. The goal and constraints come from the user's requirements file, user_files/requirements.md, which is kept locally (git-ignored) and is not part of the repository.

This is non-commercial research ([0000](docs/decisions/0000-gate-1-model-and-data.md), decision 3, as amended by [0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md): data the user provides locally may be used).

## Method in brief

The method spec is [0001](docs/decisions/0001-scoring-method.md), amended by [0002](docs/decisions/0002-decoder-scorer-for-digit-leak.md), [0004](docs/decisions/0004-tvspeech-calibration-and-group-ci.md) and [0005](docs/decisions/0005-gate-4-results-review.md), and clarified by [0003](docs/decisions/0003-number-formats-and-coverage.md). [0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md) adds a generic TSV + audio input. Those records are the authority; this is a summary.

- **Model A** ([0000](docs/decisions/0000-gate-1-model-and-data.md)): the character-CTC head `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a6988bc2f5fad6435632efba487e79e986c`, on the frozen encoder `typhoon-ai/typhoon-whisper-medium` @ `945a87c38a2a6390e43dbca1d09c060fd4c00bc2`. Pinned revisions, `.safetensors` only, no `trust_remote_code`. It runs in fp32 on MPS or the CPU.
- **Spans and candidates** ([0001](docs/decisions/0001-scoring-method.md) §3–4, [0003](docs/decisions/0003-number-formats-and-coverage.md)):
  - A span is the number plus its unit words (บาท, นาฬิกา, นาที, a month name, ปี, …).
  - Each span gets two main candidates, `digit` and `cardinal`, written into the full transcript, so the context is identical in both.
  - Format-specific variants (for example โมง for นาฬิกา) are scored but kept out of the main win rate.
  - On TVSpeech, the transcript already spells the reading out, so the transcript's reading is a silver label.
- **CTC forced alignment and the span score** ([0001](docs/decisions/0001-scoring-method.md) §5–6):
  - Each full candidate transcript is force-aligned with `torchaudio.functional.forced_align`.
  - Both candidates are scored on one common window **W** of frames, the union of their span windows.
  - The span score is the **mean best-path log-prob per frame over W**. Δ = score(cardinal) − score(digit); positive means cardinal wins.
  - |Δ| < **ε = 0.02** nats per frame is a tie, counted as half a win each.
- **Digit leak and the decoder** ([0002](docs/decisions/0002-decoder-scorer-for-digit-leak.md)):
  - The CTC head writes Arabic digits for some spans, whichever reading was spoken. A span whose maximum digit posterior over W is above 0.5 is flagged `digit_leak`.
  - Those spans are decided by the teacher-forced Whisper decoder, on the **summed span cross-entropy**, with a tie threshold **ε_dec = 0.5** nats per span. Spans where a token crosses the span edge (`bpe_cross`) use the sentence cross-entropy instead.
  - The decoder scores every span, so the reports also give CTC–decoder agreement on clean spans.
  - **Sentence-level cross-check:** each span winner is compared with the full-sentence loss of the scorer that decided it.
  - ε, ε_dec and the 0.5 threshold were fixed on TVSpeech before any FLEURS run ([0004](docs/decisions/0004-tvspeech-calibration-and-group-ci.md), decisions 1–2).
- **Confidence intervals** ([0001](docs/decisions/0001-scoring-method.md) §8, [0004](docs/decisions/0004-tvspeech-calibration-and-group-ci.md) decision 3):
  - 95 % percentile bootstrap, 1,000 resamples, seed 20261121.
  - The **clip CI** resamples clips; it is the main CI.
  - The **group CI** is a cluster bootstrap over source groups: the source video on TVSpeech, `fleurs_sentence_id` on FLEURS. It is undefined when its row has fewer than 10 groups.
- **The `variant_best` flag** ([0005](docs/decisions/0005-gate-4-results-review.md) §3): a span is flagged when a variant beats both main readings by more than the deciding scorer's tie threshold. The flag changes no win rate, mean or CI.

## Results

Two datasets, reported separately: TVSpeech test (570 clips; silver labels) and FLEURS `th_th` test + dev (1,447 clips kept, 13 longer than 30 s dropped; no labels). Every figure below is copied from the two run reports, which hold the full tables, provenance and limitations:
- [docs/reports/2026-11-25-tvspeech-run.md](docs/reports/2026-11-25-tvspeech-run.md) (final for TVSpeech, v4)
- [docs/reports/2026-11-26-fleurs-run.md](docs/reports/2026-11-26-fleurs-run.md) (final, v4)

TVSpeech and FLEURS results are never pooled.

Ties count half. "n main (clips)" is the number of main spans and the clips they come from. The group count g is in parentheses.

### TVSpeech

Run `20261125-tvspeech-full-b69f3be`. Win rates from §3 of the TVSpeech report:

| Format | n main (clips) | Cardinal win rate | Clip CI | Group CI (g videos) |
|---|---|---|---|---|
| price | 12 (7) | 1.000 | [1.000, 1.000] | undefined (4) |
| time | 5 (4) | 1.000 | [1.000, 1.000] | undefined (3) |
| phone | 0 | no data | | |
| date | 69 (50) | 0.428 | [0.295, 0.565] | [0.281, 0.842] (10) |
| plain | 377 (170) | 0.932 | [0.899, 0.963] | [0.881, 0.974] (16) |
| **overall** | **463 (196)** | **0.860** | **[0.817, 0.902]** | **[0.754, 0.960] (16)** |

- The digit win rate is 1 − the cardinal rate (overall 0.140).
- Mean Δ (CTC-decided spans, n = 282): 3.472 nats/frame, clip CI [2.874, 3.989], group CI [2.712, 4.502] (14).
- Mean ΔDEC (decoder-decided spans, n = 181): 16.08 nats/span, clip CI [12.01, 20.04], group CI [9.72, 21.77] (16).
- **Silver accuracy** (main spans, ties excluded; §4):
  - combined rule: 455 / 461 = 98.7 %, clip CI [97.7, 99.6], group CI [96.7, 100] (16);
  - CTC alone: 441 / 462 = 95.5 %;
  - decoder alone: 462 / 462 = 100 %. This is an **upper bound**, not an estimate of the decoder's accuracy on other data, because training overlap with TVSpeech cannot be ruled out (§8).
- Cross-checks (§6): span vs sentence winner agree on 460 / 461; CTC and decoder agree on 275 / 281 clean spans.
- Prior check (§5): gap 0.00 points, passed.
- `variant_best`: 0 of 463 main spans.
- The date group CI rests on exactly 10 videos, the smallest count at which it is defined.

### FLEURS

Run `20261126-fleurs-full-10b351a`. Its results are reportable because the TVSpeech prior check at the same commit passed (§5). Win rates from §3 of the FLEURS report:

| Format | n main (clips) | Cardinal win rate | Clip CI | Group CI (g sentences) |
|---|---|---|---|---|
| price | 6 (6) | 1.000 | [1.000, 1.000] | undefined (2) |
| time | 15 (12) | 0.933 | [0.786, 1.000] | undefined (4) |
| phone | 0 | no data | | |
| date | 104 (89) | 0.904 | [0.843, 0.953] | [0.838, 0.962] (30) |
| plain | 227 (168) | 0.985 | [0.968, 0.996] | [0.960, 1.000] (57) |
| **overall** | **352 (248)** | **0.959** | **[0.937, 0.979]** | **[0.931, 0.980] (84)** |

- The digit win rate is 1 − the cardinal rate (overall 0.041).
- Mean Δ (CTC-decided spans, n = 157): 2.439 nats/frame, clip CI [2.041, 2.857], group CI [1.832, 3.030] (49).
- Mean ΔDEC (decoder-decided spans, n = 195): 15.07 nats/span, clip CI [13.85, 16.30], group CI [13.43, 16.96] (57).
- Cross-checks (§6): span vs sentence winner agree on 348 / 349; **CTC and decoder agree on 154 / 154 clean spans**.
- **13 digit winners** (and 3 ties) among the 352 main spans (§3, §6.1 G): 10 date spans, all decoder-decided years; 1 time span (decoder); 2 plain spans (CTC), both "403".
- **`variant_best`** (§7): 1 of 352 main spans (0.003), the time span "12.00 นาฬิกา" with the variant `cardinal_jud`; and 2 of the 23 `latin_adjacent` spans, which are reported separately.

### Phone numbers: no data

Neither dataset contains a phone-number span ([0003](docs/decisions/0003-number-formats-and-coverage.md)). Price and time are thin. A plan for Porjai Central (CC-BY-SA-4.0) is on file in [docs/research/datasets.md](docs/research/datasets.md) §9. The user decided not to download it for now, so nothing was downloaded and phone stays "no data" ([0005](docs/decisions/0005-gate-4-results-review.md) §7).

### partial_gigaspeech2: input built, not yet scored

A third dataset, provided locally by the user ([0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md)). Its manifest is built with the generic TSV + audio input: 8,305 clips, 10.7 h, 0 dropped (none is longer than 30 s), 16 kHz mono ([docs/research/datasets.md](docs/research/datasets.md) §10). Numbers are written as digits, so it takes the same span path as FLEURS. Its licence is recorded as "unknown (user-provided)".

**No scoring run has been made.** Before one, these are to be decided (0006, "Deferred"): span rules for "/" (5/2), digit ranges (4-5) and "โควิด-19"; a source-group key for the group CI; and the report-format tests for a third dataset name. It will be reported on its own, never pooled.

### Listening check

The listening list has 19 selected spans, and the user filled in a Heard field for each ([docs/reports/2026-11-26-listening-list.md](docs/reports/2026-11-26-listening-list.md); §10 of each report). One listener; the list was not blind.
- **FLEURS (items 1–13, the 13 digit winners):** the Heard field is digit on 12. The remaining one, item 6 (test/14078229348975221602.wav, "12.00 นาฬิกา"), was heard as the variant `cardinal_jud`, which is also the `variant_best` span.
- **TVSpeech (items 14–19, the 6 spans where the method disagrees with the silver label):** the Heard field is cardinal on all 6, as the silver label says. For items 15–19 the user answered "Item was unnecessary": listening was not needed, because the transcript already spells the reading out. Those 5 rest on the transcript's written reading and are not independent evidence against the silver label. Only item 14 is ([0005](docs/decisions/0005-gate-4-results-review.md) §8).

Listening is evidence on a small set, not a relabelling. No reported figure changed because of it.

### Caveats

These are the fixed sentences of [0005](docs/decisions/0005-gate-4-results-review.md) §4:
- TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated.
- TVSpeech and FLEURS results are never pooled.
- FLEURS results are reported without ground truth.
- Sentence-id grouping does not cover shared speakers or articles.
- Whether the model was trained on FLEURS is not stated.
- Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech cannot be ruled out.

## Setup

You need [uv](https://docs.astral.sh/uv/) and Python 3.13 (`.python-version`). From the repo root:

```sh
uv sync --frozen
```

Then run everything with `uv run --frozen …`. `uv.lock` pins every dependency.

**Model weights and data are not in git.** `data/`, `models/` and `media/` are git-ignored.
- Model A is expected under `models/typhoon-whisper-medium-ctc/` and `models/typhoon-whisper-medium/`, and the raw datasets under `data/raw/`, in the main checkout ([0000](docs/decisions/0000-gate-1-model-and-data.md), "Conditions on the downloads").
- The loader checks the pinned revisions against the download records in `models/<repo>/.cache/huggingface/download/` ([docs/build/docker.md](docs/build/docker.md), "Run an evaluation on a manifest").
- **Every download needs the user's approval first.** The dataset downloads are recorded in [docs/research/datasets-downloaded.md](docs/research/datasets-downloaded.md). The model files and their pinned revisions are in [0000](docs/decisions/0000-gate-1-model-and-data.md), decision 1.
- The code finds the folders through `MASKED_ASR_MODELS_DIR` and `MASKED_ASR_DATA_DIR`. If a variable is not set, the code (`align/model.py`, `data/paths.py`) and the tests search upwards for `models/` and `data/`, so a worktree inside the main checkout finds them.

## Running

All commands below were checked with `--help`. `<main>` is the absolute path of the main checkout, which holds `data/` and `models/`. The recorded runs were made offline, with the environment shown below.

Build the clip manifests from `data/raw/` (no network):

```sh
uv run --frozen python -m masked_asr_alignment.data.build --dataset all
```

A local TSV + audio folder (`id<TAB>transcript`, plus `<id>.wav` in `audio/` or `matched_audio/`; [0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md)) is built on its own (options `--license`, `--split`, `--tsv`, `--audio-dir`):

```sh
uv run --frozen python -m masked_asr_alignment.data.build --tsv-input data/raw/partial-gigaspeech2 --name partial_gigaspeech2
```

Score a dataset manifest. One run is one dataset. Run TVSpeech first, because its prior check gates FLEURS:

```sh
MASKED_ASR_DATA_DIR=<main>/data MASKED_ASR_MODELS_DIR=<main>/models \
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  uv run --frozen python -m masked_asr_alignment.eval.run \
    --manifest <main>/data/interim/manifests/tvspeech.jsonl \
    --out <main>/data/runs/<run-id>
```

For FLEURS, use `--manifest <main>/data/interim/manifests/fleurs_th_th.jsonl` and add `--prior-check-summary <main>/data/runs/<tvspeech-run-id>/summary.json`. The FLEURS results are reportable only if that TVSpeech run used the same commit and settings, selected every clip, and passed the prior check. For a smoke test, add `--limit 5` or `--clip-id <id>` (repeatable). The driver writes `scores.jsonl`, `exclusions.jsonl`, `summary.json` and `run_manifest.json`, and refuses an `--out` that already holds a run unless you pass `--overwrite`.

Re-summarize a recorded run with both CIs, without re-aligning. It loads no model, writes only `--out`, and refuses an `--out` inside the run folder or a manifest that differs from the one the run used:

```sh
uv run --frozen python -m masked_asr_alignment.eval.resummarize \
  --run <main>/data/runs/<run-id> \
  --manifest <main>/data/interim/manifests/tvspeech.jsonl \
  --out <main>/data/results/<name>/resummary.json
```

Write the per-span winners file of a recorded run ([0007](docs/decisions/0007-winners-by-span-export.md)): one JSON line per span with its status (`winner`, `tie` or `excluded`), the winning text and its flags, written only to `--out`, never into the run folder:

```sh
uv run --frozen python -m masked_asr_alignment.eval.winners \
  --run <main>/data/runs/<run-id> \
  --out <main>/data/results/winners/<name>.jsonl
```

Write the manifest for the six synthetic TTS fixtures. They are test data, never evidence, and the audio files must already be under `data/synthetic/tts_kanya/`:

```sh
uv run --frozen python -m masked_asr_alignment.data.fixtures
```

The listening-list helper is not in the tree. It sits in the git-ignored `data/results/listening-list/` of the main checkout (see the listening list, "Audio files").

The `masked-asr-alignment` console script in `pyproject.toml` only prints a greeting. It is not the pipeline's entry point.

## Tests

```sh
uv run --frozen pytest
```

- The suite has **957 items**. With the model tests off, the last check gave **928 passed, 29 skipped, 0 failed** ([docs/quality/catalog.md](docs/quality/catalog.md), "Tests"). The 29 skips are 19 `model` items and 10 animation font cases for fonts that are not installed.
- **Markers** (registered in `tests/conftest.py`):
  - `model` needs `models/`. It is **skipped unless `MASKED_ASR_RUN_MODEL=1`**, even when `models/` is present, because these tests load about 3 GB and peak at about 5 GB. Run them with `MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model`.
  - `data` needs `data/raw/`, and `synthetic` needs `data/synthetic/`. Both skip when their folder is absent.
- Every test runs offline: a fixture blocks internet sockets.
- The test catalog, with every test ID and its source in the spec, is [docs/quality/catalog.md](docs/quality/catalog.md). QA reports are in [docs/quality/reports/](docs/quality/reports/).

## Docker

See [docs/build/docker.md](docs/build/docker.md).
- The image is **CPU-only on Linux**: Linux torch comes from the PyTorch CPU index, so the image has no CUDA.
- The base images (`python:3.13-slim-trixie`, uv 0.7.8 and the Dockerfile frontend) are **pinned by digest**.
- It runs **offline**. Model weights and data are **mounted** read-only (`/models`, `/data`), and run outputs go to a mounted `/runs`. Nothing is baked in.
- The page covers the build, the test suite in the container, evaluation runs and animation renders.
- MPS is not available in a container, so container runs are new CPU runs, not re-runs of the recorded MPS runs.
- Running on a GPU (for example an H100 on a Linux server) is a **future direction only**. It is not supported now; docker.md lists what it would need.

## Animations

[animations/README.md](animations/README.md) describes five Manim scenes: the CTC alignment path of both readings, the span mask over W, and the candidate comparison, including a `digit_leak` span decided by the decoder. They use real clips from the TVSpeech gate run `20261126-tvspeech-full-10b351a`, whose scores are byte-identical to those of `20261125-tvspeech-full-b69f3be`, the run the TVSpeech figures above come from (TVSpeech report, Provenance). Extraction runs on the host with the model; rendering needs no model and no LaTeX. System libraries are listed in [docs/manim-setup.md](docs/manim-setup.md).

## Repository layout

```
src/masked_asr_alignment/
  data/        manifests from the raw datasets and from TSV + audio folders, audio loading, TTS fixtures
  numbers/     normalization, number spans, digit and cardinal candidates
  align/       model A loading, emissions, CTC forced alignment, window W
  scoring/     CTC span score and digit-leak detector, decoder span CE
  eval/        run driver, metrics, bootstrap and group CIs, variants, re-summary
  constants.py
tests/         the pytest suite
animations/    Manim scenes
docs/
  decisions/   0000–0006: model, data and method decisions
  research/    model and dataset research
  reports/     run reports and the listening list
  quality/     test catalog and QA reports
  build/       docker.md
  team/        the agent team
Dockerfile, .dockerignore, pyproject.toml, uv.lock, .python-version
data/, models/, media/    git-ignored, local only
```

## Licences and credits

- **Model A**, as recorded in [docs/research/asr-models.md](docs/research/asr-models.md): the CTC head `typhoon-ai/typhoon-whisper-medium-ctc` is Apache-2.0, and the encoder `typhoon-ai/typhoon-whisper-medium` is MIT. No extra terms appear on either card.
- TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated.
- FLEURS (google/fleurs) is licensed CC-BY-4.0.
- partial_gigaspeech2 (user-provided, local only): the licence is recorded as "unknown (user-provided)" ([0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md)).
- No licence is stated for this project's own code: the repository has no licence file.

## Team and process

The work is done by a team of Claude Code agents, with the user making every decision at approval gates. See [docs/team/README.md](docs/team/README.md) and the pipeline order in [docs/team/roster.md](docs/team/roster.md). Decisions are recorded in [docs/decisions/](docs/decisions/).
