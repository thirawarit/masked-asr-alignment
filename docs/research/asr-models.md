# ASR Model Scouting: Thai number-span scoring with forced alignment

- Version: v3
- Date: 2026-11-20 (v1); updated 2026-11-25 (v2); updated 2026-12-09 (v3)
- Author: asr-model-scout (Stage 1a, SCOUTING; §7 added in Stage 5, EXPERIMENT; §8 added in SCOUTING, model choice revisited)
- Status: proposal for Gate 1. Nothing was downloaded or run. Every fact below comes from the linked model card, repository file, or paper as read on 2026-11-20. Unconfirmed items are marked `[UNVERIFIED]`. Inferences are marked `[ASSUMPTION]`. §8 was read on 2026-12-09.
- Changes:
  - v3 (2026-12-09): added §8, "Re-scouting `typhoon-ai/typhoon-asr-edge`", after the user asked to change the model. Sections 1-7 are unchanged.
  - v2 (2026-11-25): added §7, "Training-overlap check (0004 decision 4)". Sections 1-6 are unchanged.
  - v1 (2026-11-20): first version.

## 1. What the model has to do

From `user_files/requirements.md`: align the **full sentence** twice, once with the digit-by-digit reading (e.g. "สองศูนย์") and once with the cardinal reading (e.g. "ยี่สิบ"). Then get the time interval and frame indices of each number group, mask the loss to the number words and their units, normalize by span length, compare the two candidates, and cross-check with the full-sentence loss.

So the model must provide:
1. Frame-level log-probabilities over Thai output units, usable by `torchaudio.functional.forced_align` (which gives frame indices directly).
2. Output units that can spell both readings: Thai consonants, vowels, tone marks (่ ้ ๊ ๋), and ์. ๆ is either in the vocabulary or must be expanded before alignment.
3. An open license (no commercial-only or closed models), runnable on Apple Silicon (MPS or CPU) with no CUDA and no `trust_remote_code`.

## 2. Comparison table

| # | Model (Hub id @ revision read) | License: code / weights | Architecture | Forced-align fit | Thai output units; digits, ๆ, tone marks | Size; weight file | Format | Reported Thai quality |
|---|---|---|---|---|---|---|---|---|
| A | `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a6988bc2f5fad6435632efba487e79e986c` + encoder `typhoon-ai/typhoon-whisper-medium` @ `945a87c38a2a6390e43dbca1d09c060fd4c00bc2` (pinned in head `config.json`) | Head: Apache-2.0. Encoder: MIT. The repos ship no separate code license; the reference script lives inside the Apache-2.0 head repo | Frozen Whisper-medium encoder (50 Hz) + 29M-param 4-layer Transformer **character-CTC** head | **Native.** Per-frame log-softmax; the reference script calls `torchaudio.functional.forced_align` with blank=0 | 80 characters. Tone marks: yes. Arabic 0-9: yes (ids 7-16). Thai digits ๐-๙: no. ๆ: **no** (expand first). Space token: id 2 | Head 29M (117 MB). Encoder repo 0.8B params total (3.06 GB, F32). Only the encoder is used | `.safetensors` (both) | Greedy CER 6.86% on gigaspeech2-typhoon bench (head). Encoder-decoder: CER 4.78% gs2_bench, 7.50% TVSpeech. Alignment: onset p50 20 ms, >100 ms errors 0.09% (thai-aligner-bench-dev) |
| B | `airesearch/wav2vec2-large-xlsr-53-th` @ `3155938c549b23eee16b1d4b55dcb161b7fe4bcf` | Code (GitHub `vistec-AI/wav2vec2-large-xlsr-53-th`): Apache-2.0. Weights: **CC-BY-SA-4.0** (share-alike) | wav2vec2 XLSR-53 large, `Wav2Vec2ForCTC`, 24 layers, hidden 1024 | **Native** (standard HF CTC) | 70-entry character vocab. Tone marks: yes. Arabic digits: **no**. Thai digits: no. ๆ: **no**. Word delimiter `|` (id 42), `[UNK]` 68, `[PAD]` 69 (= blank) | ~315M params `[ASSUMPTION: 1.26 GB / 4 bytes]`; `pytorch_model.bin` 1.26 GB | **Pickle only on `main`.** Safetensors exists only as unmerged bot PR `refs/pr/1` | CER 2.81 / WER 13.63 (newmm), 8.15 (deepcut) on CV7 `test-unique`, no LM. The card also lists CV7 "test" WER 0.95 / CER 0.16, unexplained, see §3.B |
| C | `facebook/mms-1b-all` @ `3d33597edbdaaba14a8e858e2c8caa76e3cec0cd` + `adapter.tha.safetensors` | Weights: **CC-BY-NC-4.0** (non-commercial). Code: Transformers (Apache-2.0) | wav2vec2 1B + per-language adapters, `Wav2Vec2ForCTC` + `load_adapter("tha")` | **Native** (standard HF CTC) | `tha` vocab ~133 entries: Thai chars, tone marks, ๆ (yes), Arabic 0-9 (yes), Latin a-z, punctuation. Thai digits: no. `|` delimiter present | 1B params; `model.safetensors` 3.86 GB + `adapter.tha.safetensors` 9.32 MB | `.safetensors` | Not reported for Thai on the card (the card shows only English leaderboard numbers). Per-language FLEURS results are in the paper's appendix `[UNVERIFIED: not read]` |
| D | `typhoon-ai/typhoon-whisper-medium` @ `945a87c...` (seq2seq use). Alternatives: `biodatlab/whisper-th-large-v3-combined` @ `ba7197f618400e41b4826c18b2f48e0bc45ed3ca`; `nectec/Pathumma-whisper-th-large-v3` (revision not shown) | MIT / Apache-2.0 / Apache-2.0 | Whisper encoder-decoder (seq2seq) | **No frame log-probs.** Span loss = teacher-forced token cross-entropy; times only via cross-attention DTW | Byte-level BPE (Whisper tokenizer): any UTF-8 is representable, including digits, ๆ, and tone marks. Thai characters often split across or merge within tokens | Medium 0.8B (3.06 GB F32). biodatlab large-v3: 3.22 GB safetensors (F16; Hub shows "2B" params). Pathumma: BF16 safetensors, size not read | `.safetensors` | Typhoon Whisper Medium: CER 4.78% gs2_bench, 7.50% TVSpeech. Typhoon paper Table 6: Pathumma large-v3 CER 10.36 TVSpeech / 5.84 GS2 / 6.29 FLEURS; "Biodatlab Whisper Large" 18.96 / 13.22 / 16.50 |
| E | `facebook/omniASR-CTC-1B` @ `8c22e3ffdaa4aab6431b128b84b991a7d9c2515c` | Code and weights: Apache-2.0 | wav2vec2-style encoder + CTC head (fairseq2) | CTC, so frame-level in principle, but the public API documents only `transcribe()`. Getting emissions means using fairseq2 internals `[UNVERIFIED]` | SentencePiece tokenizer (`omniASR_tokenizer.model`), so likely **subword, not character** CTC units `[ASSUMPTION]`. `tha_Thai` is listed in `lang_ids.py` | 975M params; `omniASR-CTC-1B.pt` 3.9 GB | **Pickle `.pt` only** | No Thai number on the card. Per-language CER is in a CSV linked from GitHub `[UNVERIFIED: not read]` |

Hardware memory estimates (fp32, single clip ≤30 s, inference only). These are all `[ASSUMPTION]` derived from weight-file sizes and must be confirmed in the smoke test:
- A: the reference loader builds the full `WhisperModel` (~3.1 GB), then keeps `.encoder`. After the decoder is freed, about 1.2–1.5 GB resident. Plan for **~4 GB peak** during load.
- B: ~1.3 GB weights, **~2–3 GB peak**.
- C: ~3.9 GB weights, **~5–6 GB peak**.
- D: medium ~3.1 GB fp32 (~1.6 GB bf16/fp16), **~4–5 GB peak**. large-v3 ~3.2 GB fp16, **~6–8 GB peak** at fp32.
- E: ~3.9 GB weights, **~5–6 GB peak**.

`torchaudio.functional.forced_align` is CPU/CUDA only as far as I know `[UNVERIFIED]`. Plan to compute emissions on MPS, then move log-probs to CPU for alignment. They are small (T x V).

## 3. Candidates

