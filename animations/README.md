# Method animations (Manim)

Five scenes that explain the scoring method (0001 §5–6, 0002 change 1) with **real outputs** from the recorded TVSpeech run `20261126-tvspeech-full-10b351a` (commit 10b351a). No toy data is used.

| File | Scene | Shows | Clip (span) |
|---|---|---|---|
| `alignment_path.py` | `AlignmentPathDigitYear` | CTC forced path of both readings on one frame axis: characters over frames, blank frames shown, W marked | `NpKmGZ0nZWg_1160672_1170560` (s1) |
| `alignment_path.py` | `AlignmentPathCardinalYear` | the same, one trellis after the other (longer span) | `5c6hg2Vn43M_1431872_1435648` (s0) |
| `span_mask.py` | `SpanMaskWindow` | the two alignment targets, each candidate's own window, W as their union, the mask over left and right context, per-frame best-path log-prob summed over W only | `5c6hg2Vn43M_1431872_1435648` (s0) |
| `comparison.py` | `CandidateComparison` | span scores (mean per frame over W), Δ, the tie band ε = 0.02, the winner, the silver label | `NpKmGZ0nZWg_1160672_1170560` (s1), then `5c6hg2Vn43M_1431872_1435648` (s0) |
| `comparison.py` | `DigitLeakDecoder` | a `digit_leak` span: max digit posterior in W against the 0.5 threshold, the head's own greedy digits, CTC Δ (not deciding), decoder CEs, ΔDEC and ε_dec = 0.5 | `fBBH87Lb8OI_25264_54880` (s1) |

The clips (also in `clips.py`):

| Key | Clip, span | Spoken (silver label) | Digit vs cardinal reading | Deciding scorer | Recorded result |
|---|---|---|---|---|---|
| `digit_year` | `NpKmGZ0nZWg_1160672_1170560` s1, date | digit | ปีห้าสี่ vs ปีห้าสิบสี่ | CTC (leak p 0.295) | Δ −0.895, digit wins |
| `cardinal_year` | `5c6hg2Vn43M_1431872_1435648` s0, date, 3.8 s clip | cardinal | ปีหนึ่งเก้าเก้าเจ็ด vs ปีพันเก้าร้อยเก้าสิบเจ็ด | CTC (leak p 0.008) | Δ +0.873, cardinal wins |
| `leak_year` | `fBBH87Lb8OI_25264_54880` s1, date | cardinal | สองห้าหกห้า vs สองพันห้าร้อยหกสิบห้า | decoder (leak p 0.972) | CTC Δ −0.488 would pick digit; ΔDEC +15.32, cardinal wins |

TVSpeech labels are silver (the transcript as written). Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech cannot be ruled out. FLEURS is not used here.

## Where the numbers come from

- **Scores** (span score, sum over W, frames, blanks, sentence loss, decoder CEs, leak posterior): the recorded records in the run's `scores.jsonl`, read-only.
- **Δ, ΔDEC and the winners**: `eval.metrics.delta`, `decoder_delta`, `span_winner` and `winner`, applied to `eval.run_io.span_results_from_records`. The scenes compute no score.
- **Frame-level paths** (not stored in `scores.jsonl`): recomputed by `extract_alignment.py` for the three clips, with the project's own code and the run's settings: `numbers` (candidates), `align.emissions.clip_log_probs` (fp32, MPS), `align.ctc.force_align` and `char_frame_ranges`, `align.window.candidate_window`, and `scoring.span_score.score_span` and `digit_leak`. Before anything is written, the script checks the recomputed candidate texts, windows, blank counts, span scores, per-character scores, sentence losses and leak posterior against the records. For all three clips they are bit-identical (max |diff| 0.0).
- **Trellis cell brightness**: the head's posterior of the row's character at each frame, exp(log_probs[t, id]), from the same emissions.

Nothing is written under `data/`. `extract_alignment.py` refuses any output folder inside the data root it reads (`MASKED_ASR_DATA_DIR`, or the `data/` found upwards) or inside this checkout's `data/`, and exits before loading the model. The extracted JSON goes to `media/animation_data/` (git-ignored, like all of `media/`); set `MASKED_ASR_ANIM_DATA` to use another folder, for both extraction and rendering. Each scene checks that the run's `scores.jsonl` still has the sha256 recorded at extraction.

