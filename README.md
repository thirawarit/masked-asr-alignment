# masked-asr-alignment

When a Thai speaker reads a number aloud, which reading did they use? `20` can be read digit by digit (สองศูนย์) or as a cardinal (ยี่สิบ).
This project writes both readings into the transcript, scores each one against the audio with the Thai ASR model [`typhoon-ai/typhoon-asr-edge`](https://huggingface.co/typhoon-ai/typhoon-asr-edge) (CTC forced alignment, scored only over the frames of the number), and reports which reading fits better.
The output is one score record per reading, plus win rates per number format (price, time, phone, date, plain) with confidence intervals.

Run every command below from the repository root, in order.

## 1. Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (any recent version)
- Python 3.13 (uv installs it for you if it is missing)
- git

```sh
git clone https://github.com/thirawarit/masked-asr-alignment.git
cd masked-asr-alignment
```

## 2. Install

Mac, or any machine without an NVIDIA GPU (CPU or Apple MPS):

```sh
uv sync --frozen
```

Linux server with an NVIDIA GPU (CUDA build of torch, kept in `cuda/.venv`):

```sh
uv sync --frozen --project cuda
```

On the NVIDIA server, write every later `uv run --frozen …` command as `uv run --frozen --project cuda …`. Plain `uv run` there uses CPU torch.

## 3. Get the model

Download `typhoon-ai/typhoon-asr-edge` (about 0.13 GB) into `models/typhoon-asr-edge/`:

```sh
uv run --frozen hf download typhoon-ai/typhoon-asr-edge typhoon_asr_edge.nemo tokenizer/tokenizer.model --local-dir models/typhoon-asr-edge
```

Convert it once to `model.safetensors` and `model_config.json` (offline, no NeMo needed):

```sh
uv run --frozen python -m masked_asr_alignment.align.edge_convert --nemo models/typhoon-asr-edge/typhoon_asr_edge.nemo --out models/typhoon-asr-edge
```

## 4. Get the data

Download the two built-in test sets into `data/raw/` (TVSpeech about 0.43 GB, FLEURS Thai about 0.84 GB):

```sh
uv run --frozen hf download typhoon-ai/TVSpeech data/test-00000-of-00001.parquet README.md --repo-type dataset --revision b5cca17eb2933e96badabb96531545ed1f1bc318 --local-dir data/raw/tvspeech
uv run --frozen hf download google/fleurs data/th_th/test.tsv data/th_th/dev.tsv data/th_th/audio/test.tar.gz data/th_th/audio/dev.tar.gz --repo-type dataset --revision 70bb2e84b976b7e960aa89f1c648e09c59f894dd --local-dir data/raw/fleurs_th_th
```

Build the clip manifests (writes `data/interim/manifests/tvspeech.jsonl` and `fleurs_th_th.jsonl`):

```sh
uv run --frozen python -m masked_asr_alignment.data.build --dataset all
```

Your own data instead: put one `transcripts.tsv` (`id<TAB>transcript`, numbers written as digits) and an `audio/` folder with `<id>.wav` files in `data/raw/my_set/`, then:

```sh
uv run --frozen python -m masked_asr_alignment.data.build --tsv-input data/raw/my_set --name my_set
```

## 5. Run

Score the first 5 TVSpeech clips:

```sh
uv run --frozen python -m masked_asr_alignment.eval.run --manifest data/interim/manifests/tvspeech.jsonl --out data/runs/tvspeech-smoke --limit 5
```

The results land in `data/runs/tvspeech-smoke/`:

- `scores.jsonl`: one record per candidate reading (span window, span score, per-piece score, sentence loss, flags);
- `summary.json`: win rates, mean differences and confidence intervals, per format and overall;
- `exclusions.jsonl`: spans that were skipped or flagged, with the reason;
- `run_manifest.json`: provenance (git commit, model file hashes, device, settings).

Drop `--limit 5` to score the whole set; use a new `--out` folder (or add `--overwrite`). For FLEURS use `--manifest data/interim/manifests/fleurs_th_th.jsonl`.

The device is picked automatically (CUDA, then MPS, then CPU). To force one, put `MASKED_ASR_DEVICE=cpu` (or `mps`, `cuda`, `cuda:1`) in front of the command. On the NVIDIA server:

```sh
MASKED_ASR_DEVICE=cuda uv run --frozen --project cuda python -m masked_asr_alignment.eval.run --manifest data/interim/manifests/tvspeech.jsonl --out data/runs/tvspeech-cuda-smoke --limit 5
```

If `models/` or `data/` are somewhere else, point to them with `MASKED_ASR_MODELS_DIR=/path/to/models` and `MASKED_ASR_DATA_DIR=/path/to/data` in front of the commands.

The tie threshold and the digit-leak threshold are not fixed yet; until they are, the run uses raw differences and writes `"unset"` for them in `summary.json` and `run_manifest.json`.

## 6. Winners per clip

Turn the run into one JSON line per clip, with the winning reading of each number span written into the clip's text:

```sh
uv run --frozen python -m masked_asr_alignment.eval.winners --run data/runs/tvspeech-smoke --manifest data/interim/manifests/tvspeech.jsonl --out data/winners/tvspeech-smoke.jsonl
```

On the NVIDIA server:

```sh
uv run --frozen --project cuda python -m masked_asr_alignment.eval.winners --run data/runs/tvspeech-smoke --manifest data/interim/manifests/tvspeech.jsonl --out data/winners/tvspeech-smoke.jsonl
```

Each line holds the clip id, its text with the winners put in, a `status` (`clear`, `unclear` or `no_numbers`), and one entry per number span: the winning reading (`digit` or `cardinal`), its text, the score difference, and where the span is in the audio (`span_start`, `span_duration`, in seconds).

- `--manifest` must be the manifest the run used.
- `--out` must be outside the run folder.
- It loads no model.

## 7. Tests

```sh
uv run --frozen pytest -q
```

Tests that need the model are skipped unless you ask for them. To run them (on the NVIDIA server, on the GPU):

```sh
MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen --project cuda pytest -m model -rs
```

## More

- Method, decisions and reports: [docs/](docs/)
- Docker (CPU): [docs/build/docker.md](docs/build/docker.md)
- Animations: [animations/README.md](animations/README.md)

Licences: typhoon-asr-edge weights CC-BY-SA-4.0; TVSpeech CC-BY; FLEURS CC-BY-4.0. This is non-commercial research.