### A. Typhoon Whisper-Medium encoder + char-CTC head (CTC, alignment-specific)
Sources: [head card](https://huggingface.co/typhoon-ai/typhoon-whisper-medium-ctc), [head files](https://huggingface.co/typhoon-ai/typhoon-whisper-medium-ctc/tree/main), [ctc_vocab.json](https://huggingface.co/typhoon-ai/typhoon-whisper-medium-ctc/raw/main/ctc_vocab.json), [standalone_align.py](https://huggingface.co/typhoon-ai/typhoon-whisper-medium-ctc/raw/main/standalone_align.py), [encoder card](https://huggingface.co/typhoon-ai/typhoon-whisper-medium), [encoder commits](https://huggingface.co/typhoon-ai/typhoon-whisper-medium/commits/main), [Typhoon ASR paper arXiv:2601.13044](https://arxiv.org/abs/2601.13044).

- **What it is:** a 29M-parameter character-CTC head (input 1024, 4 layers, d=768, 12 heads, FFN 3072) trained for 2 epochs on 1,000 h of GigaSpeech2-th, on top of the frozen encoder of `typhoon-whisper-medium` (a full fine-tune of `openai/whisper-medium` on about 10,846 h of Thai, over 95% GigaSpeech2-th). The card states its intended use is forced alignment of a given text to word and character timestamps.
- **Forced-alignment fit:** the best fit of the five. The reference script does Whisper feature extraction → `WhisperModel(...).encoder` → trims to `(mel_len-1)//2+1` frames (unpadded length) → head → `log_softmax` → `torchaudio.functional.forced_align(blank=0)`. The frame step is 20 ms. Characters outside the vocabulary are **silently dropped**, so our text normalizer must expand ๆ and must never pass digits.
- **Units:** 80 characters. Tone marks are present. ๆ is absent. Arabic 0-9 are present, which means some digits survived in the training transcripts. Both "ยี่สิบ" and "สองศูนย์" use only Thai letters and tone marks, so both readings can be spelled.
- **Limits:** the script **asserts audio ≤ 30 s** (Whisper window), so longer clips need chunking. The encoder was trained on padded 30 s windows. The card lists no MPS path: the script uses bf16 on CUDA and fp32 on CPU, so we would set `device="mps"` ourselves.
- **Licenses:** head Apache-2.0, encoder MIT. No extra terms appear on either card. (The separate `scb10x/typhoon-asr-realtime` *does* add "OpenTyphoon Terms", but it is not this model.)
- **Formats:** `head.safetensors` and encoder `model.safetensors`. No `trust_remote_code`. The repo does contain a `.py` script. `[ASSUMPTION]` We should re-implement the ~40-line head from its state dict rather than execute the downloaded script, in keeping with the no-remote-code rule.
- **Quality:** greedy CER 6.86% (gigaspeech2-typhoon bench). Alignment: 2.0 ms solo jitter, onset p50 20 ms vs frame-exact TTS ground truth (−15 ms constant bias), >100 ms errors 0.09% vs "XLSR" 0.20% on thai-aligner-bench-dev. All self-reported. The card does not say which XLSR/MMS checkpoints it compared against.
- **Number handling in training data:** the Typhoon paper (§2.2, Table 1) says transcripts were normalized with **context-dependent number verbalization**: "10150" read digit-by-digit, "เบอร์ 04" → "ศูนย์ สี่", times read as cardinals. ๆ is expanded to repeat only the preceding word. This is evidence that the acoustic model saw both reading styles as spelled-out Thai. It is exactly the contrast we need. `[ASSUMPTION]` the same pipeline was used for the head's 1 kh GigaSpeech2 subset; the digits in its vocabulary suggest normalization was not complete.
- **Risks:** a new, lightly used release (3,916 downloads last month). Benchmarks are the authors' own. The pinned encoder revision `945a87c` differs from `main` (`bc70ae0`), but the commits after it touch only the README.

### B. VISTEC/AIResearch wav2vec2-large-XLSR-53-th (CTC, community standard)
Sources: [card](https://huggingface.co/airesearch/wav2vec2-large-xlsr-53-th), [files](https://huggingface.co/airesearch/wav2vec2-large-xlsr-53-th/tree/main), [vocab.json](https://huggingface.co/airesearch/wav2vec2-large-xlsr-53-th/raw/main/vocab.json), [config.json](https://huggingface.co/airesearch/wav2vec2-large-xlsr-53-th/raw/main/config.json), [discussions](https://huggingface.co/airesearch/wav2vec2-large-xlsr-53-th/discussions), [GitHub](https://github.com/vistec-AI/wav2vec2-large-xlsr-53-th), base [facebook/wav2vec2-large-xlsr-53](https://huggingface.co/facebook/wav2vec2-large-xlsr-53) (Apache-2.0).

- **What it is:** XLSR-53 fine-tuned on Thai Common Voice 7.0 (133 validated hours). Labels were pre-tokenized with `pythainlp.tokenize.word_tokenize`, so `|` marks word boundaries.
- **Forced-alignment fit:** native `Wav2Vec2ForCTC`, 20 ms frames, no length cap besides memory. Blank = `[PAD]` id 69 `[ASSUMPTION: HF wav2vec2 convention, pad_token_id=69 in config]`.
- **Units:** 70 entries: Thai letters, all four tone marks, ์, `|`. **No digits and no ๆ**, so ๆ must be expanded. Best practice is to insert `|` between words with pythainlp `newmm` so the text matches the training format.
- **License:** weights **CC-BY-SA-4.0**. Commercial use is allowed. Attribution is required, and adaptations of the weights (e.g. a fine-tune) must be shared under the same license. `[ASSUMPTION]` Using it to compute scores does not create an adaptation. Code is Apache-2.0.
- **Formats:** `main` has **pickle-only `pytorch_model.bin`** plus trainer pickles (`rng_state.pth`, `scaler.pt`, `training_args.bin`). A safetensors conversion exists only as SFconvertbot PR #1, open and unmerged since 2022, loadable with `revision="refs/pr/1"` `[UNVERIFIED: file size not read]`.
- **Quality:** CV7 `test-unique`, no LM: WER 13.63 (PyThaiNLP newmm) / 8.15 (deepcut), CER 2.81. The card also lists a CV7 "test" row with WER 0.95 / CER 0.16 that it does not explain and that does not match the GitHub table. Treat it as unreliable.
- **Risks:** read-speech-only training data (Common Voice), so expect weaker robustness on spontaneous speech `[ASSUMPTION]`. Old checkpoint (`transformers_version` 4.9.1 in config); loading in transformers 5.x is expected to work but is `[UNVERIFIED]`.

### C. Meta MMS-1B-all with the Thai adapter (CTC, multilingual)
Sources: [card](https://huggingface.co/facebook/mms-1b-all), [model.safetensors](https://huggingface.co/facebook/mms-1b-all/blob/main/model.safetensors), [adapter.tha.safetensors](https://huggingface.co/facebook/mms-1b-all/blob/main/adapter.tha.safetensors), [vocab.json (tha entry)](https://huggingface.co/facebook/mms-1b-all/raw/main/vocab.json), [paper arXiv:2305.13516](https://arxiv.org/abs/2305.13516).

- **What it is:** a 1B wav2vec2 model fine-tuned on 1,162 languages with small per-language adapters. Thai is selected with `processor.tokenizer.set_target_lang("tha")` and `model.load_adapter("tha")` (requires transformers ≥ 4.30). Whether these still behave the same in transformers 5.23 is `[UNVERIFIED]`.
- **Forced-alignment fit:** native CTC, 20 ms frames.
- **Units:** the `tha` vocab has Thai letters, tone marks, ๆ (U+0E46), Arabic 0-9, Latin a-z, `|`, and punctuation (~133 entries; the exact id mapping read back with one inconsistency, `|` and า both showing id 4, `[UNVERIFIED]`). The richest coverage of the five, but the Latin and digit symbols suggest noisier training labels.
- **License: CC-BY-NC-4.0, flagged.** It forbids use "primarily intended for or directed toward commercial advantage or monetary compensation" and requires attribution. This research project may fit, but anything built on its scores (e.g. a product's number normalizer) would not.
- **Formats:** `.safetensors` for both base (3.86 GB, SHA256 `0f1d95ce…da98`) and Thai adapter (9.32 MB, SHA256 `526b2485…facc`).
- **Quality:** no Thai WER/CER on the card. The Typhoon CTC card reports MMS (unspecified checkpoint) as worst of four aligners on its pause-correlation metric (r = 0.752 vs 0.979).
- **Risks:** the largest CTC download, the weakest reported Thai alignment evidence, and an NC license.

### D. Whisper-style seq2seq (Typhoon Whisper Medium; alternatives biodatlab large-v3, Pathumma large-v3)
Sources: [typhoon-whisper-medium](https://huggingface.co/typhoon-ai/typhoon-whisper-medium) and [README](https://huggingface.co/typhoon-ai/typhoon-whisper-medium/raw/main/README.md), [biodatlab/whisper-th-large-v3-combined](https://huggingface.co/biodatlab/whisper-th-large-v3-combined) and [files](https://huggingface.co/biodatlab/whisper-th-large-v3-combined/tree/main), [nectec/Pathumma-whisper-th-large-v3](https://huggingface.co/nectec/Pathumma-whisper-th-large-v3), [Typhoon paper HTML, Table 6](https://arxiv.org/html/2601.13044v1).

- **Licenses:** Typhoon Whisper Medium MIT (inherited from OpenAI Whisper). biodatlab Apache-2.0. Pathumma Apache-2.0. All `.safetensors`, standard `WhisperForConditionalGeneration`, no remote code.
- **Card inconsistency:** biodatlab's card text says base `openai/whisper-medium` but links and model tree say `whisper-large-v3`. It reports WER 6.59 (CV13 test, deepcut), no CER. Pathumma's card reports no metrics or training data. Its numbers above come from the Typhoon paper's Table 6. Which biodatlab checkpoint that table's "Biodatlab Whisper Large" row refers to is `[UNVERIFIED]`.
- **How a span loss would be computed:** teacher forcing. Run the encoder once per clip, then the decoder once per candidate transcript (`<|startoftranscript|><|th|><|transcribe|><|notimestamps|>` + tokens). Take per-token cross-entropy, mask to the tokens that cover the number span, and normalize by the span's token count, or better by its character count.
- **Costs and problems compared with CTC:**
  1. **No frame indices.** The requirement to "find time intervals and frame indices for each digit group" cannot be met directly. Times would need cross-attention DTW (Whisper word-timestamp method). That depends on `alignment_heads` in `generation_config.json`, which fine-tuned checkpoints usually inherit from the base model and which may no longer be accurate after fine-tuning `[ASSUMPTION]`.
  2. **Token boundaries do not match span boundaries.** Byte-level BPE can merge a number word with neighbouring Thai text or split one Thai character across tokens. The span mask has to be built from character offsets, and partially overlapping tokens make the masked loss ambiguous.
  3. **Language-model prior mixes into the score.** The decoder is a conditional LM. Its preference for "สองศูนย์" vs "ยี่สิบ" in context (e.g. after "เบอร์") is part of the cross-entropy. That is not purely acoustic evidence and biases the comparison toward the training data's normalization conventions. CTC character posteriors carry far less LM context (A's head has 4 layers of context; B and C have only acoustic-encoder context).
  4. **Unequal length normalization.** "สองศูนย์" and "ยี่สิบ" tokenize to different, arbitrary token counts, so per-token normalization is not comparable across candidates.
  5. **Compute:** similar to CTC (1 encoder pass + 2 short decoder passes per clip), so cost is not the issue. The 30 s window limit applies to all Whisper models.
- **Recommended role:** a **secondary cross-check** only. The Typhoon Whisper Medium decoder shares the encoder already downloaded for A, so teacher-forced CE comes at no extra download. It gives an independent "does the full sentence read better with reading X" signal for the sentence-level cross-check.

### E. Meta Omnilingual ASR CTC-1B (CTC, multilingual, Apache-2.0)
Sources: [card](https://huggingface.co/facebook/omniASR-CTC-1B), [files](https://huggingface.co/facebook/omniASR-CTC-1B/tree/main), [GitHub](https://github.com/facebookresearch/omnilingual-asr), [lang_ids.py](https://raw.githubusercontent.com/facebookresearch/omnilingual-asr/main/src/omnilingual_asr/models/wav2vec2_llama/lang_ids.py), [fairseq2 on PyPI](https://pypi.org/project/fairseq2/).

- **Pros:** Apache-2.0 for code and weights. 975M-param CTC. `tha_Thai` supported.
- **Blockers for this project:**
  - Weights are a pickle `.pt` (3.9 GB), and the Hub flags pickle imports.
  - It needs `fairseq2`, whose PyPI classifiers stop at Python 3.12, while the project runs **3.13**. macOS arm64 support is `[UNVERIFIED]`.
  - The documented API is `transcribe()` only. Emissions require internals.
  - Inputs are capped at 40 s.
  - The SentencePiece tokenizer suggests subword CTC units `[ASSUMPTION]`. These would make span boundaries coarse, the same problem as D.2.
- Listed for completeness. Not recommended.

### Considered and not shortlisted
- `scb10x/typhoon-asr-realtime`: CC-BY-4.0 **plus OpenTyphoon Terms and Conditions**, NeMo FastConformer-**Transducer** (114M). It is RNNT, so it gives no plain CTC emissions for `forced_align`, and it needs NeMo. Not read further.
- `typhoon-ai/typhoon-whisper-large-v3` / `-turbo` (MIT): stronger seq2seq (Typhoon paper Table 6: large-v3 CER 6.32 TVSpeech / 4.69 GS2), but they have the same seq2seq limits as D and a larger download. Possible upgrades for the cross-check only.

## 4. Recommendation

**Recommended: A, `typhoon-ai/typhoon-whisper-medium-ctc` (char-CTC head, Apache-2.0) on the frozen `typhoon-ai/typhoon-whisper-medium` encoder (MIT) pinned at `945a87c`.**

Why:
- It is the only candidate built and evaluated specifically for Thai forced alignment.
- It produces 50 Hz character log-probabilities that plug straight into `torchaudio.functional.forced_align`.
- Its character units let the span mask sit exactly on the number words.
- Its weights are permissive and in safetensors.
- Its encoder was trained on transcripts with context-dependent number verbalization, so it heard both the digit-by-digit and the cardinal style.
- The same encoder download also enables the teacher-forced Whisper cross-check (D) at no extra cost.

Trade-offs:
- **30 s per-clip limit.** Longer clips must be chunked, and a number span must not cross a chunk boundary.
- **New, self-benchmarked release** with low adoption. Its alignment claims must be confirmed in the Gate 1 smoke test.
- **Unused weights in the download.** The full 3.06 GB encoder-decoder file is downloaded even though only the encoder is used for CTC.
- **Normalizer duties.** ๆ and digits are not in the vocabulary and are silently dropped, so our normalizer must expand ๆ and verbalize every digit before alignment. This is required by the method anyway.
- **No MPS path in the reference code**, and the downloaded script should be re-implemented rather than executed.

**Fallback: B, `airesearch/wav2vec2-large-xlsr-53-th`.** It is the smallest download (1.26 GB), has no length cap, and is a widely used standard Thai CTC model, which makes it a good second aligner for checking agreement. The costs are CC-BY-SA-4.0 share-alike, pickle-only weights on `main` (safetensors only in unmerged `refs/pr/1`), and read-speech-only training data.

**Avoid as the primary scorer:**
- C, for its NC license, size, and weak reported alignment.
- D, because it has no frame indices and its LM prior contaminates the score.
- E, because of its Python 3.13 and pickle blockers.

### Download size of the recommendation
Pin `typhoon-ai/typhoon-whisper-medium@945a87c38a2a6390e43dbca1d09c060fd4c00bc2` and `typhoon-ai/typhoon-whisper-medium-ctc@da0a5a6988bc2f5fad6435632efba487e79e986c`.

| File | Size |
|---|---|
| encoder repo `model.safetensors` | 3.06 GB |
| `config.json` + `preprocessor_config.json` | < 3 kB |
| tokenizer files (only needed for the D cross-check) | ~5.6 MB |
| head `head.safetensors` | 117 MB |
| head `config.json` + `ctc_vocab.json` | ~1.6 kB |
| **Total** | **≈ 3.18 GB** |

Skip the encoder repo's `adapter/` LoRA folder (contextual biasing; not needed; size not read). Adding fallback B costs another 1.26 GB.

## 5. Notes for alignment-engineer (after Gate 1)
- Unicode-normalize Thai text before lookup (e.g. ำ vs ํ+า, tone-mark/vowel order) so no character falls out of the vocabulary and gets silently dropped.
- Expand ๆ to repeat only the preceding word (Typhoon convention). Verbalize all digits. Check that the character count after vocabulary filtering equals the count before.
- Keep spaces as id 2 (A) or `|` (B) consistent with each model's training format. Exclude blank and space frames from the span mask, or count them consistently for both candidates.
- Normalize span scores per aligned frame (requirement) and also report per character, because the two candidates differ in both frame and character counts.

## 6. Open questions for research-lead (most important first)
1. Is a 30 s per-clip limit acceptable for the target data, or will data-curator's clips often be longer (which favours B as primary)?
2. Will any result or derived artifact ever be used commercially? This decides whether C (CC-BY-NC) is acceptable and whether B's share-alike terms matter.
3. Approve loading B from the unmerged bot safetensors PR (`refs/pr/1`), or is pickle `pytorch_model.bin` acceptable under a weights-only loader?
4. Should the Gate 1 smoke test include the second aligner (B) for agreement checking, adding 1.26 GB, or A only?
5. How much RAM does the Mac have (for `external_files/hardware.md`)? A needs ~4 GB peak, C/E ~5–6 GB.

## 7. Training-overlap check (0004 decision 4)

- Date: 2026-11-25. Added in v2.
- Author: asr-model-scout (Stage 5, EXPERIMENT), for decision 4 of `docs/decisions/0004-tvspeech-calibration-and-group-ci.md`.
- Question: was the TVSpeech **test** split (`typhoon-ai/TVSpeech` @ `b5cca17`) part of the training or validation data of `typhoon-ai/typhoon-whisper-medium` @ `945a87c` (encoder and decoder) or `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a6` (CTC head)? Is there overlap through shared sources, such as the same YouTube channels or videos?
- Method: read-only. I read the model and dataset cards at the pinned revisions, the dataset commit history, the Typhoon ASR Real-time paper (arXiv:2601.13044v1), the GigaSpeech2 card, paper and GitHub README, and the `typhoon-whisper-large-v3` card. I read TVSpeech clip ids and paths through the Hub dataset-viewer API (`datasets-server` `first-rows` / `rows`). That API returns metadata only; no audio was fetched. I found no Typhoon blog post about these models or TVSpeech; `opentyphoon.ai/blog` rendered no post list. Nothing was downloaded or run, and no login was used.
- Labels used in this section:
  - **V**: verified, with the URL and a quote. Quotes are exact fragments.
  - **NS**: not stated in any source I read.
  - `[ASSUMPTION]`: my inference.

### 7.1 Verdict: unknown (not confirmed, not ruled out)

- **Same clips in training: claimed absent by the model authors, but they publish no method.** The encoder-decoder card has a "Benchmark overlap" limitation that ends with "TVSpeech is 100 % clean." (V, row 8). It is the only direct statement in any source. It is self-reported, and the card does not say what was compared (transcripts, audio, ids) or against which data. It covers the encoder and decoder. The CTC head card says nothing about TVSpeech (NS, row 12).
- **Shared sources (same channel or same videos): unknown.**
  - Every TVSpeech clip I could read sits in a folder named `thaipublica-cc` (V, row 4). That points to one Creative Commons YouTube news channel `[ASSUMPTION]`.
  - Over 95 % of the encoder's training data is GigaSpeech2-th (V, row 5). GigaSpeech2 was built by crawling Creative Commons YouTube channels, and its categories include "News" (V, row 14).
  - No source I read lists GigaSpeech2's channels or videos, or says that TVSpeech videos or channels were excluded from training (NS, rows 14, 16, 17).
  - The remaining training data, "Internal Curated Media", is "sourced from publicly available content" with no channel list (V/NS, row 7).
  - So the same channel, or even the same videos, may be in training. Nothing I read confirms or excludes this.
- **Validation:** no source names a validation or dev set for either model, and none says TVSpeech was used for checkpoint selection or tuning (NS, rows 10, 11).

### 7.2 Evidence

| # | Claim | Status | Source and quote |
|---|---|---|---|
| 1 | TVSpeech is test-only, 570 utterances, meant for evaluation | V | [TVSpeech README @ b5cca17](https://huggingface.co/datasets/typhoon-ai/TVSpeech/raw/b5cca17/README.md): "Test-only dataset"; "Contains only 570 samples intended for evaluation, not for training"; "The dataset contains a single `test` split" |
| 2 | The public repo never published a train or validation split | V | [commits](https://huggingface.co/datasets/typhoon-ai/TVSpeech/commits/main): `ca85217` "initial commit" ([tree](https://huggingface.co/datasets/typhoon-ai/TVSpeech/tree/ca85217): only `.gitattributes`). [`04463f0`](https://huggingface.co/datasets/typhoon-ai/TVSpeech/commit/04463f0) "Restructure dataset to have only 'test' split for benchmark purposes" adds only `README.md` and `data/test-00000-of-00001.parquet`. `b5cca17` "Update README.md" is the latest commit. "Restructure" may refer to an earlier private layout with more splits `[ASSUMPTION]`; nothing public shows one |
| 3 | TVSpeech comes from CC-BY public-media YouTube channels; the channels are not named | V / NS | [Typhoon paper §4.1.2](https://arxiv.org/html/2601.13044v1): "curated from diverse public media channels on YouTube under the Creative Commons Attribution (CC-BY) license". The card says the same ("curated from diverse public media channels on YouTube"). Channel names: NS |
| 4 | All readable TVSpeech clips sit in one `thaipublica-cc` folder; 18 distinct video ids seen | V (partial) | [datasets-server rows](https://datasets-server.huggingface.co/rows?dataset=typhoon-ai/TVSpeech&config=default&split=test&offset=0&length=100), e.g. path "/data/workspace/…/datasets/thaipublica-cc/5c6hg2Vn43M_24416_53728.wav". I read 541 of 570 rows (pages were truncated) and every one has this folder. Video ids seen: 5c6hg2Vn43M, NR0mnK1gqf0, 4OjNzVsrxBI, NpKmGZ0nZWg, NDR985mXdBY, uD0Ty4bi6Wc, 3M_kJC8zJZg, pE1Dza6ezMU, 7L7yCgjYAR4, 8XnJYCa-h_A, _uoazRjhG_I, oA-wn9qgZgI, CXgxgukBasE, ljiUBQvxF_g, 4ckwvRKN2F8, fBBH87Lb8OI, h6-si4q7gA4, 5nc1cE0oRQM. Reading the folder name as "ThaiPublica's CC-licensed YouTube channel" is `[ASSUMPTION]`. 0004 counts 16 videos for the 463 main spans; the two counts measure different things (spans vs clips) and are consistent `[ASSUMPTION]` |
| 5 | Encoder-decoder: about 10,846 h of Thai, over 95 % GigaSpeech2-th | V | [typhoon-whisper-medium README @ 945a87c](https://huggingface.co/typhoon-ai/typhoon-whisper-medium/raw/945a87c38a2a6390e43dbca1d09c060fd4c00bc2/README.md): "Full fine-tune of [`openai/whisper-medium`]… on ~10,846 hours of Thai speech"; "**Domain**: >95 % of the training corpus is GigaSpeech2-th (Thai YouTube)." |
| 6 | The other < 5 % of the medium's data | NS on the card; V for the paper's mixture | The card names no other source; it points to "the [Typhoon ASR Real-time technical report](https://arxiv.org/abs/2601.13044)". Paper §2.3, Table 2 (data for the paper's own model): Gigaspeech2 10,329.5 h, Internal Curated Media 631.0 h, Common Voice 17.0 35.4 h, Internal TTS (Orpheus) 3.2 h. Table 2 sums to about 10,999 h, not 10,846 h, so the medium's mix is probably not exactly Table 2 `[ASSUMPTION]`. The paper never describes a general-Thai Typhoon Whisper Medium (§5.1 has only "Typhoon-Whisper-Medium-Isan") |
| 7 | Source of "Internal Curated Media" | V / NS | Paper §2.3: "Internal Curated Media dataset–sourced from publicly available content but processed internally." Whether it is YouTube, or includes ThaiPublica: NS |
| 8 | The model authors state TVSpeech has no overlap with training data | V (method NS) | Same README, section "Limitations", bullet "Benchmark overlap": "3.0 % of gs2_bench utterances share boilerplate transcripts (sponsor taglines, programme intros) with training data." … "No audio clip is reused — id overlap is 0 — and this affects every system trained on GigaSpeech2-th equally, but read the in-domain number with it in mind. TVSpeech is 100 % clean." What "clean" covers (transcript match, audio, ids, channel) and how it was checked: NS. The transcript and id checks described there do not test for the same channel or the same video `[ASSUMPTION]` |
| 9 | The card treats TVSpeech as out-of-domain | V | Same README, results table: "[TVSpeech](…) (570 utts, out-of-domain robustness) \| **7.50**". The paper does not use the word: §4.1.2 calls it a "Robustness Track" for "“in-the-wild” conditions" |
| 10 | A validation or dev set used to train the encoder-decoder | NS | The card has no training-details section (headings: Results, Usage, Contextual biasing, Limitations). Paper §3.2 describes "a single epoch" for its own model, with no validation split |
| 11 | TVSpeech used for checkpoint selection or tuning of either model | NS | No statement in either card or the paper |
| 12 | CTC head training data | V / NS | [typhoon-whisper-medium-ctc README @ da0a5a6](https://huggingface.co/typhoon-ai/typhoon-whisper-medium-ctc/raw/da0a5a6988bc2f5fad6435632efba487e79e986c/README.md): "Trained on 1,000 h of GigaSpeech2-th." Which subset, any dev set, and any TVSpeech use: NS. TVSpeech and YouTube are not mentioned anywhere on the card. It evaluates on gigaspeech2-typhoon, thai-aligner-bench-dev and C-COST interviews |
| 13 | The CTC head inherits whatever the encoder saw | V (architecture) + `[ASSUMPTION]` | Same README: "Frozen Whisper encoder (50 Hz) → 29M Transformer head". Any overlap in the encoder's 10,846 h therefore also reaches the CTC scores. That the head's 1,000 h is a subset of the encoder's GigaSpeech2-th is `[ASSUMPTION]` |
| 14 | GigaSpeech2: CC-licensed YouTube, crawled by channel, includes news | V | [GigaSpeech2 paper §3.1](https://arxiv.org/html/2406.11546): "videos from YouTube channels based on two key considerations"; "prioritizing mainstream and popular channels…"; "News" is among the listed formats. Ethics statement: "All collected audio is sourced from materials released under a Creative Commons license." Channel or video lists released: NS. The [HF card](https://huggingface.co/datasets/speechcolab/gigaspeech2) lists only `segment_id` and `text` fields, and access is gated |
| 15 | GigaSpeech2's own splits are channel-disjoint | V (not relevant to TVSpeech) | GigaSpeech2 paper §3.1: "partition the data by allocating different YouTube channels to each subset". TVSpeech is not a GigaSpeech2 split, so this does not keep TVSpeech channels out of GigaSpeech2 train |
| 16 | ThaiPublica named in GigaSpeech2 | NS | Not in the paper text, the card or the [GitHub README](https://github.com/SpeechColab/GigaSpeech2) |
| 17 | Typhoon paper deduplicated or decontaminated training data against TVSpeech | NS | The paper describes no deduplication or exclusion of benchmark audio. The only "held-out" set it mentions is the Isan test set (§5.1) |
| 18 | The same organisation built TVSpeech and the models, and number conventions are shared | V | The TVSpeech card cites "Typhoon ASR Real-time: FastConformer-Transducer for Thai Automatic Speech Recognition" (arXiv:2601.13044). Both models are `typhoon-ai` repos, and the medium card points to the same report. Paper §2.2 (read for v1, §3.A above): training transcripts use context-dependent number verbalization |
| 19 | Sibling model card (`typhoon-whisper-large-v3`) | V (evaluation use only) | [card](https://huggingface.co/typhoon-ai/typhoon-whisper-large-v3) lists "TVSpeech (Noisy/In-the-wild)" as an evaluation set and the training data as Gigaspeech2 plus "Proprietary datasets curated by Typhoon Team, SCB 10X." Training use of TVSpeech: NS |

### 7.3 What this means for the decoder's 462/462 on TVSpeech

1. **Seeing the exact clips** is the inflation that 0004's caveat names. The authors say it did not happen (row 8), but their check cannot be reproduced from public sources. Treat it as likely absent but unverified.
2. **Same-channel or same-video exposure** is possible and cannot be measured from public documents (rows 4, 14, 16). If ThaiPublica videos are in GigaSpeech2-th train, the decoder has heard the same speakers and the same recurring phrasing. TVSpeech's digit-read labels are mostly Buddhist-era years and law numbers (0003). Inflation of unknown size is possible `[ASSUMPTION]`.
3. **Shared conventions inflate the score even with zero overlap** `[ASSUMPTION]`. TVSpeech's transcripts and the training transcripts come from the same team with the same number-verbalization rules (row 18). The decoder is a conditional language model trained on 10,846 h of such text (§3.D.3), so its prior already prefers the reading those rules produce. TVSpeech's silver labels follow the same rules, so agreeing with them is partly agreeing with the training normalizer. This is not the same as hearing the speaker.
4. **The CTC versus decoder gap fits point 3 better than points 1 and 2** `[ASSUMPTION]`.
   - The CTC head runs on the same frozen encoder (row 13), so acoustic memorization from overlapping audio would help both scorers.
   - Yet CTC alone scores 441/462 and the decoder 462/462 (0004 Evidence).
   - A gap concentrated in the decoder points more to its language-model prior than to acoustic overlap. This does not rule overlap out.
5. **Suggested caveat for the TVSpeech report** (wording for research-lead):
   - The model authors state TVSpeech is free of training overlap, but publish no method.
   - Same-channel overlap with GigaSpeech2-th cannot be excluded.
   - The decoder was trained on transcripts with the same number conventions as TVSpeech's labels.
   - So read 462/462 as an upper bound, not as an estimate of the decoder's accuracy on other data.
6. **FLEURS:** the paper's Table 2 does not list FLEURS as training data (V, row 6). Whether the medium model's own mix includes it is NS. `typhoon-whisper-large-v3` lists "Google Fleurs (Thai)" as an evaluation set. FLEURS has no silver labels here (0000), so it cannot settle the question by itself.

### 7.4 Open questions (most important first)
1. Should someone check the 18 TVSpeech video ids (row 4) against GigaSpeech2-th train metadata? This needs a Hub login and acceptance of GigaSpeech2's gated terms, plus a metadata download. That is outside this role and needs the user's approval. It is also NS whether GigaSpeech2 segment ids contain YouTube video ids at all.
2. Should the Typhoon authors be asked, for example in a Hub discussion, what "TVSpeech is 100 % clean" was checked against and whether it covers the CTC head's 1,000 h? A public post needs the user's approval.
3. Should the TVSpeech report replace 0004's caveat with the wording in 7.3 point 5? Should decoder-only accuracy on TVSpeech be reported as an upper bound rather than as evidence for 0002 change 1?

## 8. Re-scouting `typhoon-ai/typhoon-asr-edge` (v3, 2026-12-09)

- Date: 2026-12-09. Added in v3.
- Author: asr-model-scout (SCOUTING, model choice revisited), for research-lead.
- Trigger, the user's words verbatim: "I want to change a model to `typhoon-ai/typhoon-asr-edge`."
- Method: read-only. Nothing was downloaded or run, no Space or inference endpoint was called, and no login was used. I read:
  - the Hub model API JSON, the recursive tree API (exact byte sizes, SHA256, scanner status), and the commit list;
  - the model card `README.md`, `training_config.json`, `tokenizer/vocab.txt`, `tokenizer/tokenizer.vocab`, `keyword_boosting/README.md`;
  - the two published CTC-greedy hypothesis files `eval/tvspeech.ctc_greedy.jsonl` and `eval/gs2_bench.ctc_greedy.jsonl` (text only);
  - the paper arXiv:2611.39339v1 (abstract and HTML);
  - the companion GitHub repo `warit-s/typhoon-asr-edge` (README, `inference/requirements.txt`);
  - the NeMo GitHub README, the `nemo-toolkit` PyPI JSON and the NeMo 3.0.0 checkpoint-format docs;
  - the FLEURS paper (arXiv:2205.12446) §2.1, for the split rule.
- Reliability note: byte sizes, hashes, commit ids, dates, gating and scanner results come from the Hub JSON APIs and are exact. Card, paper and vocabulary contents were read through a page-summarizing fetch tool, so short quotes are given where I had them, and the per-character vocabulary checks in §8.3 should be re-checked from the 34 kB `tokenizer.vocab` text file once it is downloaded.
- Labels as in §7: **V** verified, **NS** not stated in any source I read, `[ASSUMPTION]` my inference, `[UNVERIFIED]` could not be checked.

### 8.1 Identity

| Item | Finding | Status |
|---|---|---|
| Repo id | `typhoon-ai/typhoon-asr-edge` exists, public | V ([card](https://huggingface.co/typhoon-ai/typhoon-asr-edge), [API](https://huggingface.co/api/models/typhoon-ai/typhoon-asr-edge): `"private": false`, `"disabled": false`) |
| Commit to pin | **`da33d5b3ddb219e9151baf2b4429dfe50cfdc0f8`**, 2026-12-01 03:56 UTC, "Model card: arXiv link and citation (arXiv:2611.39339)" (latest on `main`) | V ([commits](https://huggingface.co/typhoon-ai/typhoon-asr-edge/commits/main), API `sha`, `lastModified`) |
| Weights last changed | `typhoon_asr_edge.nemo` last changed in `e45f5c9c41abce64dddf15c2073496c282837bd6` (2026-11-19), "typhoon-asr-edge: tokenizer-v2 single-stage model tok2_lr3 (replaces the GS2-trained checkpoint)". SHA256 `5a66e44bf6467c91ca01898cd166c7c57dc1482f5da66026fc87102fd78aa3b9` | V ([tree API](https://huggingface.co/api/models/typhoon-ai/typhoon-asr-edge/tree/main?recursive=true&expand=true)) |
| Release date | Repo created **2026-11-10** (API `createdAt`); the current checkpoint is from **2026-11-19**; paper v1 submitted **2026-11-29** | V |
| Maturity | 11 commits in 3 weeks; the checkpoint was replaced once (a GigaSpeech2-trained one before e45f5c9); 933 downloads (API) | V |
| Weights license | **CC-BY-SA-4.0** (card YAML `license: cc-by-sa-4.0`, card text "Model weights: CC-BY-SA-4.0") | V |
| Code license | **Apache-2.0** (card text; `LICENSE` in [GitHub warit-s/typhoon-asr-edge](https://github.com/warit-s/typhoon-asr-edge)). The paper states no license for weights or code | V |
| Extra terms | None on the card, unlike `scb10x/typhoon-asr-realtime` (OpenTyphoon Terms, §3) | V (none found) |
| Gated | No (API `"gated": false`) | V |
| Commercial or online-only | Neither. Open weights for offline use. There are Hub Spaces (`Warit/typhoon-asr-edge-demo`, `hugging-apps/typhoon-ai-typhoon-asr-edge`) and a separate Rust server (`pongib/typhoon-asr-inference`) with an OpenAI-compatible HTTP endpoint, but that server runs locally and neither is needed. We would call no Space | V |
| Share-alike meaning | Attribution required; adaptations of the weights (e.g. a fine-tune) must be shared under CC-BY-SA-4.0. Scoring with it does not create an adaptation `[ASSUMPTION]`, as for model B in §3.B. Acceptable under 0000 decision 3 ("Share-alike licenses are acceptable") | V / `[ASSUMPTION]` |

### 8.2 Architecture

- **Size:** 33.1M parameters (`training_config.json`: `"parameters_M": 33.1`), **trained from scratch** ("initialization": "random"). It is not a fine-tune of a Typhoon Whisper model. V.
- **Encoder:** FastConformer, 16 layers, d_model 256, 4 heads, **8× subsampling, 80 ms frames**. Input: 16 kHz mono, 80-bin log-mel, 25 ms window, 10 ms hop. V (card, `training_config.json`, paper §3.1).
- **Heads:** a hybrid model. The main head is a **TDT transducer** (token-and-duration transducer, durations 0–4), with an **auxiliary CTC head** (loss weight 0.3). NeMo class `EncDecHybridRNNTCTCBPEModel`. V.
- **No attention decoder.** The only "decoder" is the transducer's prediction network and joint network. The paper describes no attention decoder and no external LM. V (paper). That the prediction network is the usual small label-conditioned NeMo LSTM is `[ASSUMPTION]`; its size was not read.
- **Framework:** NeMo (`library_name: nemo`). The card's usage is `ASRModel.restore_from(<.nemo>)` on CPU, then `transcribe`. The companion repo needs `nemo_toolkit[asr]>=2.5`, `torch>=2.5`, `torchaudio`, `soundfile`, `huggingface_hub` (`inference/requirements.txt`). V.
- **`trust_remote_code`:** not applicable, because this is not a transformers model. NeMo's `restore_from` builds the model from the YAML config inside the archive, so a downloaded file decides which classes are instantiated `[ASSUMPTION: NeMo/Hydra design, not read for this file]`. This comes close to the spirit of the "never run downloaded code" rule, although it is not arbitrary code.
- **File formats:**
  - The weights exist **only** as `typhoon_asr_edge.nemo` (133,335,040 bytes). The repo has **no `.safetensors`** (API `"safetensors": null`). V.
  - A `.nemo` file is "a tar archive that bundles model configurations (YAML), model weights (`.ckpt`), and other artifacts" ([NeMo 3.0.0 docs](https://docs.nvidia.com/nemo/speech/3.0.0/checkpoints/intro.html)). V.
  - The `.ckpt` inside is a PyTorch `torch.save` checkpoint, which is **pickle-based** `[ASSUMPTION: standard for NeMo; the archive was not opened]`.
  - Hub scanners on the `.nemo`: overall "safe"; ProtectAI "safe"; JFrog "safe (does not support code execution on load)"; the pickle-import scanner "unscanned". V. A scanner verdict does not change the project rule.
  - `keyword_boosting/translit_nn.pt` (16,166,878 bytes) is a pickle (JFrog: "safe pickle-based model"). It is not needed. Skip it.
  - **This is a blocker under 0000** (".safetensors only").

### 8.3 Forced-alignment suitability

**Emissions.** Yes. Paper §4: the CTC head "outputs a log-posterior matrix" over **2,049 classes (2,048 BPE pieces + blank)** at every 80 ms frame. V. The documented API exposes only `transcribe`, so getting the matrix needs NeMo internals or our own re-implementation of the encoder and CTC layer `[ASSUMPTION]`. The companion README does not say how to get the posteriors (V, not documented).

**Frame rate.** **12.5 frames per second** (80 ms), against 50 fps (20 ms) for model A. V.

**Vocabulary.**
- SentencePiece BPE, 2,048 pieces, "averaging about three characters per piece" (paper §3.1), trained on the training labels "with the full Thai character set" (paper App. B). V.
- `tokenizer.vocab` starts with `<unk>` (line 1), `<s>`, `</s>`, then merges such as `่า`, `ี่`, `อง`. The word-boundary marker `▁` is a piece of its own and a prefix of many pieces (e.g. `▁ครับ`). V (via the fetch tool).
- Single-character pieces exist for the full Thai set, including ๆ, ำ, ํ (U+0E4D), ฌ, ฯ, ฤ, ฦ, ๅ, ็, ์, ั, ฺ and all four tone marks. V (via the fetch tool; re-check from the file).
- **Arabic digits 0–9: present, as single pieces only.** There are no multi-digit pieces. **Thai digits ๐–๙: absent.** Latin a–z and A–Z are present. V.
- Many number-word pieces exist, e.g. `ยี่สิบ`, `สิบ`, `ศูนย์`, `▁สอง`, `ร้อย`, `พัน`, `หนึ่งร้อย`, `สองพัน`, `ห้าร้อย`, `ห้าสิบ`, `สิบสอง`, `สิบห้า`, `หมื่น`, `แสน`, `ล้าน`. V (via the fetch tool). So "ยี่สิบ" may be one piece while "สองศูนย์" is two or more `[ASSUMPTION]`.
- Blank index: not stated. NeMo's convention puts blank last (id 2048) `[ASSUMPTION]`.

**Digits in the output.**
- The card says numbers are written as Thai words, matching the training labels. V.
- In the two published CTC-greedy files (TVSpeech 570 lines, gs2_bench 1,000 lines), I found **no Arabic digits and no ๆ** in any hypothesis. Repetition is written out with a space ("ต่าง ต่าง"). V (as read through the fetch tool).
- Both reading styles appear:
  - digit by digit: "ในปีหนึ่งเก้าหกศูนย์" (1960), "ปีหกห้า";
  - cardinal: "เดือนเมษายนสองพันห้าร้อยหกสิบเจ็ด", "ราคาแปดพันบาทต่อตัน", "ตอนสิบเอ็ดโมงเช้า".
- So the digit leak that motivated 0002 is probably small with edge `[ASSUMPTION]`; it has to be measured.

**How the training labels wrote numbers: NS. This is the biggest scientific unknown.**
- The labels come from "teacher consensus across Typhoon Whisper Large V3, Typhoon Whisper Turbo, and Qwen3-ASR-1.7B". Utterances where the teachers disagreed were dropped (24.5 % of the source hours). V.
- The paper does not say how agreement was measured, which teacher's text became the label, or how digits in the teacher output were turned into words. NS.
- If a fixed rule verbalized teacher digits in one style, edge would have learned a biased mapping on exactly the digit-vs-cardinal contrast we measure `[ASSUMPTION]`. The digit-by-digit hypotheses above suggest the labels were not uniformly cardinal, but that is not proof `[ASSUMPTION]`.

**Can a full candidate transcript be force-aligned with `torchaudio.functional.forced_align`?** Yes, in principle. Inputs: log-probs `[1, T, 2049]` on CPU, targets = SentencePiece ids of the candidate text, `blank=2048` `[ASSUMPTION]`. The problems:
1. **Coarse frames.** A 0.5 s number span covers about 6 frames instead of about 25. The shared window W of 0001 §5 still works, but the per-frame mean rests on few frames. `forced_align` needs T ≥ number of target tokens plus repeats. A 30 s clip has 375 frames; fast digit-by-digit phone numbers may be tight `[ASSUMPTION]`.
2. **Pieces cross span edges.** BPE can merge a number word with a neighbouring unit or context word. This is the `bpe_cross` problem of 0002 change 4, but it now hits the **main** scorer rather than only the decoder. There are two fixes, each needing a decision:
   - tokenize left context, span and right context separately and join the ids; the segmentation at the seams is then non-canonical, with an unknown effect on the score `[ASSUMPTION]`;
   - or flag and handle such spans as `bpe_cross`.
3. **Spaces matter.** The labels contain spaces, and `▁` changes the pieces. 0001 §3.5 removes all spaces, which would give token sequences the model never saw in training. A new spacing rule is needed (for example, keep the transcript's spaces, or space with pythainlp).
4. **No evidence that the CTC timing is accurate.** The paper evaluates no timestamps and reports no CTC-greedy CER (all reported numbers come from the TDT head). V (paper). Model A's head was built and benchmarked for alignment (§3.A). Hybrid models train the CTC branch only as an auxiliary loss (weight 0.3) `[ASSUMPTION: their emissions may be peaky or shifted]`.

**How a span loss would be computed with the TDT head.** It has no off-the-shelf path:
- **Sentence level:** the TDT loss gives −log P(y | x) over all alignments, which is the counterpart of the full-sentence CTC loss. NeMo has a TDT loss `[ASSUMPTION]`.
- **Span level:**
  1. Find the best path through the T × U lattice with durations 0–4 (a Viterbi search).
  2. Sum the token, blank and duration log-probs whose frames fall in W.
  - torchaudio has nothing for TDT. Its `rnnt_loss` covers plain RNN-T only, and whether it is still in the torchaudio we use is `[UNVERIFIED]`.
  - This needs a custom aligner and its own tests.
- **Prior:** the prediction network is conditioned on the previous labels, so it carries a language-model prior, as the Whisper decoder does, though a smaller one `[ASSUMPTION]`.
- **Compute:** small. The joint network runs over T × U × 2049 per candidate on a 33M model.

### 8.4 Practical facts

**Download size**, from the tree API at `da33d5b`:

| File | Bytes | Needed? |
|---|---|---|
| `typhoon_asr_edge.nemo` | 133,335,040 | Yes (weights, config and tokenizer inside `[ASSUMPTION]`) |
| `tokenizer/tokenizer.model` | 39,812 | Yes (plain SentencePiece; cross-check against the copy in the archive) |
| `tokenizer/tokenizer.vocab` | 34,170 | Yes (text) |
| `tokenizer/vocab.txt` | 23,004 | Yes (text) |
| `training_config.json` | 947 | Yes (text) |
| `README.md`, `.gitattributes` | 8,645 + 1,635 | Provenance only |
| `eval/*.jsonl` (4 files) | 1,323,646 | Optional (hypothesis text) |
| `keyword_boosting/` (4 files, incl. pickle `translit_nn.pt`) | 17,146,871 | **No, skip** |
| **Minimum (first six rows)** | **133,443,253 ≈ 0.133 GB** | |
| Whole repo | 151,913,770 ≈ 0.152 GB | |

133.3 MB for 33.1M parameters means about 4 bytes per parameter, so the weights are probably fp32 `[ASSUMPTION]`.

**Maximum clip length.** Training used utterances of 0.3–30 s (`training_config.json` `"utterance_length_s": [0.3, 30.0]`). The paper and card state no inference limit; offline mode attends over the whole utterance. V. Clips over 30 s fall outside the training range, so the 0001 decision 4 rule (drop clips over 30 s) should stay `[ASSUMPTION]`.

**Devices.**
- CPU: yes. The card loads the model on CPU. The paper's Rust engine runs on x86-64 and on Apple M-series through Accelerate/NEON. V.
- CUDA: trained on one H100 (peak 13.6 GB in training), so NeMo on CUDA works `[ASSUMPTION]`.
- **MPS: not stated anywhere `[UNVERIFIED]`.** At 33M parameters the CPU is fast enough for our clip counts `[ASSUMPTION]`.

**Dependencies.** Checked against Python 3.13, torch 2.15, transformers ≥ 5.23 and our `uv.lock`:
- **With NeMo:**
  - `nemo-toolkit` is at 3.0.0. Its README says "Python 3.12 or above", "PyTorch 2.7 or above", and its container uses Python 3.13. PyPI's `requires_python` is `>=3.10`. V.
  - The `[asr]` extra adds about 23 packages, among them `lightning<=2.4.0,>2.2.1`, `hydra-core<=1.3.2,>1.3`, `omegaconf<=2.3`, `lhotse>=1.33.0`, `datasets>=3.2.0`, `webdataset`, `wandb`, three `nv_one_logger_*` packages, `kaldialign`, `sacrebleu`, `sentencepiece<1.0.0`, `transformers` (unpinned), and `numba` on macOS. V.
  - Whether this resolves with torch 2.15 in our lock is `[UNVERIFIED]`. The `lightning<=2.4.0` upper bound is the most likely conflict `[ASSUMPTION]`. It is a large addition to a lock that today has 10 runtime dependencies.
- **Without NeMo:**
  1. Unpack the tar once with `filter="data"`.
  2. Load the `.ckpt` with `torch.load(weights_only=True)`, which is still a pickle and needs approval, or convert it once to `.safetensors` in an isolated environment.
  3. Re-implement the FastConformer encoder (subsampling convolutions, relative-position attention, convolution module, macaron feed-forward) and the CTC linear layer from the state dict.
  - This is several hundred lines rather than the 40-line head of model A `[ASSUMPTION]`.
  - Parity with NeMo can only be shown by running NeMo once in isolation.
  - Either way, `sentencepiece` becomes a direct dependency `[ASSUMPTION: not checked whether the lock already has it]`.

**Streaming vs offline.** This repo is the **offline** model. The card links a separate `typhoon-asr-edge-streaming` (not read). Offline is what alignment needs. V.

**Reported quality** (card, macro CER, normalized, TDT head): gigaspeech2-typhoon 6.63 %, TVSpeech 7.38 %, LOTUSDIS close mics 31.58 %. Far-field LOTUSDIS channels give 73–84 % CER. CTC-head CER is not reported. V. Model A's encoder-decoder reports 4.78 % / 7.50 % on the first two sets, and its CTC head 6.86 % on gs2. The normalization behind each number may differ `[ASSUMPTION]`.

### 8.5 Training data and overlap with our sets

- **Mix** (card table, 4,219.4 h). V.

  | Source | Hours |
  |---|---|
  | YODAS3 + YODAS2 (YouTube, CC-BY-3.0) | 3,203.2 |
  | Porjai (Central + Korat) | 716.9 |
  | Common Voice 17 Thai (split not stated) | 195.0 |
  | LOTUSDIS train | 45.9 |
  | THAI-SER | 30.3 |
  | Isan conversational | 19.7 |
  | **FLEURS Thai train** | 8.4 |

- The card says no GigaSpeech2, no in-house media and no synthetic speech were used. V.
- **FLEURS, our target set (test + dev): a new caveat.**
  - Edge was trained on the FLEURS Thai **train** split. V.
  - The FLEURS paper §2.1: "We then split the collected data into train, development (dev) and test sets with disjoint speakers between train/dev and test". V. So test speakers are not in train, but **dev speakers may also be train speakers**.
  - Whether sentences repeat across splits is not stated in what I read `[UNVERIFIED]`.
  - The current FLEURS caveat (0005: "Whether the model was trained on FLEURS is not stated") would become "edge was trained on FLEURS Thai train".
- **TVSpeech.**
  - It is an evaluation set on the card. V.
  - Edge's largest source is YODAS (YouTube). Whether it includes the `thaipublica-cc` channel (§7) is NS.
  - The paper describes no deduplication against TVSpeech or FLEURS. NS.
- **partial_gigaspeech2 (0006): a point for edge.**
  - Model A's encoder is over 95 % GigaSpeech2-th (§7 row 5). Edge was not trained on GigaSpeech2. V.
  - Edge is therefore the cleaner scorer for that dataset. YODAS and GigaSpeech2 may share YouTube channels (NS).
- **Shared conventions.** Two of edge's three label teachers are Typhoon Whisper models from the same team as TVSpeech. The §7.3 point 3 caveat (agreeing with the silver labels is partly agreeing with the training normalizer) carries over in a weaker, indirect form `[ASSUMPTION]`.

### 8.6 Fit against the approved method

| Rule (source) | With edge | New decision? |
|---|---|---|
| 50 fps, `FRAME_SECONDS = 0.02`; `model.py` refuses heads not at 50 fps (0001 §5.1) | 12.5 fps, 0.08 s | **Yes** |
| Shared window W, mean per frame over W (0001 §5.3, §6) | The definition holds, with about 4× fewer frames per span | No, but the sensitivity must be re-checked |
| 80-symbol char vocabulary; §3.6 assert that every character is in the vocabulary; `VOCAB_SIZE = 80` | 2,049-class BPE. The assert becomes: no `<unk>` piece, and decoding the ids gives back the target exactly | **Yes** |
| Expand ๆ (0001 §3.2) | ๆ is in the vocabulary but never in the published output; repetitions are written out with a space. Keep the expansion | No |
| Thai digits → Arabic, verbalize every digit (0001 §3.1) | Still needed (Thai digits are absent; Arabic digits exist but are not emitted) | No |
| ํ+า → ำ, ฌ → ช, ฯ table (0001 §3.1; 0002 cl. 4) | Harmless; ฌ and ฯ are now in the vocabulary. Keep for comparability | Optional |
| Remove spaces and zero-width characters (0001 §3.5; 0002 cl. 17) | Removing spaces changes the BPE pieces against the training labels | **Yes**, a spacing rule |
| Remove Latin words; `latin_adjacent` (0001 §3.7; 0002 cl. 3) | Latin letters are in the vocabulary. Keep removing them for comparability, or decide otherwise | Optional |
| `bpe_cross` applies only to the decoder (0002 change 4) | It now hits the main CTC scorer (§8.3 point 2) | **Yes** |
| Leak detector, digit posterior > 0.5 (0001 §7; 0004 decision 1) | Computable (pieces 0–9 exist). It will probably flag almost nothing `[ASSUMPTION]` | Re-check on TVSpeech |
| Whisper decoder scores every span and decides `digit_leak` spans (0002 changes 1–6) | **Edge has no attention decoder.** Options: keep model A's Whisper decoder (keeps the 3.06 GB file); write a custom TDT span scorer; or drop the second scorer if edge shows no leak | **Yes** |
| ε = 0.02 nats per frame, fixed (0004 decision 2) | Calibrated on A's 20 ms frames and 80-way softmax; it does not carry over to 80 ms frames and a 2,049-way softmax | **Yes**: re-fix on TTS + TVSpeech before any edge FLEURS run. FLEURS was already scored and listened to with A (0005), so "fixed before FLEURS" can only mean "before edge's FLEURS run" |
| ε_dec = 0.5 nats per span (0004 decision 2) | Applies only if the Whisper decoder is kept | Follows from the decoder decision |
| Prior check, `PRIOR_GAP_POINTS` (0002 change 6) | Applies to whichever decoder-like scorer is kept | Follows from the decoder decision |
| Clips ≤ 30 s, drop and list longer ones (0001 decision 4) | Training range 0.3–30 s. Keep | No |
| Group CIs (0004 §3), reports (0005) | Unaffected. The FLEURS caveats change (§8.5) | Caveat wording only |
| Device choice (0009) | MPS `[UNVERIFIED]`; CPU and CUDA fine | Check in the smoke test |
| Safety rules (0000): `.safetensors` only; no `trust_remote_code`; re-implement from the state dict | Pickle `.ckpt` inside a tar; NeMo builds the model from the archive's config; re-implementation grows from a 4-layer head to the full encoder | **Yes (blocker)** |

**Model A vs edge**

| | Model A (current) | `typhoon-asr-edge` |
|---|---|---|
| Repo @ pin | `typhoon-whisper-medium-ctc` @ `da0a5a6` + `typhoon-whisper-medium` @ `945a87c` | `typhoon-asr-edge` @ `da33d5b` (weights from `e45f5c9`) |
| License | Head Apache-2.0, encoder MIT | Weights CC-BY-SA-4.0, code Apache-2.0 |
| Parameters | 0.8B Whisper (encoder used for CTC) + 29M head | 33.1M total |
| Download | ≈ 3.18 GB | ≈ 0.133 GB |
| Weight format | `.safetensors` | `.nemo` (tar with a pickle `.ckpt` `[ASSUMPTION]`) |
| Framework | transformers + our re-implemented head | NeMo, or a full re-implementation |
| CTC frames | 50 fps (20 ms) | 12.5 fps (80 ms) |
| CTC units | 80 characters | 2,048 BPE pieces + blank |
| Arabic digits in the vocabulary / emitted | Yes / yes (the digit leak of 0001 §7) | Yes / not seen in 1,570 published hypotheses |
| ๆ in the vocabulary | No | Yes (not emitted) |
| Attention decoder for teacher forcing | Yes (Whisper decoder, 0002) | **No** (TDT prediction network only) |
| Built and benchmarked for alignment | Yes (onset p50 20 ms, thai-aligner-bench-dev) | No (no timestamp evaluation) |
| Max clip | 30 s (one Whisper window) | No stated limit; trained on 0.3–30 s |
| MPS | Works (in use) | `[UNVERIFIED]` |
| Trained on GigaSpeech2 | Yes, over 95 % | No |
| Trained on FLEURS | NS | Yes, the train split |
| Reported CER gs2 / TVSpeech | 4.78 / 7.50 (encoder-decoder); CTC head 6.86 on gs2 | 6.63 / 7.38 (TDT) |
| Number writing in the training labels | Context-dependent verbalization (Typhoon paper §2.2) | NS (teacher consensus) |
| Thresholds ε, ε_dec, leak | Calibrated and fixed (0004) | All need new calibration |

### 8.7 Options and recommendation

**(a) Replace model A with edge.**
- Gains:
  - a download of 0.133 GB instead of 3.18 GB;
  - fast CPU inference;
  - no GigaSpeech2 in training, which matters for `partial_gigaspeech2`;
  - probably no digit leak.
- Losses and blockers:
  1. The pickle-only `.nemo` breaks the 0000 rule.
  2. It needs NeMo (a heavy dependency with an unverified resolve against torch 2.15) or a full encoder re-implementation.
  3. There is no attention decoder, so 0002's scorer and its TVSpeech evidence (462/462 upper bound) go away unless A's decoder is kept, which defeats the size gain.
  4. ε, ε_dec and the leak threshold need new calibration, and the final FLEURS report (0005) would have to be redone.
  5. The CTC alignment quality is unvalidated, and the coarse 80 ms frames and BPE pieces that cross span edges hit the main scorer.
  6. How the training labels wrote numbers is unknown, which bears directly on the measured contrast.
  7. It was trained on FLEURS train, and dev speakers may overlap.
- **Not recommended now.**

**(b) Add edge as model B beside A.** **Recommended, conditionally.**
- How it works: A stays the primary scorer, and its accepted results stand. Edge's CTC emissions go through the same span pipeline as a second, independent aligner. We report per-span agreement with A's winner, plus edge's own TVSpeech silver accuracy.
- Why: edge differs from A on the things that matter here:
  - a different architecture and training data (no GigaSpeech2);
  - a separate label pipeline;
  - probably no digit leak.
- So agreement between the two would be real evidence, and disagreement would point to model-specific bias. This also gives the user a tested path to (a): if edge matches or beats A's CTC on TVSpeech (A: 441/462) and agrees with A on most clean spans, a later decision can promote it.
- Conditions:
  1. A one-time exception for the pickle checkpoint. The safest form: convert `model_weights.ckpt` to `.safetensors` once, in an isolated environment with no network, using `torch.load(weights_only=True)`, and record both SHA256s. The project then loads only the `.safetensors`.
  2. A choice between NeMo and a re-implementation (§8.4).
  3. New rules for spacing and `bpe_cross` on the CTC scorer.
  4. An edge-specific ε, fixed on TTS + TVSpeech before edge sees FLEURS.
  5. A Gate-1-style smoke test on the same 6 TTS fixtures and 3 FLEURS clips used for 0002, including MPS.
- Download: **≈ 0.133 GB**.

**(c) Don't adopt.**
- Reasons: the pickle blocker, the NeMo dependency, no decoder, no alignment validation, unknown label number conventions, FLEURS train in its training data, and a 3-week-old release whose checkpoint has already been replaced once.
- This is the right answer if the user's goal is only to cut size or speed. For alignment of ≤ 30 s clips, A's size is a one-time cost that has already been paid.

**Blockers, whichever option is chosen**
1. Weights only as `.nemo`, with a pickle `.ckpt` inside `[ASSUMPTION]`; no `.safetensors` (0000 rule).
2. NeMo dependency (about 23 extra packages, `lightning<=2.4.0` against torch 2.15 `[UNVERIFIED]`), or a full FastConformer re-implementation.
3. No attention decoder: the 0002 decoder scorer cannot move to edge.
4. ε (and ε_dec and the leak threshold) were calibrated on A and do not carry over.
5. Alignment accuracy of the auxiliary CTC head is unevaluated; 80 ms frames; BPE pieces can cross span edges in the main scorer.
6. How the training labels wrote numbers is NS.
7. FLEURS Thai train is in edge's training data; FLEURS dev speakers may overlap with train.
8. MPS support `[UNVERIFIED]`.

### 8.8 Open questions for the user (most important first)
1. What does "change the model" mean here? Either **replace** A: re-run TVSpeech and FLEURS, retire or keep the Whisper decoder scorer, and re-fix ε. Or **add edge as model B** for comparison. And what is the motive: size and speed, CPU serving, GigaSpeech2 contamination of A for `partial_gigaspeech2`, or something else?
2. Will you allow a one-time exception to ".safetensors only" for `typhoon_asr_edge.nemo`, by converting its pickle checkpoint once to `.safetensors` in an isolated, offline environment? Without that exception, edge is blocked.
3. Should we add NeMo as a dependency (heavy, with a `lightning<=2.4.0` pin and config-driven model building from the archive), or re-implement the FastConformer encoder from the state dict (no NeMo, more code; one NeMo run in isolation for a parity check)?
4. Edge was trained on FLEURS Thai train, and FLEURS dev speakers may be in train. Is a caveat enough, or should edge's FLEURS results be limited to the test split?
5. Without a decoder in edge, should spans be decided by edge's CTC alone, or should A's Whisper decoder be kept as the second scorer (keeping the 3.06 GB file)?