## How to render

From the repo root, after installing the system libraries and then `uv sync --frozen --extra animations` (`docs/manim-setup.md`); a plain `uv sync` does not install Manim. The models and data stay in the main checkout and are mounted read-only through the environment.

**No LaTeX is needed.** Every label, including the number-line tick labels, is a Pango `Text`; no scene uses `MathTex` or `Tex`. All five scenes render with no `latex` on `PATH`. The system needs only cairo, pango and ffmpeg (`docs/manim-setup.md`).

**Where each step runs.**
- **Extraction runs on the host**, on MPS, as the recorded runs did (`run_manifest.json`: `device: mps`, fp32). Its check against `scores.jsonl` uses an absolute tolerance of 1e-9. On another device (for example the CPU inside a container) the emissions can differ in the last bits, and the check may then stop the script. Do not extract inside the container.
- **Rendering can run anywhere**, including the container: it reads only the host-extracted JSON (`MASKED_ASR_ANIM_DATA`, default `media/animation_data/`) and, if mounted, the run's `scores.jsonl` for the hash check (`MASKED_ASR_DATA_DIR`). It loads no model.

1. Extract the paths once. This loads model A offline (about 3 GB, fp32), takes about 30 s, and sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` itself:

   ```sh
   MASKED_ASR_DATA_DIR=<main>/data MASKED_ASR_MODELS_DIR=<main>/models \
     uv run --frozen python animations/extract_alignment.py
   ```

   Use `--clip digit_year` (repeatable) to extract one clip only. `MASKED_ASR_ANIM_DATA` changes the output folder (never under a data folder, see above).

2. Render a low-quality preview (854×480, 15 fps):

   ```sh
   uv run --frozen manim render -ql animations/alignment_path.py AlignmentPathDigitYear AlignmentPathCardinalYear
   uv run --frozen manim render -ql animations/span_mask.py SpanMaskWindow
   uv run --frozen manim render -ql animations/comparison.py CandidateComparison DigitLeakDecoder
   ```

   The videos go to `media/videos/<file>/480p15/<Scene>.mp4`. Use `-qh` for 1080p, and `-s` for a still of the last frame.

The scenes need `MASKED_ASR_DATA_DIR` only to check the `scores.jsonl` hash. Without the run folder, they use the records copied into the extracted JSON and say so in the footer.

## Files

- `clips.py`: the chosen clips and the data paths.
- `extract_alignment.py`: recomputes and checks the paths (needs the model).
- `scene_data.py`: loads the extracted JSON and applies `eval.metrics`.
- `style.py`, `trellis.py`: shared look and the trellis drawing.
- `alignment_path.py`, `span_mask.py`, `comparison.py`: the scenes.

## Notes

- Thai is drawn with `Text` (Pango). `style.py` uses the first installed font of this chain (`THAI_FONT_CHAIN`):
  - Sukhumvit Set, Thonburi, Noto Sans Thai, Tahoma: the Mac fonts, so the Mac renders do not change;
  - Waree, Loma, DejaVu Sans: fonts the Docker image already has (`fonts-thai-tlwg`, DejaVu). In the image the choice is Waree, a sans face with Thai, Latin, the minus sign − and ≤ ≥. Fontconfig takes the few symbols Waree lacks (Δ, ε, →, ←) from DejaVu Sans.

  Without the chain, Pango's default in the image was DejaVu Serif, which is wider. Set `MASKED_ASR_ANIM_FONT` to try another font, for example to check the layout on the Mac.
- **The layout does not depend on one font's widths.** `fit_width`, `fit_right` and `fit_frame` in `style.py` measure each long text after it is built and scale it down, never up, to its column or to the frame (margin 0.18). The title, subtitle, footer, captions, the stats column and the scene columns use them. Only the size can change, never the text: the 280 strings the five scenes show are identical on the Mac (Sukhumvit Set) and in the image (Waree).
- A combining mark shown alone in a trellis row label sits on a dim carrier อ (e.g. อี for the vowel ี).
- The tie band (`comparison.py`) stops just above the axis's tick labels and is drawn behind the axis, so it never covers the 0 label.
- In all three clips the two candidates' own windows happen to be equal, so W equals both. `SpanMaskWindow` says so on screen.
