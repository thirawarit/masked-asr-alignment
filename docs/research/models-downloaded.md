# Models downloaded

Earlier model downloads (`models/typhoon-whisper-medium`, `models/typhoon-whisper-medium-ctc`) are not recorded here.

## 1. `typhoon-ai/typhoon-asr-edge` (replaces model A)

- Date: 2026-12-09
- Owner: data-curator (Phase 2, download only)
- Authority: user approvals at Gate 1 for the model change:
  - Model files: "Approve, convert once" (about 0.133 GB: the .nemo file plus tokenizer files, skipping the pickle in `keyword_boosting/`).
  - Published outputs: "Published outputs (Recommended)" (edge's published transcription files, 1.3 MB, text only; a separate approval).
- Source: `docs/research/asr-models.md` §8.4 (download table).
- Repo: `typhoon-ai/typhoon-asr-edge` (model). Not gated. No login used.
- Revision: `da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8` (2026-12-01, "Model card: arXiv link and citation").
- License: model weights **CC-BY-SA-4.0 (share-alike)**, code Apache-2.0. Hub tag `license:cc-by-sa-4.0`; the card says "Model weights: CC-BY-SA-4.0. Code: Apache-2.0."
- Location: main checkout `models/typhoon-asr-edge/`, git-ignored by `/models/` in `.gitignore`. Not in any worktree.
- Tool: `hf` CLI 2.4.0 (`uv run --frozen hf download … --revision <sha> --local-dir …`, files named explicitly).
  `hf download` wrote `.cache/huggingface/download/<file>.metadata` for each file.
- **Not opened.** The `.nemo` archive was not extracted, opened, unpickled or loaded. NeMo was not installed. Conversion to `.safetensors` is pending under decision 0010 (alignment-engineer).
- Excluded: `keyword_boosting/` (contains the pickle `translit_nn.pt`) and `.gitattributes`.

### Budget check (dry run from the Hub tree API at the pinned revision)

| Set | Files | Dry-run bytes | Approved | Within +10 %? |
|---|---|---|---|---|
| Model files | 6 | 133,441,618 | 133,443,253 | Yes |
| Published outputs (`eval/`) | 4 | 1,323,646 | 1,323,646 (1.3 MB) | Yes |
| **Total** | **10** | **134,765,264** | | |

The model set is 1,635 bytes under the §8.4 figure. That figure counts `.gitattributes` (1,635 bytes) in the README row, and `.gitattributes` was not downloaded.

### Files

For LFS files the SHA-256 equals the Hub LFS oid. For non-LFS files the git blob SHA-1 equals the tree `oid`, and the SHA-256 was computed locally.

| File | Bytes | LFS | SHA-256 | Hub check |
|---|---|---|---|---|
| `typhoon_asr_edge.nemo` | 133,335,040 | yes | `5a66e44bf6467c91ca01898cd166c7c57dc1482f5da66026fc87102fd78aa3b9` | = LFS oid |
| `tokenizer/tokenizer.model` | 39,812 | yes | `583a8eff9711bf6aef637d83ee617c5fcf8d56b25cb18f3a9b3f3ed45402f1f9` | = LFS oid |
| `tokenizer/tokenizer.vocab` | 34,170 | no | `1f4545e58066eee5fa540cee908e9a3baa2f9ba802245a96f7d1031656e56de1` | blob `63de48dd…` |
| `tokenizer/vocab.txt` | 23,004 | no | `7683c26eef3cc60a7cf0fe32e205530c081fb0a3a7d4237f6c401283f3586a57` | blob `dc6889f2…` |
| `training_config.json` | 947 | no | `ab6cd43abe6671464475d313637cc8c65ad45b2fdf58005772b493d2911ca8d2` | blob `fde9e4b4…` |
| `README.md` | 8,645 | no | `afd16f61d9e4254ee4fd18840180ccb4b729024fd8d91d04d4a9b8356ab63f39` | blob `44c8daa4…` |
| `eval/gs2_bench.ctc_greedy.jsonl` | 178,423 | no | `61adcbeb17f38ab6b6108b7f35c87a60305621157a5b5423088e532b883aa381` | blob `824b206c…` |
| `eval/gs2_bench.tdt_greedy.jsonl` | 179,462 | no | `81c37f0c348572f2b565971662cbca458c37fd5e536e27f1fbad30ae5ed5f419` | blob `4b008d91…` |
| `eval/tvspeech.ctc_greedy.jsonl` | 481,259 | no | `ce4d3c51b410c47dd163ddcc1bda0f596cc891d009236576d95d6c567bf1239e` | blob `73f7b1ee…` |
| `eval/tvspeech.tdt_greedy.jsonl` | 484,502 | no | `886c094706f960913b10fa1c83a37dc775d1402231b37a616711a0253c379597` | blob `44bc065c…` |

### Checks run (no network, after the download)

- `masked_asr_alignment.data.provenance.verify_file` on all 10 files: every metadata record names `da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8`, and the two LFS files' SHA-256 equal their recorded etag.
- Byte size of each file equals the tree API size.
- SHA-256 of each LFS file equals the tree API LFS oid. Git blob SHA-1 of each non-LFS file equals the tree API `oid`.
- No other files are in the folder (apart from `.cache/`), so nothing from `keyword_boosting/` was fetched.
- The only file read as text was `README.md`, to confirm the license lines.

## 2. Conversion (0010 decision 3)

- Date: 2026-12-09
- Owner: alignment-engineer (BUILD step 1 of 0010, the one-time conversion)
- Authority: the user's words, verbatim: "Approve, convert once" and "Approve 0010".
- Result: **PASS**. `torch.load(..., weights_only=True)` accepted the checkpoint. It is a plain `collections.OrderedDict` of 667 tensors with no other entries.
- From now on, project code loads only `models/typhoon-asr-edge/model.safetensors` and `model_config.json`. The `.nemo` and the extracted `.ckpt` are never opened again.

### Environment (isolated, offline)

- **Scratch venv outside the repo:** `/private/tmp/claude-501/s/182906616465/scratchpad/edge-convert/venv`, CPython 3.13.3, created with `UV_OFFLINE=1 uv venv --python 3.13 …` (uv 0.7.8).
- **Packages, all from the local uv cache with `UV_OFFLINE=1`; nothing came from the network.**
  - A plain `uv pip install torch safetensors pyyaml numpy` could not resolve offline: it reported that `markupsafe` "needs to be downloaded", although the wheel was in the cache.
  - So I installed exact pins with `--no-deps`: `UV_OFFLINE=1 uv pip install --python <venv>/bin/python --no-deps -r requirements.txt`. The pins are the project's `uv.lock` versions: the four requested packages plus torch's own runtime dependencies.
  - Installed: torch 2.15.0, safetensors 0.8.0, pyyaml 6.0.3, numpy 2.5.5, plus filelock 4.2.12, fsspec 2026.9.0, jinja2 3.1.6, markupsafe 3.0.4, mpmath 1.3.0, networkx 3.7, setuptools 84.2.1, sympy 1.14.0 and typing-extensions 4.16.0. Nothing else was installed: no NeMo, no sentencepiece, no huggingface_hub.
- **Every step ran with `HF_HUB_OFFLINE=1` and `python -I`.** The scripts lived in `…/edge-convert/scripts/`, apart from the extraction folder `…/edge-convert/extracted/` (new and empty before extraction). Every path was passed as an argument.
- **Network guard in `convert.py`:** after its imports and before reading any file, the script replaces `socket.socket.connect`, `connect_ex`, `sendto`, `socket.create_connection`, `getaddrinfo` and `gethostbyname` with a function that raises. None of them fired.
  - The first run put the guard before `import torch`. It failed while importing (`ssl` subclasses `socket.socket`), before any file was read or written. I moved the guard below the imports and ran the script again.
- **NeMo was never imported.** At the end of the run, `sys.modules` held no `nemo` or `nemo.*` entry, and NeMo is not installed in the venv.

Command lines, run in this order. `S` is `/private/tmp/claude-501/s/182906616465/scratchpad/edge-convert` and `M` is the main checkout's `models/typhoon-asr-edge`. Both were written out in full when the commands ran.

```
UV_OFFLINE=1 uv venv --python 3.13 S/venv
UV_OFFLINE=1 uv pip install --python S/venv/bin/python --no-deps -r S/scripts/requirements.txt
HF_HUB_OFFLINE=1 S/venv/bin/python -I S/scripts/list_members.py   M/typhoon_asr_edge.nemo S/members.json
HF_HUB_OFFLINE=1 S/venv/bin/python -I S/scripts/extract_selected.py M/typhoon_asr_edge.nemo S/extracted
HF_HUB_OFFLINE=1 S/venv/bin/python -I S/scripts/inspect_config.py  S/extracted/model_config.yaml
HF_HUB_OFFLINE=1 S/venv/bin/python -I S/scripts/convert.py  M/typhoon_asr_edge.nemo S/extracted M M S/report.json
HF_HUB_OFFLINE=1 S/venv/bin/python -I S/scripts/postcheck.py M
```

Script hashes (sha256). The scripts stay in the scratchpad and are not committed.

| Script | SHA-256 |
|---|---|
| `requirements.txt` | `4c37801fcebdd0beb450824a6c58959e2b4ee8a34d0a7d7998ef03f8c8b1d760` |
| `list_members.py` | `720ebb861194ff548ffe9c5d4e1ff37caa5897e0614ae7e1f13a5af8c5d50b1d` |
| `extract_selected.py` | `a3d55d6b36fa28f81dcf54316833892e0a5b0923d3f2cf8167b814c3c91ca0e8` |
| `convert.py` | `c175b875adc0d56900176ec6ac88a75246d21f8ccbc1fa7e7ba97dc77b16913c` |
| `postcheck.py` | `32ee4b96cde12127e79f76f4bbcab287de5d1d90165c4f7a25af3d3de3e14a33` |

### Archive listing (`tarfile`, before any extraction)

The archive is an uncompressed PAX tar (`tarfile` format 2) with 6 members. None has an absolute path, a `..` component, a symlink, a hardlink or a special file type.

| Member | Type | Bytes | Mode | Extracted? |
|---|---|---|---|---|
| `.` | dir | 0 | 0700 | no (directory) |
| `./4aea1ed976164499ac0c52852d4e6fa5_tokenizer.vocab` | file | 34,170 | 0644 | yes |
| `./5ba47384e0a64505ba03ba1e6eccae9d_vocab.txt` | file | 23,004 | 0644 | yes |
| `./b885fe0a00d642a1860cfd8852c1761c_tokenizer.model` | file | 39,812 | 0644 | yes |
| `./model_config.yaml` | file | 303,205 | 0644 | yes |
| `./model_weights.ckpt` | file | 132,921,551 | 0644 | yes |

Extraction:
- The 5 wanted members went under their base names into the empty folder, with `tarfile.extract(..., filter="data")`.
- Before that, the script ran its own checks: path, link and type, and that every resolved target stays inside the folder.
- The archive holds nothing beyond these, so nothing was left out.

### Loading

- **Checkpoint:** `torch.load(ckpt, map_location="cpu", weights_only=True)` **succeeded**. I added no safe globals and never used `weights_only=False`.
- **Config:** `yaml.safe_load` only.

### Hashes

| File | Bytes | SHA-256 |
|---|---|---|
| `typhoon_asr_edge.nemo` (input, unchanged) | 133,335,040 | `5a66e44bf6467c91ca01898cd166c7c57dc1482f5da66026fc87102fd78aa3b9` (equals §1) |
| inner `model_weights.ckpt` | 132,921,551 | `cc8e47f1993e78f4629790b281a0172792bafddac5bc187927d4f367aec69b8e` |
| inner `model_config.yaml` | 303,205 | `31ea5c8500ec5a48aacfa69131dfa3970bb0684e2725ce48360afe0f5e95fa03` |
| **output `model.safetensors`** | 132,750,228 | `b1d44889d4f9f4830d802f1e9caddcd414e2c0dd0419cfd7a264cc26957b7a30` |
| **output `model_config.json`** | 314,734 | `37df1e8ab6319e7d1fb01b0d76edf2b3b59d432e39144df909761f61703058f1` |

The outputs are in the main checkout's `models/typhoon-asr-edge/`, git-ignored by `/models/`. The `.nemo` and all downloaded files were not changed or deleted. The `.nemo` hash was checked again during the conversion and matches.

The `model.safetensors` header metadata (string to string) records:
- `source_repo`, `source_revision` (`da33d5b3…`) and `source_file`;
- `source_nemo_sha256` and `source_ckpt_sha256`;
- `converted_by` = "0010 decision 3 (one-time)";
- `format` = "pt".

### Tokenizer identity (archive copy compared with the downloaded copy)

| Archive member | Downloaded file | SHA-256 (both) | Byte-identical |
|---|---|---|---|
| `b885fe0a…_tokenizer.model` | `tokenizer/tokenizer.model` | `583a8eff9711bf6aef637d83ee617c5fcf8d56b25cb18f3a9b3f3ed45402f1f9` | **yes** |
| `4aea1ed9…_tokenizer.vocab` | `tokenizer/tokenizer.vocab` | `1f4545e58066eee5fa540cee908e9a3baa2f9ba802245a96f7d1031656e56de1` | yes |
| `5ba47384…_vocab.txt` | `tokenizer/vocab.txt` | `7683c26eef3cc60a7cf0fe32e205530c081fb0a3a7d4237f6c401283f3586a57` | yes |

The extracted tokenizer copies are not used. The project uses the downloaded `tokenizer/` files.

### State dict

- **Entries:**
  - 667 entries, all tensors, so no non-tensor entries were dropped.
  - Keys are unchanged.
  - Dtypes: 651 fp32 and 16 int64.
- **Dtype in the output:**
  - Every floating tensor is fp32. They already were, so no values changed.
  - The 16 int64 entries are `encoder.layers.{0..15}.conv.batch_norm.num_batches_tracked`, scalar counters equal to 759,491 in layer 0. **They keep int64; they were not cast to fp32.** They are unused at inference.
- **Round trip:**
  - `safetensors.torch.load_file` gives back the same 667 keys.
  - Every tensor has the same dtype and shape and is `torch.equal` both to what was written and to the originally loaded tensor: 0 mismatches.
  - Every floating tensor is finite.
  - `model_config.json`, read back, equals the parsed YAML.
- **Parameter count:**
  - 33,169,015 elements in total.
  - **33,139,847 parameters**, which excludes the BatchNorm running stats and counters (48 buffers in the encoder layers) and the 2 preprocessor buffers. This matches "33.1M".

| Key group | Keys | Elements | Notes |
|---|---|---|---|
| `preprocessor.featurizer` | 2 | 20,960 | buffers: `window` [400] and `fb` [1, 80, 257] |
| `encoder` | 652 | 26,136,848 | 26,128,640 without BN running stats; `pre_encode` (12 keys, 794,880 elements) + `layers.0–15` |
| `decoder` (TDT prediction net) | 5 | 4,593,280 | `prediction.embed` [2049, 640], 1-layer LSTM with hidden size 640 |
| `joint` (TDT joint) | 6 | 1,891,334 | `enc` [640, 256], `pred` [640, 640], `joint_net.2` [2054, 640] (2048 pieces + blank + 5 durations) |
| `ctc_decoder` (aux CTC head) | 2 | 526,593 | `decoder_layers.0.weight` [2049, 256, 1], `bias` [2049] |

The per-layer encoder keys, layer 0 shown:
- Macaron FFN 1: `norm_feed_forward1`, `feed_forward1.linear1` [1024, 256] and `linear2` [256, 1024].
- Conv module: `norm_conv`, `conv.pointwise_conv1` [512, 256, 1], `conv.depthwise_conv` [256, 1, 9], `conv.batch_norm` (with running stats), `conv.pointwise_conv2` [256, 256, 1].
- Self-attention: `norm_self_att`, then `self_attn.linear_q`, `linear_k`, `linear_v` and `linear_out` [256, 256] with biases, `linear_pos` [256, 256] with no bias, and `pos_bias_u` and `pos_bias_v` [4, 64].
- Macaron FFN 2: `norm_feed_forward2` and `feed_forward2`.
- Output: `norm_out`.

The positional encoding is not stored and must be computed.

The `encoder.pre_encode` keys (`dw_striding`):
- `conv.0` [256, 1, 3, 3];
- `conv.2` [256, 1, 3, 3], depthwise;
- `conv.3` [256, 256, 1, 1];
- `conv.5` [256, 1, 3, 3], depthwise;
- `conv.6` [256, 256, 1, 1];
- `out` [256, 2560], where 2560 = 256 channels × 10 frequency bins (80 / 8).

Indices 1 and 4 hold no parameters (activations).

### Config facts (from `model_config.json`)

- **Model:**
  - `target`: `nemo.collections.asr.models.hybrid_rnnt_ctc_bpe_models.EncDecHybridRNNTCTCBPEModel`;
  - `nemo_version` field: `1.13.0rc0`, as written in the YAML;
  - `sample_rate`: 16000.
- **Preprocessor** (`AudioToMelSpectrogramPreprocessor`):
  - `features` 80, `window_size` 0.025 (400 samples), `window_stride` 0.01 (160 samples), `window` "hann", `n_fft` 512;
  - `normalize` "per_feature", `dither` 1e-05, `frame_splicing` 1, `pad_to` 0.
  - The stored `featurizer.window` equals `torch.hann_window(400, periodic=False)`, with max |Δ| 6e-8.
  - The stored `featurizer.fb` is [1, 80, 257]: 80 mel filters over 257 rFFT bins.
- **Encoder** (`ConformerEncoder`):
  - `feat_in` **80**, `n_layers` 16, `d_model` 256, `n_heads` 4, `ff_expansion_factor` 4, `conv_kernel_size` 9, `conv_norm_type` batch_norm;
  - `subsampling` "dw_striding", `subsampling_factor` **8**, `subsampling_conv_channels` 256, `causal_downsampling` false;
  - `self_attention_model` "rel_pos", `untie_biases` true, `xscaling` true, `pos_emb_max_len` 5000, `att_context_size` [-1, -1] (full context);
  - `reduction` null.
- **CTC head** (`aux_ctc.decoder`, `ConvASRDecoder`):
  - `feat_in` 256 and `num_classes` 2048, so the weight has **2,049 outputs**;
  - `vocabulary` (2048 entries) equals the top-level `labels`, and it equals the SentencePiece piece order in `tokenizer/tokenizer.vocab`, id by id;
  - `ctc_loss_weight` 0.3.
- **Blank index:** **2048, the last output** `[ASSUMPTION: NeMo convention; the config only implies it, since 2049 outputs = 2048 vocabulary entries + 1]`. The loader check (decision 6) confirms it: the greedy decode must reproduce `eval/tvspeech.ctc_greedy.jsonl`.
- **TDT:**
  - `joint.num_classes` 2048, `num_extra_outputs` 5, durations [0, 1, 2, 3, 4];
  - `decoder.vocab_size` 2048, `pred_hidden` 640.
- **Vocabulary spot checks** (`labels`):
  - `▁` is id 1880;
  - Arabic digits `0`–`9` are ids 2033–2042;
  - no Thai digits;
  - ids 0–2 are `<unk>`, `<s>`, `</s>`.
- **Tokenizer config:** `type` "bpe", with `model_path`, `vocab_path` and `spe_tokenizer_vocab` given as `nemo:` references to the three archive members above.
- **Training data:** `train_ds` lists 705 remote shard manifests from the author's machine. These are not used and are recorded as is in `model_config.json`.
