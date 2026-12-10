# Build notes: 0010 core build (edge model), alignment-engineer

- Branch: `alignment-engineer/edge-core`, base `claude-opus-5-5/masked-asr-alignment` @ 262dde6.
- Date: 2026-12-10.
- Scope: 0010 decisions 3, 4, 6 (a), 7, 8, 9 (a), 10, 15, 16; clarifications 1–14 (the align/ and scoring/ parts).
- Not in scope, not built: the run driver, metrics and reports (evaluation-analyst).

## What was built

| Module | Contents |
|---|---|
| `constants.py` | `EDGE_*` ids, revision, five sha256 values, front end, encoder, CTC head, digit pieces. `EDGE_EPS`, `EDGE_LEAK_THRESHOLD` and `EDGE_TVSPEECH_APPROVED_RUN_ID` are None. `EDGE_STFT_PAD_MODE = "constant"` is one more front-end constant (cl. 1). |
| `align/edge.py` | `edge_dir`, `check_edge_files`, `log_mel_features`, `build_edge`, `load_edge` → `EdgeModel(module, device, record)`. The FastConformer encoder and CTC head are written from scratch, with the checkpoint's key names. |
| `align/emissions.py` | `edge_log_probs(audio, sr)` → (T, 2049) fp32 on the CPU. The front end runs on the CPU; the encoder and head run on `device()`. |
| `align/window.py` | `edge_n_frames(n)`; `frames_to_seconds(window, frame_seconds=FRAME_SECONDS)` (the 20 ms default is kept for model A). |
| `align/ctc.py` | `TooFewFrames(ValueError)`, `ctc_greedy_ids`. |
| `align/pieces.py` | `load_tokenizer` (sha256 and download record checked before parsing), `encode`, `encode_target`, `decode`, `vocabulary`, `span_pieces`, `piece_cross`. |
| `scoring/span_score.py` | `score_span_edge`, `digit_leak_pieces`. `CandidateScore` gains `n_pieces`, `per_piece` and `piece_cross`. |
| `align/edge_convert.py` | The convert command (cl. 11, 13, 14). |

## Choices made within the accepted text

- **Front end.** It uses NeMo's defaults (cl. 1) and the stored window and filterbank. The STFT pads the centered frames with zeros (`EDGE_STFT_PAD_MODE`). With reflect padding instead, 37 of the first 80 TVSpeech clips match, the same as with zeros. The per-feature std is unbiased (n − 1), plus 1e-5.
- **Encoder details from NeMo's FastConformer, not stated in the YAML:**
  - the macaron feed-forward halves are weighted 0.5;
  - activations are Swish (SiLU);
  - the depthwise conv uses symmetric padding (k − 1) / 2;
  - LayerNorm and BatchNorm use eps 1e-5;
  - relative positions run from T − 1 down to −(T − 1), with the sinusoidal table computed on the fly (it is not stored);
  - `xscale` is √256.
- **The convert command does more than required:**
  - it also checks the inner checkpoint's sha256 against `EDGE_CKPT_SHA256` before `torch.load`, so no unknown bytes are ever unpickled;
  - it refuses duplicate wanted members as ambiguous;
  - it reads members into memory and never extracts them to disk.

  As cl. 11 says, it writes the outputs and then checks them. A mismatching output is left in place, and the error says not to use it. The loader would refuse it anyway.
- **The dummy-prefix piece.** SentencePiece's `▁` that starts a text, when it is a piece of its own, covers no character. `encode` gives it the empty range (0, 0), and it never counts as a span piece. The ids are SentencePiece's canonical encoding, unchanged.
- **Variants.** `score_span_edge` aligns the main pair first, so a main `TooFewFrames` stops the span before any variant is aligned.

## Loader check (decision 6 (a), LOAD-E11): FAIL, 304 of 570

- Result: 304 of 570 clips are identical (53.3 %). The pass mark is ≥ 565.
- The result is the same on MPS and on the CPU (12 of the first 20 clips match on both).
- The 266 mismatches are listed in `docs/build/edge-loader-check-mismatches.jsonl`: clip id, character edits, and the length of each text. The texts are not committed. LOAD-E11 prints both texts of every mismatch in its warning whenever it runs.
- Character error rate of our text against the published text, over all 570 clips: 0.73 % (1,119 edits in 153,744 characters).
- Edits per mismatching clip:

  | Edits | 1 | 2 | 3 | 4 | 5 | > 5 |
  |---|---|---|---|---|---|---|
  | Clips | 71 | 34 | 30 | 39 | 29 | 63 |

  The largest has 28 edits in 297 characters. The differences are word-boundary spaces, filler words (เอ่อ), a repeated syllable, and Latin versus Thai spellings of English words.

