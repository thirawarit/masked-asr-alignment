# ASR Model Scouting: Thai number-span scoring with forced alignment

- Version: v2
- Date: 2026-11-20 (v1); updated 2026-11-25 (v2)
- Author: asr-model-scout (Stage 1a, SCOUTING; §7 added in Stage 5, EXPERIMENT)
- Status: proposal for Gate 1. Nothing was downloaded or run. Every fact below comes from the linked model card, repository file, or paper as read on 2026-11-20. Unconfirmed items are marked `[UNVERIFIED]`. Inferences are marked `[ASSUMPTION]`.
- Changes:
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
