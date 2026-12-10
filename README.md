# masked-asr-alignment

When a Thai speaker reads a number aloud, which reading did they use? A number such as 20 can be read **digit by digit** (สองศูนย์, "two zero") or as a **cardinal** (ยี่สิบ, "twenty"). This project writes both readings into the transcript, scores each one against the audio with a Thai ASR model, and picks the one that fits the audio better. You get a per-clip winners file with the winning readings put into each clip's text, and per-dataset win rates by number format (price, time, phone, date, plain), with confidence intervals.

This is non-commercial research ([0000](docs/decisions/0000-gate-1-model-and-data.md), decision 3, as amended by [0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md): data the user provides locally may be used). The goal and constraints come from the user's requirements file, user_files/requirements.md, which is kept locally (git-ignored) and is not part of the repository.

## Key results at a glance

- **TVSpeech** (570 clips, silver labels): the cardinal reading wins on **0.860** of 463 main spans (196 clips), clip CI [0.817, 0.902].
- **FLEURS** `th_th` (1,447 clips, no labels): the cardinal reading wins on **0.959** of 352 main spans (248 clips), clip CI [0.937, 0.979].
- **Silver accuracy** on TVSpeech, combined rule: 455 / 461 = **98.7 %**, clip CI [97.7, 99.6].
- **Phone numbers: no data.** Neither dataset has a phone-number span, and price and time are thin.
- The two datasets are never pooled. Full tables, mean differences, group CIs and caveats are in [Results](#results).

## Quick start

1. **Install.** You need [uv](https://docs.astral.sh/uv/) and Python 3.13 (`.python-version`). From the repo root, pick one:

   - **The scoring pipeline** (build manifests, score, export winners). Needs no system libraries:

     ```sh
     uv sync --frozen
     ```

   - **The pipeline plus the animations** (`animations/`, Manim). Manim builds `pycairo` and `manimpango` against the system Pango and Cairo, so install those and `pkg-config` first, then add the `animations` extra:

     ```sh
     # Debian/Ubuntu
     sudo apt install libpango1.0-dev libcairo2-dev pkg-config
     # macOS (Homebrew)
     brew install pango cairo pkg-config

     uv sync --frozen --extra animations
     ```

     Rendering video also needs `ffmpeg` ([docs/manim-setup.md](docs/manim-setup.md)). On a machine without the Pango headers, `uv sync --extra animations` stops with `RequiredDependencyException: pangocairo >= 1.30.0 is required`; the plain `uv sync` above does not need them. A plain `uv sync` removes Manim from an environment that had it; run the second command again to get it back. The full test suite (see [Tests](#tests)) expects the extra: the animation frame checks need Manim.

   Then run everything with `uv run --frozen …`. `uv.lock` pins every dependency. The code runs in exact fp32 (TF32 off) on the device that `MASKED_ASR_DEVICE` names (`cuda`, `cuda:N`, `mps` or `cpu`); if it is unset, on CUDA, else MPS (Apple Silicon), else the CPU ([0009](docs/decisions/0009-cuda-gpu-support.md)). A requested device that is missing stops the run with an error; it never falls back. CUDA also needs a CUDA build of torch, which `uv sync` never installs (Linux gets CPU torch): a Linux x86_64 GPU server installs the separate `cuda/` project instead (see [Run on an NVIDIA GPU (CUDA)](#run-on-an-nvidia-gpu-cuda)). Plan for about 3.18 GB of model files and about 1.5 GB for the two built-in datasets ([0000](docs/decisions/0000-gate-1-model-and-data.md)). The fp32 weights take about 3 GB of memory, and the pipeline peaked at about 4.4–5.1 GB on MPS ([docs/build/docker.md](docs/build/docker.md)).

2. **Put the model and data in place.** They are not in git: `data/`, `models/` and `media/` are git-ignored.
   - Model A goes under `models/typhoon-whisper-medium-ctc/` and `models/typhoon-whisper-medium/`; the commands are in [Download the model](#download-the-model). Raw datasets go under `data/raw/`.
   - **Every download needs the user's approval first.** The model files and their pinned revisions are in [0000](docs/decisions/0000-gate-1-model-and-data.md), decision 1. The dataset downloads are recorded in [docs/research/datasets-downloaded.md](docs/research/datasets-downloaded.md).
   - The code finds the folders through `MASKED_ASR_MODELS_DIR` and `MASKED_ASR_DATA_DIR`. If a variable is not set, it searches upwards from the package's own folder for `models/` and for a `data/` that holds `raw/`, so a clone with both folders at its root needs no variables.

3. **Build the input.** This turns a dataset into a clip manifest, `data/interim/manifests/<name>.jsonl`. No network is used. Choose one:
   - **Your own data:** a folder inside `data/` with one TSV and one audio folder.

     ```
     data/raw/my_set/
       transcripts.tsv    one line per clip: id<TAB>transcript (UTF-8, no header)
       audio/             or matched_audio/; one <id>.wav per TSV line
     ```

     Write numbers in the transcript as Arabic digits (for example `ราคา 20 บาท`). The ids and the WAV files must match 1:1, or the build stops. Then run:

     ```sh
     uv run --frozen python -m masked_asr_alignment.data.build --tsv-input data/raw/my_set --name my_set
     ```

     The name must match `[a-z0-9_]+`, and must not be `tvspeech` or start with `fleurs`. Options: `--license` (default "unknown (user-provided)"), `--split` (default "test"), `--tsv`, `--audio-dir`.
   - **The built-in datasets** (TVSpeech and FLEURS, already in `data/raw/`):

     ```sh
     uv run --frozen python -m masked_asr_alignment.data.build --dataset all
     ```

4. **Score it.** Start with a smoke run on 5 clips. `<main>` is the absolute path of the checkout that holds `data/` and `models/`.

   ```sh
   MASKED_ASR_DATA_DIR=<main>/data MASKED_ASR_MODELS_DIR=<main>/models \
   HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
     uv run --frozen python -m masked_asr_alignment.eval.run \
       --manifest <main>/data/interim/manifests/my_set.jsonl \
       --out <main>/data/runs/<run-id>-smoke \
       --limit 5
   ```

   If it finishes, run the same command without `--limit 5` and with a new `--out`, such as `<main>/data/runs/<run-id>`. The recorded runs use run ids like `20261125-tvspeech-full-b69f3be` (date, dataset, scope, commit). A run refuses an `--out` that already holds a run unless you pass `--overwrite`. For the TVSpeech-then-FLEURS order, see [Running](#running).

5. **Export the winners file** ([0008](docs/decisions/0008-winners-by-clip-export.md)). It reads the finished run and the clip manifest the run used, and writes one JSON line per clip with the winning readings put into the text. It loads no model, `--out` must be outside the run folder, and a manifest whose sha256 differs from the run's record is refused. After writing it prints the clip counts by status and the unclear clips.

   ```sh
   uv run --frozen python -m masked_asr_alignment.eval.winners \
     --run <main>/data/runs/<run-id> \
     --manifest <main>/data/interim/manifests/<dataset>.jsonl \
     --out <main>/data/results/winners/<name>.jsonl
   ```

6. **Find the outputs.** The run files are in `data/runs/<run-id>/`, and the winners file is wherever `--out` pointed, for example `data/results/winners/`. Both folders are git-ignored. See [Outputs explained](#outputs-explained).

### Download the model

The code loads **model A** today ([0000](docs/decisions/0000-gate-1-model-and-data.md), decision 1). Decision record 0010 (accepted on 2026-12-09, not yet in the repository) replaces it with `typhoon-ai/typhoon-asr-edge`, but only once the 0010 build is merged. Until then, download model A. The approval rule in step 2 applies to every download.

**The tool.** The `hf` CLI comes with the project (huggingface_hub, pinned in `uv.lock`), so no separate install is needed. Run it from the repo root as `uv run --frozen hf …`; `uv run --frozen hf download --help` lists the options. Set `HF_HUB_DISABLE_XET=1` for the downloads: Xet transfers stalled on the machine used for the first download ([0001](docs/decisions/0001-scoring-method.md) §9).

**Name the files positionally, after the repo id, as below. Do not use `--include` for a list.** `--include` takes one pattern per flag. With `hf` 2.4.0, `--include a b c` reads `b` and `c` as file names and then ignores `--include` with only a warning, so `a` is never downloaded (checked with `--dry-run` on 2026-12-09).

#### Model A (the current default)

About 3.18 GB in all: the encoder's `model.safetensors` is about 3.06 GB and the head's `head.safetensors` about 117 MB. Add `--dry-run` to either command first to see the file list and sizes without downloading anything. If a dry run is more than 10 % over the approved size, stop and ask ([0000](docs/decisions/0000-gate-1-model-and-data.md), "Conditions on the downloads").

```sh
# Encoder: typhoon-ai/typhoon-whisper-medium (MIT), about 3.06 GB
HF_HUB_DISABLE_XET=1 uv run --frozen hf download typhoon-ai/typhoon-whisper-medium \
  config.json model.safetensors preprocessor_config.json \
  tokenizer.json tokenizer_config.json added_tokens.json special_tokens_map.json \
  vocab.json merges.txt normalizer.json \
  --revision 945a87c38a2a6390e43dbca1d09c060fd4c00bc2 \
  --local-dir models/typhoon-whisper-medium

# CTC head: typhoon-ai/typhoon-whisper-medium-ctc (Apache-2.0), about 117 MB
HF_HUB_DISABLE_XET=1 uv run --frozen hf download typhoon-ai/typhoon-whisper-medium-ctc \
  config.json ctc_vocab.json head.safetensors \
  --revision da0a5a6988bc2f5fad6435632efba487e79e986c \
  --local-dir models/typhoon-whisper-medium-ctc
```

- **Checked on 2026-12-09:** a `--dry-run` of each command at its pinned revision listed all 10 encoder files (3.1 GB, so `vocab.json`, `merges.txt` and `normalizer.json` exist at `945a87c`) and all 3 head files (116.8 MB). The download records in the main checkout's `models/` name the same revisions for every one of these files.
- **Left out on purpose:** the encoder repo's `adapter/` folder (0000 says to skip it) and the head repo's `standalone_align.py`, which the project never runs (0000, "Conditions on the downloads").
- **Why `hf download --local-dir`, and not a browser.** `--local-dir` writes a download record for each file, `models/<repo>/.cache/huggingface/download/<file>.metadata`, whose first line is the commit the file came from. The loader (`_check_revision` in `src/masked_asr_alignment/align/model.py`) reads that record for every model file it loads and stops if the record is missing (`no download record for …`) or names another commit. So files saved from a browser, or copied without their `.cache/` folder, do not load. When you copy `models/` to another machine, copy `.cache/` too.
- **Somewhere other than `models/`:** pass `--local-dir <dir>/typhoon-whisper-medium` and `--local-dir <dir>/typhoon-whisper-medium-ctc`, and set `MASKED_ASR_MODELS_DIR=<dir>`. Keep the two folder names as they are; the loader looks for them by name.

**Check the download.** This loads the model and runs the `model` tests on the device that `MASKED_ASR_DEVICE` selects (see [Tests](#tests); about 3 GB of weights, peak about 5 GB):

```sh
MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model -rs
```

Read the skip reasons that `-rs` prints. If the head's `ctc_vocab.json` is not found, every item skips with `models/ not found (set MASKED_ASR_MODELS_DIR)`. If a file or its download record is missing or at another revision, the items fail with the loader's message. Items that also need `data/` skip when it is missing. On 2026-12-09, with the model and the data in place, all 22 items passed on MPS.

#### Edge, `typhoon-ai/typhoon-asr-edge` (0010, coming)

**Not usable yet.** This tree has no edge loader. Edge becomes the default model only when the 0010 build is merged. The download alone does not make it work.

About 0.133 GB (CC-BY-SA-4.0 weights, Apache-2.0 code):

```sh
HF_HUB_DISABLE_XET=1 uv run --frozen hf download typhoon-ai/typhoon-asr-edge \
  typhoon_asr_edge.nemo tokenizer/tokenizer.model tokenizer/tokenizer.vocab tokenizer/vocab.txt \
  training_config.json README.md \
  --revision da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8 \
  --local-dir models/typhoon-asr-edge
```

Optional: edge's published greedy transcripts, 4 text files of about 1.3 MB that the 0010 loader check compares against (decision 6, approved separately):

```sh
HF_HUB_DISABLE_XET=1 uv run --frozen hf download typhoon-ai/typhoon-asr-edge \
  eval/tvspeech.ctc_greedy.jsonl eval/tvspeech.tdt_greedy.jsonl \
  eval/gs2_bench.ctc_greedy.jsonl eval/gs2_bench.tdt_greedy.jsonl \
  --revision da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8 \
  --local-dir models/typhoon-asr-edge
```

- **Checked on 2026-12-09** with `--dry-run` at `da33d5b`: the 6 model files (`typhoon_asr_edge.nemo` 133.3 MB) and the 4 `eval/` files exist.
- **Do not download `keyword_boosting/`.** It holds a pickle.
- **The `.nemo` is never loaded by the project.** It is an archive with a pickled checkpoint inside. It must be converted once to `models/typhoon-asr-edge/model.safetensors` (plus `model_config.json`) in an isolated, offline environment, without NeMo, under 0010 decision 3. The project loads only the converted `.safetensors`.
- **Convert it with the committed command** (0010 clarifications 11, 13), offline, no NeMo:

  ```sh
  uv run --frozen python -m masked_asr_alignment.align.edge_convert --nemo models/typhoon-asr-edge/typhoon_asr_edge.nemo --out models/typhoon-asr-edge
  ```

  It checks the `.nemo` sha256 first, refuses the whole archive if any member is unsafe (absolute path, `..`, link, special file), checks the archive's tokenizer against the pinned hash, loads the checkpoint only with `torch.load(..., weights_only=True)` and stops if that refuses, and reads the config with `yaml.safe_load`. It then writes `model.safetensors` and `model_config.json` and checks them against the Mac's sha256 (`b1d44889…7a30`, `37df1e8a…f1f9`); a refusal exits non-zero. The one-time conversion of 2026-12-09, with its steps and hashes, is recorded in `docs/research/models-downloaded.md` §2.

## Run on an NVIDIA GPU (CUDA)

The record is [0009](docs/decisions/0009-cuda-gpu-support.md). Device selection is in the code; the CUDA install is the `cuda/` sub-project (Clarification 10), for Linux x86_64 only.

**Device selection** (0009 decision 2 and clarifications 2 and 6):

- `MASKED_ASR_DEVICE` set to `cuda`, `cuda:N`, `mps` or `cpu` picks the device. Values are matched exactly: N is plain digits with no leading zero, and an empty value counts as unset.
- If it is unset, the code uses CUDA if torch sees a GPU, else MPS, else the CPU.
- Any other value stops with a `ValueError`. A requested device that this machine lacks stops with a `RuntimeError` before any model file is read. There is never a silent fallback.
- Every device runs in exact fp32 with TF32 off for matmul and cuDNN, with no bf16 or fp16 (decision 3). One GPU per process; clips are scored one at a time.
- The scoring method and thresholds do not change (decision 8). A CUDA run is not compared with the MPS runs (decision 4), and a report that uses one says so in its Provenance section.

**Install, on the server, from the repo root** (0009 Clarification 10):

```sh
uv sync --frozen --project cuda
```

- `cuda/pyproject.toml` and its own lock `cuda/uv.lock` install this repo's package (editable, by path) with `torch 2.15.0+cu132` and `torchaudio 2.11.1+cu132` from `https://download.pytorch.org/whl/cu132`. Every other package has the same version as in the root `uv.lock`.
- The build is CUDA 13.2. On an NVIDIA driver ≥ 580 (the server has 580.196, whose own limit is CUDA 13.0) it runs through CUDA 13.x minor-version compatibility, so the server smoke check below is the real test (Clarification 9).
- The environment is `cuda/.venv`, apart from the root `.venv`. Run everything on the server with `uv run --frozen --project cuda …`. The working directory stays where you run it, the repo root, so paths and the `data/` and `models/` lookup are the same as in [Quick start](#quick-start).
- On the server, do not use plain `uv sync` or `uv run`: they build the root `.venv` with CPU torch, and `MASKED_ASR_DEVICE=cuda` then stops with a `RuntimeError` saying that CUDA is not available.
- `cuda/` locks for Linux x86_64 only. Elsewhere, including the Mac, `uv sync --project cuda` stops with ``The current Python platform is not compatible with the lockfile's supported environments``.
- The root `pyproject.toml` and `uv.lock` have no CUDA in them; the Mac install, the Linux CPU install and the Docker image do not change.

**Server smoke check, before the first real GPU run** (0009 decision 9 and clarification 1). The user runs it on the server, from the repo root, with the model ([Download the model](#download-the-model)) and the data in place. It checks that the model runs on CUDA; it does not compare scores with the MPS runs.

1. Install with `uv sync --frozen --project cuda` (above).
2. Run the `model` tests on CUDA. It passes only with **0 failed AND 0 skipped**; a skip, listed by `-rs`, means the run did not use the GPU. The 22 items need the folders listed under **Markers** in [Tests](#tests).

   ```sh
   MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen --project cuda pytest -m model -rs
   ```

3. Run 5 clips on CUDA: the Quick start step 4 command, with `MASKED_ASR_DEVICE=cuda` and `--project cuda` added:

   ```sh
   MASKED_ASR_DEVICE=cuda \
   MASKED_ASR_DATA_DIR=<main>/data MASKED_ASR_MODELS_DIR=<main>/models \
   HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
     uv run --frozen --project cuda python -m masked_asr_alignment.eval.run \
       --manifest <main>/data/interim/manifests/tvspeech.jsonl \
       --out <main>/data/runs/<run-id>-cuda-smoke \
       --limit 5
   ```

4. Check the run's provenance in `run_manifest.json` (0009 decision 5, clarification 3):

   ```sh
   uv run --frozen --project cuda python -c "import json, sys; m = json.load(open(sys.argv[1])); print({k: m.get(k) for k in ('device', 'torch_version', 'cuda_version', 'gpu_name', 'tf32')})" <main>/data/runs/<run-id>-cuda-smoke/run_manifest.json
   ```

   It must show:
   - `device` `cuda` (or `cuda:N`);
   - `cuda_version` set, `13.2` for this build: the CUDA version torch was built with, not the driver's;
   - `gpu_name` set to the GPU's name;
   - `tf32` `{'cuda_matmul': False, 'cudnn': False}`.

The user sends the result to research-lead. A failure stops GPU use until the user decides what to do.

**CUDA Docker image: planned, not built yet** (0009 decision 7). It will be a second image, run with `docker run --gpus all …`, which needs the NVIDIA driver and the NVIDIA Container Toolkit on the server. The same smoke checks run inside the container. devops-builder will give the exact commands in [docs/build/docker.md](docs/build/docker.md) when the image exists. The current image stays CPU-only (see [Docker](#docker)).

## Outputs explained

### The run folder, `data/runs/<run-id>/`

| File | What it holds |
|---|---|
| `scores.jsonl` | One record per candidate (main `digit`, main `cardinal`, and any variant): the full candidate transcript `text`, the span offsets, the window W, the CTC and decoder scores, and the flags. |
| `exclusions.jsonl` | One line per excluded or flagged item, with its `reason` (for example `single_digit`, `vocab_skip`, `decoder_too_long`, `latin_adjacent`, `bpe_cross`). |
| `summary.json` | Win rates, mean differences and CIs per format and overall, the counts, the run settings (eps, eps_dec, leak threshold, git commit), the TVSpeech prior check or the FLEURS report gate, the group CI where defined, `variant_best`, and timings. |
| `run_manifest.json` | Provenance: git commit, model revisions, weights sha256, the spec constants, the dropped clip ids, and the data manifest's sha256. |

The run writes no report. The run reports in [docs/reports/](docs/reports/) were written from these files.

### The winners file

One JSON line per clip, in manifest order ([0008](docs/decisions/0008-winners-by-clip-export.md); code: `src/masked_asr_alignment/eval/winners.py`). The text starts from the transcript as the run scored it. Each number span is replaced by the winning reading, a single digit by its Thai reading, and a tie or an excluded span is kept as written and flagged. Clips with no number are included unchanged. Nothing is dropped. (The per-span file of [0007](docs/decisions/0007-winners-by-span-export.md) is retired; its winner rule, variant rule and guards still apply.) The clip fields:

| Field | Value |
|---|---|
| `dataset`, `clip_id` | From the manifest |
| `duration` | The clip's length in seconds, from the manifest, 3 decimals |
| `text` | The clip text with the replacements |
| `source_text` | The text before any replacement |
| `status` | `"clear"`: every span has a winner or is a single digit. `"unclear"`: at least one tie or excluded span. `"no_numbers"`: no span. |
| `unclear_spans` | The span ids kept as written, e.g. `["s1"]` |
| `spans` | One object per span (below) |

Each object in `spans`:

| Field | Value |
|---|---|
| `span_id`, `format`, `span_text` | Which span this is (ids `s0, s1, …`, as in the run) |
| `span_start`, `span_duration` | The span's scoring window W in seconds, 3 decimals. W can include short pauses around the number. Null for single-digit and excluded spans. |
| `status` | `"winner"`, `"tie"`, `"excluded"` or `"single_digit"` |
| `reading` | `"digit"` or `"cardinal"` for a winner; null otherwise |
| `reading_text` | What went into `text`: the winning reading, the single digit's Thai reading, or `span_text` for a tie or an excluded span |
| `reason` | Why the span was excluded; null otherwise |
| `scorer` | `"ctc"` or `"decoder"`, the scorer that decided the span |
| `delta` | Δ (CTC) or ΔDEC (decoder); positive means cardinal |
| `threshold` | The tie threshold used: ε (0.02) or ε_dec (0.5) |
| Flags | `latin_adjacent`, `digit_leak`, `bpe_cross` |
| `variant_best`, `best_variant`, `best_variant_text` | Set when a format variant beats both main readings. The text still holds the main winner. |

An example line from the local TVSpeech file, with `delta` rounded:

```json
{"dataset": "tvspeech", "clip_id": "5c6hg2Vn43M_1431872_1435648", "duration": 3.776, "text": "ในปีพันเก้าร้อยเก้าสิบเจ็ด เก้าสิบแปดเนี่ย", "source_text": "ในปีพันเก้าร้อยเก้าสิบเจ็ด เก้าสิบแปดเนี่ย", "status": "clear", "unclear_spans": [], "spans": [{"span_id": "s0", "format": "date", "span_text": "ปีพันเก้าร้อยเก้าสิบเจ็ด", "span_start": 0.22, "span_duration": 1.84, "status": "winner", "reading": "cardinal", "reading_text": "ปีพันเก้าร้อยเก้าสิบเจ็ด", "reason": null, "scorer": "ctc", "delta": 0.873, "threshold": 0.02, "latin_adjacent": false, "digit_leak": false, "bpe_cross": false, "variant_best": false, "best_variant": null, "best_variant_text": null}, {"span_id": "s1", "format": "plain", "span_text": "เก้าสิบแปด", "span_start": 2.0, "span_duration": 0.76, "status": "winner", "reading": "cardinal", "reading_text": "เก้าสิบแปด", "reason": null, "scorer": "ctc", "delta": 0.305, "threshold": 0.02, "latin_adjacent": false, "digit_leak": false, "bpe_cross": false, "variant_best": false, "best_variant": null, "best_variant_text": null}]}
```

**Tip:** keep clips with `status` `clear` for fully usable text. An unclear clip still holds a tie or an excluded span as written, so that number's reading is not decided.

The span counts are not the win-rate n. The file also holds scored spans that the main win rate leaves out, such as `latin_adjacent` ones (0007, decision 4). For TVSpeech run `20261125-tvspeech-full-b69f3be`, the local file `data/results/winners/tvspeech-winners_by_clip.jsonl` has 570 clips: 295 `clear`, 2 `unclear` (one tie each) and 273 `no_numbers`. Its spans are 468 `winner`, 2 `tie` and 316 `single_digit`.

## Before running your own data

- **One run is one dataset.** Results from different datasets are never pooled. Give each dataset its own run and its own `--out`.
- **Spans come from Arabic digits.** For any dataset other than TVSpeech, the run finds number spans only where the transcript writes digits. Numbers spelled out in Thai words give no spans. Single-digit numbers are never scored; they are counted as `single_digit` exclusions.
- **No group CI for a new dataset name.** Only the clip CI is given; `grouping_key` and `group_ci` are null in `summary.json`. A source-group key for a new dataset is not defined ([0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md), decision 3 and "Deferred").
- **No prior check.** The prior check runs only on TVSpeech, and only FLEURS is gated by it. A new dataset gets neither, and without labels there is no check of the method on your data. Its results are reported without ground truth.
- **Some number styles are not handled yet.** The current span rules do not cover "/" (house numbers such as 5/2), digit ranges ("4-5", "955-2589") or "โควิด-19". These are deferred in [0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md) ("Deferred") and would amend [0003](docs/decisions/0003-number-formats-and-coverage.md). Check such spans before you use them.
- **The report-format tests know only the TVSpeech and FLEURS names** (0006, "Deferred"). This matters only if you write a run report in `docs/reports/`.
- **Audio.** Clips longer than 30 s are dropped at build time. The model expects 16 kHz mono; other rates are resampled and multi-channel audio is mixed down when the clip is loaded.
- **Run time.** Clips without number spans are not aligned, so the time depends on the clips that have them. On MPS, the recorded runs took about 1.27 s per aligned clip: TVSpeech 198 aligned clips in about 265 s of driver time, FLEURS 264 in 340 s ([docs/reports/2026-11-26-fleurs-run.md](docs/reports/2026-11-26-fleurs-run.md), §1).
  - `[ASSUMPTION]` At that rate, a set the size of partial_gigaspeech2 (8,305 clips) would take up to about 3 hours on MPS if every clip had a span. This is an extrapolation, not a measurement.
  - `[ASSUMPTION]` On the CPU, expect about 3–10× longer per clip ([docs/build/docker.md](docs/build/docker.md), "MPS and CPU"; not measured).
  - Keep the machine awake. The FLEURS run took 5,889 s of wall time against 340 s of driver time, probably because the machine slept (an `[ASSUMPTION]` in the FLEURS report).

## How it works

The method spec is [0001](docs/decisions/0001-scoring-method.md), amended by [0002](docs/decisions/0002-decoder-scorer-for-digit-leak.md), [0004](docs/decisions/0004-tvspeech-calibration-and-group-ci.md) and [0005](docs/decisions/0005-gate-4-results-review.md), and clarified by [0003](docs/decisions/0003-number-formats-and-coverage.md). [0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md) adds a generic TSV + audio input, [0007](docs/decisions/0007-winners-by-span-export.md) adds a winners file, and [0008](docs/decisions/0008-winners-by-clip-export.md) makes it per clip. Those records are the authority; this is a summary.

- **Model A** ([0000](docs/decisions/0000-gate-1-model-and-data.md)): the character-CTC head `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a6988bc2f5fad6435632efba487e79e986c`, on the frozen encoder `typhoon-ai/typhoon-whisper-medium` @ `945a87c38a2a6390e43dbca1d09c060fd4c00bc2`. Pinned revisions, `.safetensors` only, no `trust_remote_code`. It runs in exact fp32 (TF32 off) on CUDA, MPS or the CPU: the device `MASKED_ASR_DEVICE` names, else the first one available in that order ([0009](docs/decisions/0009-cuda-gpu-support.md)).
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
- **The winners file** ([0007](docs/decisions/0007-winners-by-span-export.md), per clip since [0008](docs/decisions/0008-winners-by-clip-export.md)): it uses the same winner rule as the win rates, on the run's own ε and ε_dec, and changes no figure.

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
- A winners file for this run exists only as a local example, `data/results/winners/tvspeech-winners_by_clip.jsonl` (git-ignored, not in the repository; see [The winners file](#the-winners-file)).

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

## Running

The full command reference. All commands below were checked with `--help`. `<main>` is the absolute path of the main checkout, which holds `data/` and `models/`. The recorded runs were made offline, with the environment shown below.

**Where the code looks for models and data.** Model A is expected under `models/typhoon-whisper-medium-ctc/` and `models/typhoon-whisper-medium/`, and the raw datasets under `data/raw/`, in the main checkout ([0000](docs/decisions/0000-gate-1-model-and-data.md), "Conditions on the downloads"). The loader checks the pinned revisions against the download records in `models/<repo>/.cache/huggingface/download/` ([docs/build/docker.md](docs/build/docker.md), "Run an evaluation on a manifest"); [Download the model](#download-the-model) has the commands that write them. Set `MASKED_ASR_MODELS_DIR` and `MASKED_ASR_DATA_DIR`, or leave them unset: the code (`align/model.py`, `data/paths.py`) and the tests then search upwards for `models/` and `data/`, so a worktree inside the main checkout finds them.

Build the clip manifests from `data/raw/` (no network):

```sh
uv run --frozen python -m masked_asr_alignment.data.build --dataset all
```

A local TSV + audio folder (`id<TAB>transcript`, plus `<id>.wav` in `audio/` or `matched_audio/`; [0006](docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md)) is built on its own (options `--license`, `--split`, `--tsv`, `--audio-dir`). The folder must be inside the data root:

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

Write the per-clip winners file of a recorded run ([0008](docs/decisions/0008-winners-by-clip-export.md)): one JSON line per clip with its text, the winning readings put in, its status (`clear`, `unclear` or `no_numbers`) and its spans, written only to `--out`, never into the run folder. `--manifest` must be the clip manifest the run used (its sha256 is checked). For a run made with `--limit` or `--clip-id`, the file covers only the clips in the run files, and the printed summary says the run is partial. It refuses an existing `--out` unless you pass `--overwrite`:

```sh
uv run --frozen python -m masked_asr_alignment.eval.winners \
  --run <main>/data/runs/<run-id> \
  --manifest <main>/data/interim/manifests/<dataset>.jsonl \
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

- The suite has **1011 items** in 37 files ([docs/quality/catalog.md](docs/quality/catalog.md), "Tests"). With the model tests off, a run on 2026-12-04 gave **982 passed, 29 skipped, 0 failed**. The 29 skips are 19 `model` items and 10 animation font cases for fonts that are not installed.
- **Markers** (registered in `tests/conftest.py`):
  - `model` needs `models/`. It is **skipped unless `MASKED_ASR_RUN_MODEL=1`**, even when `models/` is present, because these tests load about 3 GB and peak at about 5 GB. Run them with `MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model`.
  - The `model` tests run on the device that `MASKED_ASR_DEVICE` selects. If it names a device this machine lacks, every `model` item skips with a reason naming the variable. The GPU smoke check ([0009](docs/decisions/0009-cuda-gpu-support.md), decision 9, run on the server from the repo root before the first real GPU run, after `uv sync --frozen --project cuda`) is:

    ```sh
    MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen --project cuda pytest -m model -rs
    ```

    It passes only with **0 failed and 0 skipped**: on 2026-12-09 the same 22 items gave `22 passed` on MPS. A skip (listed by `-rs`) means the run did not use the GPU.

    The 22 items need these files on the server:
    - `models/`: all of them.
    - `data/synthetic/`: E2E-01, E2E-02 and SMK-03.
    - `data/raw/` plus `data/interim/manifests/tvspeech.jsonl`: E2E-03.

    If a folder is missing, the items that need it skip (a missing `tvspeech.jsonl` with `data/raw/` present makes E2E-03 fail instead). Either way the smoke check does not pass, because it requires 0 failed and 0 skipped (0009, clarification 1).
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
- A CUDA image for a GPU server (for example an H100) is part of [0009](docs/decisions/0009-cuda-gpu-support.md), decision 7, and is not built yet. This image stays CPU-only. See [Run on an NVIDIA GPU (CUDA)](#run-on-an-nvidia-gpu-cuda).

## Animations

[animations/README.md](animations/README.md) describes five Manim scenes: the CTC alignment path of both readings, the span mask over W, and the candidate comparison, including a `digit_leak` span decided by the decoder. They use real clips from the TVSpeech gate run `20261126-tvspeech-full-10b351a`, whose scores are byte-identical to those of `20261125-tvspeech-full-b69f3be`, the run the TVSpeech figures above come from (TVSpeech report, Provenance). Extraction runs on the host with the model; rendering needs no model and no LaTeX. Manim is the optional `animations` extra: install it with `uv sync --frozen --extra animations` (see [Quick start](#quick-start)). System libraries are listed in [docs/manim-setup.md](docs/manim-setup.md).

## Repository layout

```
src/masked_asr_alignment/
  data/        manifests from the raw datasets and from TSV + audio folders, audio loading, TTS fixtures
  numbers/     normalization, number spans, digit and cardinal candidates
  align/       model A loading, emissions, CTC forced alignment, window W
  scoring/     CTC span score and digit-leak detector, decoder span CE
  eval/        run driver, metrics, bootstrap and group CIs, variants, re-summary, winners export
  constants.py
tests/         the pytest suite
animations/    Manim scenes
docs/
  decisions/   0000–0009: model, data, method, export and GPU decisions
  research/    model and dataset research
  reports/     run reports and the listening list
  quality/     test catalog and QA reports
  build/       docker.md
  team/        the agent team
cuda/          the CUDA (cu132) install for a Linux x86_64 GPU server: pyproject.toml, uv.lock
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