### Diagnosis (scratch scripts, not committed; nothing below was adopted into the loader)

1. **The architecture and the front end are right.**
   - A wrong blank, a wrong positional encoding or a wrong layer would give garbage, not 0.73 % CER.
   - Wrong front-end constants fall sharply on the first 80 clips:
     - no pre-emphasis: 22 of 80;
     - log guard 1e-5 instead of 2^-24: 9 of 80;
     - log guard by clamp instead of add: 34 of 80;
     - against 37 of 80 for the constants in use.
   - Biased std, std + 0, and reflect padding give 37 of 80, the same.
   - So no constant that cl. 1 lets us change raises the match.
2. **Most mismatches are borderline frames.** I force-aligned the published text's canonical pieces on our emissions, on the first 40 clips. At the frames where that path differs from our argmax:
   - the median margin is 0.45 nats;
   - 1 to 5 frames differ per clip.

   A few large margins come from the published text being re-encoded canonically, which need not be the piece sequence the model emitted.
3. **Inference conditions flip about a quarter of the clips by themselves.** Our own outputs, on the first 80 clips, compared with our exact fp32 run:
   - bf16 autocast for the encoder and head changes 21 of 80. NeMo's transcribe script defaults to bf16 on GPUs that support it `[ASSUMPTION: recalled, not checked offline]`.
   - Emulating batched inference changes 19 of 80. In a padded batch, the subsampling convolutions see padded frames at the clip end, and attention spreads that change to every frame.
   - With batched inference emulated, 43 of 80 match the published text, against 37 of 80 for the exact single-clip run.

   Dither of 1e-5 changes 1 or 2 of 40.
4. **Conclusion.** The published greedy outputs carry the noise of the publisher's inference setup (precision, batching, maybe dither). On 30 s clips, "identical text on ≥ 99 %" cannot be reached by an exact fp32 single-clip implementation. The 99 % was an `[ASSUMPTION]` in decision 6 (a). The evidence supports the loader: 0.73 % CER, and the front-end ablations. It also supports blank = 2048 (cl. 3). Whether that is enough, or whether decision 6 (b) (NeMo once, compare log-probs) is needed, is for the user.

## Convert command on the real archive (temp folder)

```
b1d44889d4f9f4830d802f1e9caddcd414e2c0dd0419cfd7a264cc26957b7a30  model.safetensors
37df1e8ab6319e7d1fb01b0d76edf2b3b59d432e39144df909761f61703058f1  model_config.json
converted 667 tensors; hashes match the pinned values
```

The files in models/ were not changed: CONE-09, SAFE-E17 and the CONV-13 mtime check all pass.

## Runtime (this Mac, MPS, fp32)

- `load_edge`: about 0.3 s, including the sha256 of the three files.
- `edge_log_probs`: 0.035 s per TVSpeech clip on average (clips up to 30 s), over 570 clips. On the CPU: 0.23 s per 30 s clip.
- Tokenizing, aligning and scoring every candidate of every span: 0.004 s per clip (73 spans in 40 clips).

## Tests that do not pass, and why

- **LOAD-E11:** above.
- **PCE-02, 4th assertion:** `piece_cross([(0, 2), (2, 5), (5, 8)], "ab uvw cd", 3, 5)` expects True.
  - With span [3, 5) ("uv"), the piece (5, 8) only touches the span end, so by PCE-01's overlap rule it is not a span piece. The only span piece, " uv", reaches out only by its space.
  - The same rule gives False in PCE-02's 2nd assertion, which the test expects.
  - The comment ("`w c` holds 'c'") reads as if the span were "uvw", [3, 6). With (3, 6), the implementation returns True.
  - Not worked around.
- **PIECE-E02, case `ราคา สองศูนย์บาท ต่อชิ้น`:** SentencePiece encodes it as `▁` | `ราคา` | `▁สอง` | …, where the first `▁` is the dummy prefix, a piece of its own with an empty surface.
  - Its honest range is (0, 0), which fails the test's `a[0] < a[1]`.
  - Meeting the test would need a range that claims a character the piece does not cover, or dropping the id from the canonical encoding (decision 9 (a): "the canonical way"; NeMo trained with it).
  - Not worked around.
