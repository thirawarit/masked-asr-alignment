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
