# 0000 — Gate 1: model and data

- Status: **Accepted**
- Date: 2026-11-20
- Decided by: the user ("go with your recommendations")
- Author: research-lead
- Based on: `docs/research/asr-models.md` v1, `docs/research/datasets.md` v1 (branch `data-curator/dataset-proposal`, 74d0b07)

## Decisions

| # | Item | Decision |
|---|---|---|
| 1 | ASR model | **A only.** `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a6988bc2f5fad6435632efba487e79e986c` (char-CTC head, Apache-2.0) on the frozen encoder `typhoon-ai/typhoon-whisper-medium` @ `945a87c38a2a6390e43dbca1d09c060fd4c00bc2` (MIT). Download ≈ 3.18 GB: encoder `model.safetensors`, `config.json`, `preprocessor_config.json`, tokenizer files; head `head.safetensors`, `config.json`, `ctc_vocab.json`. Skip the encoder repo's `adapter/` folder. No second aligner (model B) for now. |
| 2 | Data | **Minimal option, ≈ 1.5 GB:** FLEURS `th_th` test and validation splits (`google/fleurs`, CC-BY-4.0) and `typhoon-ai/TVSpeech` (CC-BY). |
| 3 | License limits | Treat the project as **non-commercial research**. Share-alike licenses are acceptable. Skip anything that needs an account or a gated-access agreement (GigaSpeech2, Common Voice) for now. |
| 4 | Clip length | The user has no own long audio planned. FLEURS and TVSpeech clips are assumed ≤ 30 s (model A's limit) `[ASSUMPTION]`; confirm from the manifests and flag any longer clip. |
| 5 | Test set and labels | **Not now.** No purpose-recorded set and no FLEURS gold labelling yet. Revisit after the first results, mainly for phone numbers and times. |

## Conditions on the downloads
- Pinned revisions only, `.safetensors` only, never `trust_remote_code`, and never execute the downloaded `standalone_align.py`. The head is re-implemented from its state dict.
- Dry-run first. If a dry run exceeds its approved size by more than 10 %, stop and ask the user.
- Data goes to `data/raw/` and model weights to `models/` in the **main checkout** (both git-ignored), not inside an agent worktree.

## Consequences
- The text normalizer must expand ๆ and verbalize every digit before alignment (characters outside model A's vocabulary are silently dropped).
- FLEURS transcripts use Arabic digits, so its spoken reading is unknown without labels. With decision 5, FLEURS serves as the real target set (results reported without ground truth), and TVSpeech, whose transcripts are written as spoken, provides the silver-labelled check of the method.
- Next stage: research-lead drafts `0001-scoring-method.md` for Gate 2.
