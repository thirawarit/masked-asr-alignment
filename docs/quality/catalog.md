# Test catalog: 0001 scoring method, amended by 0002

- Owner: qa-reviewer
- Source specs (all Accepted):
  - `docs/decisions/0000-gate-1-model-and-data.md`
  - `docs/decisions/0001-scoring-method.md` (Gate 2, 2026-11-21)
  - `docs/decisions/0002-decoder-scorer-for-digit-leak.md` (2026-11-21; amends 0001 §7 and answers the Phase A questions in "Clarifications of 0001")
  - `docs/decisions/0004-tvspeech-calibration-and-group-ci.md` (v2, 2026-11-25; decision 3 and §3 amend 0001 §8: a second, group-level CI)
  - `docs/decisions/0005-gate-4-results-review.md` (2026-11-26; §3 amends 0001 §4 and §8: the variant comparison rule and the `variant_best` flag; §4: the report-format markers). Accepted by the user at Gate 4; the user's answers for these two parts, verbatim: "Accept, and add a flag (Recommended)" and "Manim animations, Docker image, Report-format checks". It was not yet committed when these tests were written; they follow the Accepted text in the main checkout. Its §6 (lead decisions after qa Phase A @ 8ff33aa) closes PLAN-21 … 23 and the five Phase A questions.
  - `docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md` (2026-12-03; decisions 2–4: the generic TSV + audio input and `partial_gigaspeech2`). Accepted by the user, verbatim: "Approve as proposed (Recommended)". Not yet committed when TSV-01 … 23 were written (branch `qa-reviewer/phase-a-0006-tsv-input`, base b636378); they follow the Accepted text in the main checkout.
  - `docs/decisions/0007-winners-by-span-export.md` (2026-12-03; the per-span winners file from a finished run). Accepted by the user, verbatim: "Approve as proposed (Recommended)". Not yet committed when WIN-01 … 18 were written (branch `qa-reviewer/phase-a-0007-winners`, base d6940b7); they follow the Accepted text in the main checkout.
  - `docs/decisions/0008-winners-by-clip-export.md` (2026-12-04; the per-clip winners file, replacing 0007's per-span output; 0007 decisions 2, 5, 6 and its clarifications still apply). Accepted by the user, verbatim: "Approve as proposed (Recommended)", including decisions 3a, 3b and 4. Not yet committed when WINC-01 … 32 were written (branch `qa-reviewer/phase-a-0008-winners-by-clip`, base c09055f); they follow the Accepted text in the main checkout. Its "Clarifications after qa Phase A" (lead decisions of 2026-12-04, on the three Phase A questions) are pinned by WINC-33 … 36, and its clarification 4 adopts the qa readings below.
  - `docs/decisions/0009-cuda-gpu-support.md` (2026-12-09; amends 0005 §7: an opt-in `cuda` extra, device selection with `MASKED_ASR_DEVICE`, exact fp32 with TF32 off, device provenance in the run manifest, a CUDA Docker image, the server smoke check). Accepted by the user, verbatim: "approve 0009 as written". Q1 (server facts) is still open, so no test pins a CUDA version or a CPU architecture. Not yet committed when DEV, TF32, PROV, PKG, DOCK-08 … 10, CDK, CDOC, SMK and SELF-05/06 were written (branch `qa-reviewer/phase-a-0009-cuda`, base 67184c2); they follow the Accepted text in the main checkout.
- Branch: `qa-reviewer/phase-a-0001-tests`; updated on `qa-reviewer/phase-b-eval-build` (Phase B of the eval build and the fixture manifest); updated on `qa-reviewer/phase-a-0004-group-ci` (Phase A for 0004 decision 3); updated on `qa-reviewer/phase-b-group-ci-build` (Phase B of the 0004 decision 3 build: RGRP-19 … 23 for the accepted deviations); updated on `qa-reviewer/phase-a-n1-n3` (hardening round before FLEURS: qa notes N1–N3, GRP-12 ×9 more, RGRP-24 … 31); latest update on `qa-reviewer/phase-b-n1-n3-fix` (Phase B of the N1–N3 fix: RGRP-32 … 34 for `out` paths that are ancestors of run_dir or pass through it; then RGRP-35 … 37 and stricter RGRP-32/33 for the lead's answers on B1, PLAN-19 and PLAN-20); latest update on `qa-reviewer/phase-b-fleurs-run` (Phase B of the FLEURS run report: PLAN-02 retired; check proposals PROP-08 and PROP-10 for PLAN-08 and PLAN-10, not built); latest update on `qa-reviewer/phase-a-0005` (Phase A for 0005 §3 and §4: VAR-01 … 21, RVAR-00 … 04, RPT-00 … 09; PROP-08a/b and PROP-10a–e became tests; PLAN-08 and PLAN-10 closed, PLAN-21 … 23 opened; then, for the lead decisions of 0005 §6, VAR-22 … 25, RVAR-05 and RPT-10 … 15, closing PLAN-21 … 23); latest update on `qa-reviewer/phase-b-0005-build` (Phase B of the 0005 §3/§4/§6 build: VAR-26 for the accepted symmetric tie band, RPT-16 for printed hashes outside the Provenance run blocks); latest update on `qa-reviewer/phase-b-side-tasks-2` (Phase B of the 0005 §5 side tasks: DOCK-01 … 07, committed from the staged copy of the first run's review; then re-check round 1 and the merge of main at 12bdb66); latest update on `qa-reviewer/phase-b-verification-build` (Phase B of the Docker verification build: P1–P3, user-approved, for RUND-09, RPT-00 and the DOCK skip reason in the image; no item added); latest update on `qa-reviewer/phase-b-container-font` (Phase B of `manim-animator/container-font`: ANIM-01 and ANIM-02, the frame check of the animations, a lead decision; then the merge of `qa-reviewer/phase-b-verification-build` @ 9ff642c and the final re-check before the merge gate); latest update on `qa-reviewer/phase-a-0008-winners-by-clip` (Phase A for 0008: WINC-01 … 32; the 0007 items WIN-01 … 18 retired; then WINC-33 … 36 for the lead's clarifications); latest update on `qa-reviewer/phase-a-0009-cuda` (Phase A for 0009: DEV-00 … 08, TF32-01 … 04, PROV-01 … 06, PKG-01 … 11, DOCK-08 … 10, CDK-01 … 12, CDOC-01 … 05, SMK-01 … 03, SELF-05/06; MOD-08 changed; the `model` gate in conftest extended); latest update on `qa-reviewer/phase-b-cuda-device` (Phase B of `alignment-engineer/cuda-device`: DEV-05 +6, SELF-05 +3, the `model` gate uses `device()`'s exact rule); latest update on `qa-reviewer/edge-convert-tests` (0010 clarification 11, the convert command: CONV-01 … 13, SELF-C01/02, SAFE-E18 … E21; SAFE-E01, E03, E06, the SAFE-E09 … E14 fixture and LIM-03 changed to allow exactly `align/edge_convert.py`); latest update on `qa-reviewer/edge-convert-tokenizer` (0010 clarification 13, base fef368a: CONV-14 … 17 for the tokenizer hash; CONV-03 stricter; the contract cites cl. 13); latest update on `qa-reviewer/cuda-lock-tests` (0009 Clarifications 10 and 11, the separate CUDA lock in `cuda/`: PKG-01 … 11 rewritten, PKG-12 new, CDOC-01/02, CDK-03, CDK-06, DOCK-10 changed; stale `--extra cuda` text in conftest and the smoke docstring)
- Status values:
  - `active`: written; it runs now and fails until the module is built.
  - `planned`: not written; a number or a rule is missing.
  - `retired`: no longer applies.
  - `proposal`: a check qa proposes for a planned item; not written until research-lead answers the question it lists.

## How to run

```
uv sync --frozen
uv run --frozen pytest
```

- **pytest and pyarrow** (`pytest>=9.2.0` in the dev group, `pyarrow>=26.0.1`) are in `pyproject.toml` and `uv.lock` since f2b44a7. Plain `uv run --frozen pytest` works.
- **Markers** (registered in `tests/conftest.py`):
  - `model`: needs `models/` (the CTC head and the Typhoon Whisper checkpoint). **Skipped unless `MASKED_ASR_RUN_MODEL=1`**, even when `models/` is present (0002 cl. 11).
  - `data`: needs `data/raw/`.
  - `synthetic`: needs `data/synthetic/`.
- **Running the model tests.** Use `MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model`. They load about 3 GB and peak at about 5 GB.
- **Finding the folders.** Marked tests are also skipped when their folders are absent. The tests find the folders by searching upwards from the repo root, so a worktree inside the main checkout finds them. Override the search with `MASKED_ASR_MODELS_DIR` or `MASKED_ASR_DATA_DIR`. The real-model loaders under test get `MASKED_ASR_MODELS_DIR` set to that folder.
- **Offline.** An autouse fixture blocks every internet socket during tests and sets `HF_HUB_OFFLINE=1`.
- **Lazy imports.** The package under test is imported inside each test, so a missing module shows up as a failing test, not as a collection error.
- **Import mode.** `tests/` relies on pytest's default `prepend` import mode (`from _helpers import ...`, no `__init__.py`). Setting `--import-mode=importlib` would break that import.

## Public interface (accepted in 0002 clarification 6, extended for 0002)

Builders follow these names and signatures; anything not listed is private.
- Offsets are half-open `[start, end)`.
- Frames are 20 ms.
- The blank id is 0.
- Real-model loaders read the models folder from `MASKED_ASR_MODELS_DIR` (default: `<repo>/models`).

### `masked_asr_alignment.constants` (alignment-engineer; read by all)
| Constant | Value |
|---|---|
| `ENCODER_ID`, `ENCODER_REVISION`, `HEAD_ID`, `HEAD_REVISION` | the 0000 pins |
| `VOCAB_SIZE` | 80 |
| `FRAME_SECONDS` | 0.02 |
| `MAX_CLIP_SECONDS` | 30.0 |
| `EPS` | starts at 0.02 nats per frame |
| `EPS_DEC` | starts at 0.5 nats per span (0002 change 5) |
| `LEAK_THRESHOLD` | 0.5 |
| `PRIOR_GAP_POINTS` | 10.0 (0002 change 6) |
| `N_BOOTSTRAP` | 1000 |
| `CI_LEVEL` | 0.95 |
| `BOOTSTRAP_SEED` | `20261121` (lead answer 1, accepted 2026-11-22) |

Function defaults must use these constants.

### `masked_asr_alignment.numbers` (thai-number-builder)
The pipeline is:
1. `prenormalize`
2. span detection
3. candidate generation (which calls `finalize_target` on the context)

| Module | Name | Signature / contract |
|---|---|---|
| `numbers.normalize` | `prenormalize` | `(text) -> str`. Implements §3.1–3.3: ํ+า→ำ, **ฌ→ช**, **ฯ expanded from a table** (e.g. กรุงเทพฯ→กรุงเทพมหานคร; anything else dropped), Thai→Arabic digits, ๆ expansion, the พ.ศ./ค.ศ. table. Keeps spaces, punctuation and Latin words. |
| | `finalize_target` | `(text) -> str`. Strips punctuation, spaces and **Latin words** (0002 cl. 3). |
| `numbers.spans` | `FORMATS` | `("price", "time", "phone", "date", "plain")` |
| | `Span` | frozen dataclass: `start, end, text, format, value, latin_adjacent, label, multi_span, single_digit`. `latin_adjacent` means the word right next to the span, on either side, is Latin. `multi_span` means the transcript has more than one span. `single_digit` means a one-digit number. |
| | `detect_spans` | `(text) -> list[Span]`, sorted and disjoint. "15 มกราคม 2567" gives **two** spans. |
| | `recover_spoken_spans` | `(text) -> list[Span]`. For TVSpeech; `label` is the reading as transcribed. |
| | `spoken_approximations` | `(text) -> list[tuple[int, int]]` (0003 decision 4). TVSpeech: the offsets of excluded approximations such as สามสี่, which are counted, not spans. With a date cue (ปี, an era word, วันที่, a month name) right before, the pair is one digit-read date number instead. Also exported from `numbers`. |
| | `tv_arabic_digits` | `(text) -> bool` (0003 decision 3). TVSpeech: the prenormalized transcript still has Arabic digits (พระราม 9). Those digits stay as transcribed in every candidate; the clip is flagged and counted. Also exported from `numbers`. |
| `numbers.candidates` | `digit_reading` | `(digits) -> str`. 0 → ศูนย์. |
| | `Candidate` | frozen dataclass: `reading, main, text, span_start, span_end` |
| | `make_candidates` | `(text, span, other_spans=()) -> list[Candidate]`. Returns one main `digit`, one main `cardinal`, and variants with `main=False`. Each **other** span is written in its cardinal reading, or kept as transcribed if it has a `label` (TVSpeech). The context is identical across all candidates. The phone cardinal reads each dash or space group as a cardinal, with a leading 0 → ศูนย์. |

### `masked_asr_alignment.align` (alignment-engineer)
| Module | Name | Signature / contract |
|---|---|---|
| `align.vocab` | `VocabError`, `load_vocab`, `encode_target`, `targets_in_vocab` | unchanged, except that `encode_target` also raises `VocabError` on whitespace, even though " " is a head symbol (0001 §3.5; lead answer 4, accepted 2026-11-22) |
| `align.model` | `models_dir` | `() -> Path`. `$MASKED_ASR_MODELS_DIR`, else `<repo>/models` found upwards. `FileNotFoundError` if the env var names a missing folder. (Public for evaluation-analyst, lead answer 3.) |
| | `head_symbols` | `() -> list[str]`. The head's 80 symbols from the pinned `ctc_vocab.json`; no weights are loaded. |
| | `load_tokenizer` | `()`. The fast Whisper tokenizer of the pinned encoder; no weights are loaded. |
| | `load_model_a` | `() -> ModelA` (`whisper, head, feature_extractor, tokenizer, symbols, device`). Loaded once per process, fp32, on MPS when available. `proj_out` is tied to the decoder embedding (0002 ch. 3). 0009 (proposed by qa): on the device `device()` selects, resolved before any model file is read; calls `configure_fp32_numerics()`. |
| | `DEVICE_ENV`, `device`, `configure_fp32_numerics`, `torch_provenance` (0009, proposed by qa) | `"MASKED_ASR_DEVICE"`; `() -> str` (env → cuda → mps → cpu; `ValueError` for an invalid value, `RuntimeError` for a missing device, never a fallback); `() -> None` (both TF32 flags off, legacy API); `(dev) -> {"torch_version", "cuda_version", "gpu_name", "tf32": {"cuda_matmul", "cudnn"}}`. Full contract: "0009: CUDA GPU support" below. |
| | loading rules | Every file is checked against the pinned revision in its `hf download` metadata (a `RuntimeError` otherwise). Weights come from safetensors only, and `from_pretrained` always uses `local_files_only=True`. The CTC head is re-implemented from its state dict, and `standalone_align.py` is never imported or run. |
| `align.ctc` | `force_align`, `char_frame_ranges`, `sentence_ctc_loss` | unchanged |
| `align.window` | `candidate_window`, `common_window`, `frames_to_seconds`, `n_clip_frames` | unchanged. W never includes the padding. |
| `align.emissions` | `clip_log_probs` | `(audio: np.ndarray, sr: int) -> Tensor[T_clip, 80]`. fp32 log-softmax, padded to 30 s and cropped to `n_clip_frames`. Raises `ValueError` for audio over 30 s. Returned on the CPU; a `cuda`/`cuda:N` model is synchronized first, as MPS is (0009 dec. 2). |

### `masked_asr_alignment.scoring` (alignment-engineer)
| Module | Name | Signature / contract |
|---|---|---|
| `scoring.span_score` | `CandidateScore` | The CTC fields as before, plus decoder fields that default to `None`/`False`: `dec_span_ce, dec_n_tokens, dec_mean_ce, dec_sentence_ce, dec_prior_subtracted, bpe_cross` |
| | `window_stats`, `score_span`, `digit_leak` | as before. Variants are scored on the **main pair's** W and never widen it. |
| `scoring.decoder_score` | `span_token_indices` | `(token_offsets, span_start, span_end) -> list[int]`. A token is a span token if it overlaps the span (`s < span_end and e > span_start`). |
| | `DecoderScore` | frozen dataclass: `reading, main, span_ce, n_span_tokens, mean_ce, sentence_ce, prior_subtracted, bpe_cross` |
| | `decoder_span_score` | `(candidate, token_logprobs, token_offsets, silent_token_logprobs=None) -> DecoderScore`. `span_ce` is −Σ log p over the span tokens. `prior_subtracted` is `span_ce` minus `span_ce` with 1 s of silent input. Raises `ValueError` on a length mismatch. |
| | `decoder_delta` | `(digit, cardinal) -> float`. ΔDEC = CE(digit) − CE(cardinal). Uses `sentence_ce` if either candidate is `bpe_cross`. Raises `ValueError` unless it gets the main `digit` and `cardinal` scores, in that order (lead answer 4). |
| | `attach_decoder` | `(score: CandidateScore, dec: DecoderScore) -> CandidateScore`. Raises `ValueError` if `reading` or `main` differ. |
| | `token_char_offsets` | `(text) -> list[(s, e)]`. Real tokenizer; offsets into the normalized text, ordered, covering it. |
| | `decoder_token_logprobs` | `(audio, sr, text) -> (list[float], list[(s, e)])`. Real model, teacher-forced. The prompt `<\|startoftranscript\|><\|th\|><\|transcribe\|><\|notimestamps\|>` is excluded. **`<\|endoftext\|>` is not scored either**, so the decoder sentence CE covers the text tokens only (lead answer 2; the 0002 smoke-test numbers are not comparable on this point). |

### `masked_asr_alignment.eval` (evaluation-analyst)
| Module | Name | Signature / contract |
|---|---|---|
| `eval.metrics` | `SpanResult` | Adds the fields `multi_span=False`, `single_digit=False`, `scorer="ctc"`, `dec_ce_digit`, `dec_ce_cardinal`, `dec_sentence_ce_digit`, `dec_sentence_ce_cardinal`, `dec_mean_ce_digit`, `dec_mean_ce_cardinal`, `bpe_cross=False`. Raises `ValueError` unless `scorer == ("decoder" if digit_leak else "ctc")`. |
| | `delta`, `span_winner`, `sentence_winner` | unchanged |
| | `decoder_sentence_winner` | `(r)`. The lower decoder sentence CE wins (cl. 7). |
| | `decoder_vs_ctc_sentence` | `(results, eps, eps_dec) -> (rate, [(clip, span)])`. Information only: decoder-decided winners vs the CTC sentence-loss winner (cl. 7). |
| | `decoder_mean_flip_share` | `(results, eps_dec)`. Decoder-decided spans; the mean-per-token winner goes by sign only, no ε; decoder ties excluded (cl. 10). |
| | `decoder_delta` | `(r) -> float`. ΔDEC, with the sentence-CE fallback when `bpe_cross`. |
| | `winner` | `(r, eps, eps_dec) -> str`. Uses the span's own scorer. |
| | **left-out spans** | `latin_adjacent` and `single_digit` spans are never in win rates, agreement, the flip share or silver accuracy. |
| | `win_rates` | `(results, eps, eps_dec, scorer=None)`. `scorer=None` gives the combined main win rate; `"ctc"` or `"decoder"` gives one scorer. Ties count half. **digit_leak spans are included** (decided by the decoder). |
| | `mean_delta`, `mean_decoder_delta` | `(results)`. CTC Δ over CTC-decided spans, and ΔDEC over decoder-decided spans. |
| | `agreement` | `(results, eps, eps_dec) -> (rate, [(clip, span)])`. The span winner vs the sentence winner **of the same scorer**: CTC sentence loss for CTC-decided spans, decoder sentence CE for decoder-decided spans (cl. 7). The deciding scorer's ties and left-out spans are excluded. |
| | `scorer_agreement` | `(results, eps, eps_dec) -> (rate, [(clip, span)])`. CTC vs decoder on clean spans; leaves out spans where **either** scorer ties (cl. 10), and left-out spans. |
| | `per_char_flip_share` | `(results, eps)`. CTC-decided spans only. Main ties are excluded. The per-character winner goes by sign only, with no ε. |
| | `silver_accuracy` | `(results, eps, eps_dec)`. Uses each span's scorer; ties and left-out spans excluded. |
| | `prior_check` | `(results, eps_dec, max_gap_points=PRIOR_GAP_POINTS) -> dict`. Keys: `accuracy_digit_spoken`, `accuracy_cardinal_spoken`, `n_digit_spoken`, `n_cardinal_spoken`, `gap_points`, `flag`, and (as built) `max_gap_points`. Uses the decoder's decision for every span; `flag` is `gap_points > max_gap_points`. If either group is empty, `gap_points` and `flag` are `None` (undefined), and the run driver treats that as a STOP (lead decision on qa N1; RUND-22). Raises `ValueError` on unlabelled rows. |
| | `MIN_DECODER_SPANS_FOR_CI` | `10` (0002 cl. 14). Below it, in a format or overall, `mean_decoder_delta_ci` is `None`. |
| | `summarize` | `(results, eps, eps_dec, n_resamples=1000, seed=...)`. Keys per format and `overall`: `n_spans, n_digit_leak, n_latin_adjacent, n_single_digit, n_multi_span, n_ties, n_bpe_cross, win_rate_cardinal, win_rate_digit, win_rate_cardinal_ci, win_rate_cardinal_ctc, win_rate_cardinal_decoder, mean_delta, mean_delta_ci, mean_decoder_delta, mean_decoder_delta_ci, agreement, disagreements, info_decoder_vs_ctc_sentence, scorer_agreement, scorer_disagreements, bpe_cross_share_all, bpe_cross_share_decoder, per_char_flip_share, decoder_mean_flip_share, latin_adjacent_win_rate_cardinal`. Each mean Δ has its own bootstrap CI, and the two are never combined (cl. 8). `bpe_cross` is reported over all scored spans and over decoder-decided spans (cl. 9). Raises `ValueError` on mixed datasets. `n_single_digit` counts only the single-digit rows it is given; the run driver never scores them (see `eval.run`). |
| | `summarize`, extra keys (as built) | counts: `n_clips, n_main, n_main_clips, n_ctc_decided, n_decoder_decided, n_ties_ctc, n_ties_decoder, n_scored_by_decoder, n_latin_adjacent_scored, n_silver, n_agreement, n_scorer_agreement, n_info_decoder_vs_ctc_sentence, n_per_char_flip, n_decoder_mean_flip, n_decoder_mean_flip_bpe_cross_excluded`; medians: `median_delta, median_decoder_delta`; bootstrap: `win_rate_cardinal_ci_skipped, mean_delta_ci_skipped, mean_decoder_delta_ci_skipped` (resamples skipped and counted, cl. 14), `mean_decoder_delta_ci_defined`; lists: `info_decoder_vs_ctc_sentence_disagreements`; `silver_accuracy`. |
| `eval.bootstrap` | `bootstrap_replicates`, `bootstrap_ci` | A statistic may return `None`; that replicate is NaN, and `bootstrap_ci` skips it (raises only if none has a value). |
| | `count_skipped` | `(replicates) -> int`. The NaN replicates (cl. 14). |
| | `percentile_ci` | `(replicates, level=CI_LEVEL) -> (lo, hi) \| None`. Percentile interval over the non-NaN replicates; `None` if there are none. In `bootstrap.__all__` since 5800114 (qa N3). |
| `eval.run_io` | `REQUIRED_RECORD_KEYS` | adds `scorer, dec_span_ce, dec_n_tokens, dec_sentence_ce, dec_prior_subtracted, bpe_cross` |
| | `write_run_manifest` | adds `eps_dec`; `data_manifests: Mapping[str, Path] \| None = None` stores `{dataset: {"path", "sha256"}}` (PLAN-16); `extra: Mapping \| None = None` adds fields and raises `ValueError` if one would overwrite a spec field. |
| | `SCORES_FILENAME`, `MANIFEST_FILENAME` | `"scores.jsonl"`, `"run_manifest.json"` |
| | `sha256_file` | `(path) -> str` (hex) |
| | `read_score_records` | `(path) -> list[dict]`. `ValueError` if a record lacks a required key. |
| | `span_results_from_records` | `(records) -> list[SpanResult]`. One per span from its main digit and cardinal records (variants ignored); needs the driver's span fields `span_score, per_char, dec_mean_ce, digit_leak, latin_adjacent, multi_span, single_digit, label, span_bpe_cross`. `ValueError` unless each span has exactly one main pair. |
| `eval.run` | `run_dataset` | `(manifest, out_dir, *, data_root=None, clip_ids=None, limit=None, eps=EPS, eps_dec=EPS_DEC, leak_threshold=LEAK_THRESHOLD, n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED, prior_check_summary=None, max_clip_errors=10, overwrite=False, progress=None) -> RunOutcome`. One run is one dataset (`ValueError` otherwise). `out_dir` has no default. Writes `scores.jsonl`, `exclusions.jsonl`, `summary.json` and `run_manifest.json` there, and nowhere else. `FileExistsError` if `out_dir` already holds a run, unless `overwrite`. |
| | `RunOutcome` | `out_dir, dataset, results, summary, exclusions, prior_check, report_gate, timing, files, reported_summary`. `summary` is the plain `metrics.summarize` output. `reported_summary` is what `summary.json` holds under `"summary"`: the same, except each group's `n_single_digit` is the true count from `exclusions.counts.single_digit` (fix (a) of qa B1), with `n_single_digit_source`. `n_spans` still counts scored spans only. |
| | `summary.json` top level | `dataset, n_results, leak_threshold, git_commit, git_dirty, eps, eps_dec, n_resamples, seed, summary, exclusions, prior_check, fleurs_report_gate, timing` |
| | counted exclusions | `exclusions.counts[reason][format or "n/a"]` plus `overall`, for `single_digit` (never scored), `latin_adjacent` (scored), `approximation` (`"n/a"`), `vocab_skip`, `decoder_too_long` (a main candidate over the decoder limit: span excluded, run continues), `candidate_error`, `clip_error` (more than `max_clip_errors` stops the run with `RuntimeError`), `bpe_cross` (scored), `tv_arabic_digits` (scored). `exclusions.clips` holds the clip counts. A variant over the limit keeps its CTC values with empty decoder fields (`n_variant_decoder_too_long`). |
| | run manifest (`extra`) | `git_dirty, dataset, data_meta, weights` (per repo: `file, revision, sha256` copied from the `hf download` record, lead decision on qa N3), `constants` (`EPS, EPS_DEC, LEAK_THRESHOLD, PRIOR_GAP_POINTS, BOOTSTRAP_SEED, N_BOOTSTRAP, CI_LEVEL, MAX_CLIP_SECONDS, MIN_DECODER_SPANS_FOR_CI`), `n_resamples, bootstrap_seed, device, dtype, selection, exclusion_counts, prior_check_flag, fleurs_report_gate, created_unix`. `dropped_clip_ids` comes from `<dataset>.meta.json`. 0009 dec. 5 (proposed by qa): also `torch_version, cuda_version, gpu_name, tf32` from `align.model.torch_provenance(model.device)`. |
| | prior check and FLEURS gate | TVSpeech: `summary.json` `prior_check` = `metrics.prior_check` plus `by_format` and `stop` (`flag is not False`); a STOP is logged. An undefined check (`flag` None) is a STOP (lead decision on qa N1). FLEURS (dataset name starting `fleurs`): `fleurs_report_gate.reportable` is True only when `prior_check_summary` is the `summary.json` of a full TVSpeech run (`n_selected == n_manifest`) whose `prior_check.flag` is False (lead decision 3), and whose `eps`, `eps_dec`, `leak_threshold` and `git_commit` equal this run's (lead decision on qa N2; `git_dirty` is recorded, not compared). Gate keys: `tvspeech_summary, prior_check_flag, gap_points, full_tvspeech_run, tvspeech_n_selected, tvspeech_n_manifest, tvspeech_n_error` (clip errors are shown, not blocking; qa N4), `settings_match, settings_mismatches` (`{key: {"tvspeech", "this_run"}}`), `reportable, reason`. |
| | `main` | `(argv) -> int`. `--manifest`, `--out` (required), `--data-root`, `--clip-id` (repeatable), `--limit`, `--prior-check-summary`, `--overwrite`. Returns 3 on a TVSpeech STOP, else 0. |
| `eval.winners` (0008, proposed by qa in Phase A; replaces the 0007 rows below) | `export_winners` | `(run_dir, manifest, out, *, overwrite=False) -> Path`. Reads `scores.jsonl`, `exclusions.jsonl`, `summary.json`, `run_manifest.json` from `run_dir` and the clip manifest; writes only `out` (tmp file, then rename) and returns its path. One JSON line per clip in manifest order: every manifest clip when the run's `exclusions.clips.n_selected` equals the manifest's clip count, otherwise only the clips in the run files, i.e. whose id appears in `scores.jsonl` or `exclusions.jsonl` (0008 dec. 5, cl. 2). Clip fields: `dataset, clip_id, duration (round(duration_s, 3)), text, source_text (prenormalize(transcript)), status ("clear"/"unclear"/"no_numbers"), unclear_spans (span ids, span order), spans`. Span fields: `span_id, format, span_text, span_start, span_duration (seconds from W by frames_to_seconds, 3 decimals; null for single_digit and excluded), status ("winner"/"tie"/"excluded"/"single_digit"), reading ("digit"/"cardinal"/null), reading_text (what went into text), reason, scorer, delta, threshold, latin_adjacent, digit_leak, bpe_cross, variant_best, best_variant, best_variant_text`. `ValueError` for an `out` equal to or inside `run_dir` (resolved, checked first), for eps or eps_dec absent, null or unequal, for a manifest of another dataset or whose sha256 is not the one recorded in `run_manifest.json`, and for a span text that differs from the run's `span_text` or a span the run files lack (cl. 2). A single-digit span: `reading_text` is `make_candidates`' reading with its unit; `reading` and `reason` null; `latin_adjacent` the detected value; score, timing, variant fields, `digit_leak` and `bpe_cross` null (cl. 1, 3). `FileExistsError` for an existing `out` without `overwrite`. Nothing is written when it refuses. |
| | `main` | `(argv) -> int`. `--run`, `--manifest`, `--out` (all required), `--overwrite`. Returns 0. After writing, shows the clip counts by status, up to 20 unclear clips with their span ids and reasons, the output path, and says so for a partial run. `python -m masked_asr_alignment.eval.winners` runs it. |
| `eval.winners` (0007, retired by 0008) | `export_winners` | `(run_dir, out, *, overwrite=False) -> Path`. Reads `scores.jsonl`, `exclusions.jsonl`, `summary.json`, `run_manifest.json` from `run_dir`; writes only `out` (tmp file, then rename) and returns its path. One JSON line per span: scored spans in record order, then the excluded spans in exclusions.jsonl order. Fields: `dataset, clip_id, span_id, format, span_text, value, status ("winner"/"tie"/"excluded"), winner ("digit"/"cardinal"/null), winner_text, winner_reading, digit_text, cardinal_text, scorer, delta, threshold, latin_adjacent, digit_leak, bpe_cross (span level, `span_bpe_cross`), multi_span, variant_best, best_variant (the variant's reading name), best_variant_text, reason`. `ValueError` for an `out` equal to or inside `run_dir` (resolved), checked first, and for eps or eps_dec absent, null or unequal between summary.json and run_manifest.json; `FileExistsError` for an existing `out` without `overwrite`. Nothing is written when it refuses. |
| | `main` | `(argv) -> int`. `--run`, `--out` (required), `--overwrite`. Returns 0. `python -m masked_asr_alignment.eval.winners` runs it. |

### `masked_asr_alignment.data` (data-curator)
Unchanged: `clips.drop_long_clips`, `fleurs.safe_extract`, `fleurs.check_extraction`, `tvspeech.load_tvspeech`. `clips.MAX_CLIP_SECONDS` is now `constants.MAX_CLIP_SECONDS` (qa N1 of the data build).

| Module | Name | Signature / contract |
|---|---|---|
| `data.fixtures` | `DATASET`, `READINGS`, `CASES` | `"tts_kanya"`; `("digit", "cardinal")`; `{case: (transcript, number as written, format)}` for `room20` (plain), `year2567` (date), `min20` (time). The min20 text keeps its spaces, "ใช้เวลา 20 นาที" (lead decision 4). |
| | `TtsFixture` | frozen: `clip_id, path, audio_path, transcript, truth, span_text, span_start, span_end, format, sample_rate, n_samples, duration_s, dataset, license`; `path` is absolute and `audio_path` relative to the data root; `transcript[span_start:span_end] == span_text`. `.as_clip() -> Clip` (split `fixture`). |
| | `build_tts_manifest` | `(data_dir=None) -> meta`. Checks `cases.json` against `CASES` and the wavs (only whitespace may differ, and the differences are listed), then writes `<root>/synthetic/tts_kanya/manifest.jsonl` and `manifest.meta.json` (wav sha256 values). The wavs and `cases.json` are not changed. |
| | `load_tts_fixtures` | `(data_dir=None, verify=True) -> list[TtsFixture]`. `FileNotFoundError` without a manifest; with `verify`, `ValueError` if a wav's sha256, rate or length differs. The fixture manifest is **not** a `Clip` manifest; write `[f.as_clip() ...]` with `manifest.write_manifest` to run it through `eval.run`. |
| `data.manifest` | `write_manifest_records` | `(path, records) -> int`. One JSON object per line, UTF-8 (not escaped), atomic. `write_manifest` is built on it. |
| `data.tsv_input` (0006, proposed by qa) | `DEFAULT_LICENSE`, `DEFAULT_SPLIT`, `AUDIO_DIR_NAMES` | `"unknown (user-provided)"`; `"test"`; `("audio", "matched_audio")`. |
| | `check_dataset_name` | `(name) -> name`. `ValueError` unless `[a-z0-9_]+` (full match), not `"tvspeech"`, not starting `"fleurs"`. |
| | `load_tsv_input` | `(folder, name, root, license=DEFAULT_LICENSE, split=DEFAULT_SPLIT, tsv=None, audio_dir=None) -> list[Clip]`, one per TSV line in TSV order; `clip_id` the TSV id. `tsv` and `audio_dir` are paths, a relative one taken relative to `folder`; without them, the folder's single `*.tsv` and the one of `AUDIO_DIR_NAMES` that exists. `ValueError` for: a bad name; a line without exactly 2 tab-separated fields; an empty or duplicate id (named in the message); an empty transcript (the id named); ids and `<id>.wav` files not 1:1 (the missing or extra name in the message); 2+ TSVs without `tsv`; both `audio/` and `matched_audio/` without `audio_dir`; a `folder` or resolved audio folder outside `root`. Transcript kept byte for byte, leading and trailing spaces included (no csv quoting, no strip). `audio_row` None, `audio_path` relative to `root`, `source_name` `<id>.wav`, `source_revision` the TSV sha256, rate / frames / duration from the WAV header, FLEURS-only fields and `gender` None. Writes nothing. |
| `data.build` (0006) | `build_tsv_input` | `(root, folder, name, license=..., split=..., tsv=None, audio_dir=None) -> meta`, through the existing `_summarize` (dataset `name`, `source_revision` the TSV sha256). `meta["sources"] = {"tsv": {"path": <relative to root>, "sha256": …}, "wav_sha256": {<WAV file name>: <sha256>}}` with every WAV, dropped ones included. The input folder is not changed. |
| | `main` | adds `--tsv-input FOLDER --name NAME [--license L] [--split S] [--tsv F] [--audio-dir D]`; with `--tsv-input`, only that input is built, `--name` is required, and a bad name fails with nothing written. `--dataset fleurs_th_th\|tvspeech\|all` and `BUILDERS` are unchanged. |

### Lead decisions on data (recorded 2026-11-21, Phase B of `data-curator/data-build`)
- **Manifests** live at `<data root>/interim/manifests/<dataset>.jsonl`, one record per kept clip (`Clip` fields), plus `<dataset>.meta.json`. The meta holds the source revision, licence, counts, dropped ids with durations, and the source sha256 values.
- **FLEURS spans are built on TSV column 3** (`transcript`, the raw transcription). Column 4 (`fleurs_transcription`) is kept as an extra field.
  - Measured by qa-reviewer (Phase B report N5) and accepted by research-lead:
    - Column 4 also removes `" ( ) . , ' :` and U+200B: 278 of 1,460 rows differ from `col3.lower()`.
    - The number tokens, separators included, are identical in all rows.
    - **293 rows have digits: 286 kept, 98 unique sentence ids.**
  - The lead's earlier "137" counted only the clips whose two columns differ, so it is superseded.
- **TVSpeech audio stays inside the parquet file**, addressed by `audio_row`. `audio_path` points at the parquet file relative to the data root.

## Tests

Counts are collected items, with each parametrized case counted. Total: 1147 items in 43 files.
- 261 before 0002.
- 334 after round 1.
- 348 after round 2 (+14: EVM-35 … 44 and SELF-04).
- 369 after PLAN-13/15 (+10 NORM-21 … 24, +11 MAN-01 … 10).
- 411 after the 0003 tests (+42 F3-00 … 20).
- 425 after the ที่ clarification (+14 F3-21 … 24).
- 445 after the Phase B review of the align/scoring build (+20: MOD-01 … 08, VOC-11 ×4, EMI-04 ×4, DEC-14 ×2, CON-09 and LIM-07).
- 501 now: +56 for the Phase B review of the eval build and the fixture manifest (branch `qa-reviewer/phase-b-eval-build`). That is EVM-45 ×3, 45b, 45c, 46; BOOT-09 … 11; RUN-07 … 12; RUND-01 … 21; E2E-01 … 03; FIX-01, FIX-02 ×3, FIX-03 … 12, MAN-W1/2 and DATA-12. EVM-44 keeps its assertions, and its table changed (lead decision 1).
- 509 after the re-check of fix round 1 (5800114): +8, RUND-22 … 24, RUND-25 ×3, RUND-26 and 27.
- 579 after the first 0004 round (167a856): +70 for decision 3, GRP-01 … 11 (19 items), CBOOT-01 … 12 (13), GCI-01 … 14 (24), RGRP-01 … 14 (14).
- 601 after 0004 §5 (the answers to the qa questions): +22, GRP-12 ×10, GCI-15 … 19 (8 items), RGRP-15 … 18 (4). GCI-03 … 12 and RGRP-14 were changed for the cut-off of 10 groups. On b69f3be, the 92 items for 0004 give 89 failures on missing functionality and 3 passes (GRP-08, RGRP-05, RGRP-06: guards that hold today and must keep holding).
- 610 after the Phase B review of the 0004 decision 3 build: +9 (lead decisions 1, 2 and 4 on the builder's declared deviations): RGRP-19, RGRP-20 ×4, RGRP-21 ×2, RGRP-22, RGRP-23. All pass on 707feb9.
- 653 after the first pass of the hardening round before FLEURS (lead decisions on qa notes N1–N3, 2026-11-26): GRP-12 +9 (non-ASCII digit ids), RGRP-24 ×10, RGRP-25 ×2, RGRP-26, RGRP-27 ×10, RGRP-28 ×10, RGRP-29. On 5c6ea1c (model off): 594 passed, 40 failed, 19 skipped. The 40 failures are exactly the new items that need the fix (GRP-12 ×9, RGRP-24 ×10, RGRP-27 ×10, RGRP-28 ×10, RGRP-29); RGRP-25 ×2 (controls) and RGRP-26 (a guard) pass now and must keep passing. RGRP-14 still passes on the real run folder.
- 665 after the lead's answers to the hardening questions Q1–Q3 (2026-11-26): RGRP-30 ×2 (Q3: the containment check comes before the existence check) and RGRP-31 ×10 (Q2: a setting missing from summary.json). Q1 confirmed RGRP-28 as written. On 5c6ea1c (model off): 594 passed, 52 failed, 19 skipped. The 52 failures are the 40 above plus RGRP-30 ×2 (`FileExistsError` instead of `ValueError`) and RGRP-31 ×10 (`KeyError` for an absent eps, eps_dec, n_resamples or seed; `TypeError` for a null one; no error for leak_threshold, absent or null).
- 678 after the Phase B review of the N1–N3 fix (dccb66e): RGRP-32 ×4, RGRP-33 ×2, RGRP-34 ×7 (`tests/test_eval_resummarize_paths.py`). On a merged extract of dccb66e and these tests (model off): 651 passed, 7 failed, 20 skipped (the extra skip is RUND-09, not a git checkout; a real merge gives 652 / 7 / 19); model on: 670 passed, 7 failed, 1 skipped. The 7 failures are RGRP-34 (blocking finding B1 of `docs/quality/reports/2026-11-26-evaluation-analyst-n1-n3-fix.md`); RGRP-32 and RGRP-33 pin behaviour that is safe today and must stay safe.
- 702 after the lead's answers to the Phase B questions (2026-11-26: B1 blocking; PLAN-19 and PLAN-20 decided, in this round). RGRP-33 grows from 2 to 4 ancestors, and RGRP-32 and RGRP-33 now require `ValueError` before any computation with nothing written anywhere (stricter, not looser: they used to accept `ValueError` or `OSError`, and RGRP-33 pinned only the runs area). New: RGRP-35 ×8 (PLAN-19), RGRP-36 ×12 and RGRP-37 ×2 (PLAN-20). PLAN-19 and PLAN-20 move from the planned list to these items. Counts with model off: on the base be1e70d, 594 passed, 89 failed, 19 skipped (the 52 hardening items plus all 37 in `test_eval_resummarize_paths.py`). On a merged extract of dccb66e and these tests, 645 passed, 37 failed, 20 skipped (all 37 path items fail; the extra skip is RUND-09). With a scratch reference fix (`refimpl_round1.py`), 682 passed, 20 skipped. On the merged extract of 1a7ea14 (fix round 1) and these tests: 682 passed, 20 skipped (model off); 701 passed, 1 skipped (model on).
- 703 after CON-10 (+1, was PLAN-01: the fixed ε, ε_dec and leak threshold of 0004 decisions 1 and 2). It passes on be1e70d and on 1a7ea14.
- 795 after the first 0005 round: +92 for 0005 §3 and §4 (branch `qa-reviewer/phase-a-0005`): VAR-01 … 21 (57 items, `tests/test_eval_variants.py`, 2 `data`), RVAR-00 … 04 (9, `tests/test_eval_run_variants.py`), RPT-00 … 09 (26, `tests/test_report_format.py`, 7 `data`). On the base 68dcbe4 (model off): **687 passed, 89 failed, 19 skipped**. The 89 failures are exactly the new items that need the build or the report markers:
  - 57 VAR items and RVAR-01 … 04 (8): `masked_asr_alignment.eval.variants` does not exist (`ModuleNotFoundError`), and summary.json has no `variant_best`;
  - 24 RPT items: both run reports lack the 0005 §4 markers (`### Provenance` instead of `## Provenance`; no `Run id:` / `Commit:` / `Prior check:` line; no `## Dropped clips`; the caveats in other words). evaluation-analyst adds them after the merge (0005 §4).
  - The 3 new passes are guards that must keep passing: RVAR-00 (the fake run's spans, as the expected table assumes), RPT-00 and RPT-00b (which files are run reports).
- How these were checked (scratch files in the session scratchpad, on no branch):
  - `refimpl_0005.py`, a reference for 0005 §3 loaded as a pytest plugin: all 769 items outside `test_report_format.py` pass or skip (750 passed, 19 skipped), including VAR-20 and VAR-21 on the recorded runs. It passed too under all three readings of the crossing rule that PLAN-21 then left open, because no test had the disputed case (since §6.1, VAR-22 has it, and only reading (a) passes).
  - Five mutants of it are each caught: flag at exactly the threshold (VAR-09 ×4, VAR-10 ×2 fail), beating the paired main only (10 fail), sentence CE only for span-level `bpe_cross` (VAR-07, VAR-13 ×2), a share over main + latin spans (VAR-15 ×3, VAR-20, RVAR-02 ×2), and no flag in summary.json (RVAR-01 … 04).
  - `check_reports.py` runs the RPT tests on scratch copies of both reports with the markers added: both pass; nine broken copies are each caught (a `Commit:` line before its `Run id:`, a wrong commit, a gap of 2.50, an extra and a missing dropped id, a bold caveat, a `Run id:` line with extra text, no gate run in the FLEURS report, a variant_best clip id without `.wav`, a missing caveat).
- 820 after the 0005 §6 round: +25 for the lead decisions of 0005 §6 (PLAN-21 … 23): VAR-22 ×4, VAR-23, VAR-24 ×6, VAR-25 (12 items), RVAR-05 (1), RPT-10 … 15 (12, 6 of them `data`). VAR-20 and VAR-21 also assert a skip count of 0 (stricter). On the base 68dcbe4 (model off): **687 passed, 114 failed, 19 skipped**. The 114 failures are the 89 above plus all 25 new items:
  - VAR-22 … 25 and RVAR-05 (13): `eval.variants` does not exist, and summary.json has no `variant_best`;
  - RPT-10 … 15 (12): the reports have no `## Provenance` section and no `Prior check:` line, so no `Settings:`, verdict or `sha256` line can be found.
- How these were checked (scratch, session scratchpad, on no branch):
  - `refimpl_0005.py`, updated to §6: all 782 items outside `test_report_format.py` pass or skip (763 passed, 19 skipped).
  - Five mutants, each reversing one §6 ruling, are each caught: the paired-main reading of the crossing rule (VAR-22 ×4), the pairwise reading (VAR-22 ×4), exactly the threshold as a variant win (VAR-24 ×3), no skipping of variants without a decoder score (VAR-25, RVAR-05), and counting such variants on CTC-decided spans too (VAR-25, RVAR-05).
  - `check_reports.py`: both marked-up copies, now with `Settings:`, verdict and `sha256` lines, pass every RPT item. All 18 broken copies are caught, 9 of them new: two verdict words, a wrong verdict, the settings in another order, a wrong seed, no `Settings:` line, a wrong hash, a 60-character hash, an elided hash left in Provenance, no `sha256` lines.
- 885 on the side-task branch (based on 292a002, before the 0005 build): +65 for the Phase B review of the 0005 §5 side tasks (branch `qa-reviewer/phase-b-side-tasks-2`, committed from the staged copy of the first run's review): DOCK-01 ×35, DOCK-02 ×10, DOCK-03 (3 items), DOCK-04 (14 items: 3 single, ×10 for the download patterns, 1 for secrets), DOCK-05, DOCK-06, DOCK-07 (`tests/test_docker_static.py`). On the base 292a002 (model off, no `Dockerfile`, `.dockerignore` or `animations/`): **687 passed, 114 failed, 84 skipped**. The 114 failures are the same items as at 820; all 65 DOCK items skip.
  - Results on the builders' trees, from the first run (`docs/quality/reports/2026-11-26-side-tasks-manim-docker.md` §4): on `devops-builder/docker` 64 passed, 1 skipped (DOCK-07); with the animator's `animations/` added, DOCK-07 fails (B1); with `label_constructor=Text` on a scratch copy, it passes. A scratch mutant (no `data/` or `**/.env` rule, `COPY . /app`, `USER root`) fails 6 items, as intended.
  - Re-check round 1, in a merged scratch copy of 292a002 + af1a180 + b35d5b8 + these tests (not a git checkout, so RUND-09 skips), with the main checkout's data and models: model off 751 passed, 114 failed, 20 skipped; model on (MPS) 770 passed, 114 failed, 1 skipped. All 65 DOCK items pass, and the 114 failures are the unbuilt 0005 §3/§4 items.
- 828 on main after Phase B of the 0005 build: +8 (`evaluation-analyst/variants-and-report-format` @ 3820799, branch `qa-reviewer/phase-b-0005-build`): VAR-26 ×6 (the lead accepted the builder's symmetric tie band, \|margin\| ≤ threshold, so −ε is a tie) and RPT-16 ×2 (`data`; every printed hash belongs to a local file). On a merged extract of 3820799 and these tests: model off 808 passed, 20 skipped; model on 827 passed, 1 skipped. The extra skip is RUND-09 (an extract is not a git checkout; it passes in the builder's worktree), so a real merge gives 809 / 19 and 828 / 0.
  - Mutants on scratch copies: a tie band closed at +ε only (`-thr < margin <= thr`) fails VAR-26 ×3 and nothing else; FLEURS v3 with the v2 hash `a0b60d9a…5715` put back fails RPT-16 (and RPT-14, since that line sits in Provenance); a one-character typo in the TVSpeech §1 manifest hash, outside Provenance, fails RPT-16 only.
- 893 on main at 27b5dfa: main's 828 plus the 65 DOCK items, after merging main at 12bdb66 (with the 0005 build, `animations/` and the Docker files) into `qa-reviewer/phase-b-side-tasks-2`. On the merge (model off): **874 passed, 0 failed, 19 skipped** (the 19 `model` items). All 65 DOCK items pass, because the `Dockerfile`, `.dockerignore` and `animations/` are now on main.
- 893, unchanged, after the Phase B review of the Docker verification build (branch `qa-reviewer/phase-b-verification-build`, 2026-12-02). P1–P3 were approved by the user ("P1: RUND-09 git check, P2: RPT-00 reports check, P3: DOCK skip wording"). They change no item count:
  - RUND-09 gains an environment branch: with no `git` binary and no `.git` in the tree, it asserts `git_commit == "unknown"`, then skips.
  - RPT-00 skips only when the whole `docs/` is absent.
  - The DOCK-01 … 06 skip reason is reworded; the condition is unchanged.
  - Host (model off): **874 passed, 0 failed, 19 skipped**, as before.
  - In the image `masked-asr-alignment:dev` (`--network none`, these tests mounted read-only): no mounts 747 / 124 / 0 (871 items); data, models and repo tree mounted read-only 872 / 21 / 0; the same with `MASKED_ASR_RUN_MODEL=1` 891 / 2 / 0 (report `docs/quality/reports/2026-12-02-devops-builder-verification-build.md` §7).
- 913 now: +20 for the Phase B review of `manim-animator/container-font` @ ded0d28 (branch `qa-reviewer/phase-b-container-font`, base 27b5dfa; report `docs/quality/reports/2026-12-02-manim-animator-container-font.md`): ANIM-01 ×5 and ANIM-02 ×15 (`tests/test_animation_frame.py`, all `data`, with the helper `tests/_anim_frame_runner.py`). On the Mac only Verdana of the three ANIM-02 fonts is installed, so 10 items skip there; in the image Verdana is missing, so 5 skip.
  - Base 27b5dfa (this branch's worktree, a git checkout, model off): **879 passed, 5 failed, 29 skipped**. The 5 failures are ANIM-02 with Verdana; ANIM-01 passes on the Mac (Sukhumvit Set).
  - Merged extract of ded0d28 and these tests (model off): **884 passed, 0 failed, 29 skipped** (19 `model`, 10 ANIM-02 fonts not installed).
  - In the image `masked-asr-alignment:dev` (`--network none`, read-only mounts): at 27b5dfa all 15 runnable items fail (ANIM-01 with Pango's default, ANIM-02 with Waree and DejaVu Serif); at ded0d28 all 15 pass.
  - Without the extracted animation JSON all 20 skip.
  - The ANIM items are independent of P1–P3: `qa-reviewer/phase-b-verification-build` @ 9ff642c was merged into this branch with no change to either side's tests (catalog text only).
  - Final re-check before the merge gate (2026-12-02, report `docs/quality/reports/2026-12-02-final-recheck-merge-gate.md`): a scratch clone of 27b5dfa, plus the user's listening list (blob e4779910…), plus the six gate branches merged with `--no-ff` (this branch at eb3a633), a git checkout, with the main checkout's data, models and animation JSON, model off: **913 items, 884 passed, 0 failed, 29 skipped** (19 `model`, 10 ANIM-02 Waree and DejaVu Serif). In the image, docker.md's ANIM recipe as written: 15 passed, 5 skipped (Verdana).
- 952 after the first 0006 Phase A commit (86f3342): +39 for 0006 Phase A (branch `qa-reviewer/phase-a-0006-tsv-input`, base b636378): TSV-01 … 23 in `tests/test_data_tsv_input.py` (TSV-02 ×9, TSV-03 ×4, TSV-06 ×2, TSV-11 ×2, TSV-20 ×4; TSV-23 `data`). On the base (worktree, model off): **887 passed, 36 failed, 29 skipped**.
  - 34 failures are the new items that need the build (`ModuleNotFoundError` for `data.tsv_input`, or `SystemExit` from the unknown `--tsv-input` option).
  - 5 new items pass now: TSV-21 (a guard that must keep passing) and TSV-20 ×4 (today only because `--tsv-input` is an unknown option; after the build they check the name rule and the required `--name`).
  - 2 failures are not from this branch: MAN-07 and MAN-08 (`tests/test_data_manifests.py`) fail with `FileNotFoundError` because `data/raw/fleurs_th_th/.cache/` and `data/raw/tvspeech/.cache/` (the `hf download` metadata) are no longer in the main checkout's data folder (both folders' mtimes are 2026-12-03 09:50). They passed in the 913-item count.
  - Checked with a scratch reference (`refimpl_0006.py`, loaded as a pytest plugin, session scratchpad, on no branch): all 39 TSV items pass, TSV-23 included on the real folder (8,305 clips, 10.71 h, 0 dropped).
- 957 now: +5 for the lead decisions on the 0006 Phase A questions (2026-12-03; PLAN-24 … 26 closed, plus the data-root rule): TSV-24, TSV-25, TSV-26, TSV-27 ×2. On the base (model off): **887 passed, 41 failed, 29 skipped**; the 41 failures are the 34 above, the 5 new items (`ModuleNotFoundError`) and MAN-07/08. The scratch reference, updated to the decisions, passes all 44 TSV items. MAN-07/08 go to the user (lead decision 5); the tests are unchanged.
- 984 now: +27 for 0007 Phase A (branch `qa-reviewer/phase-a-0007-winners`, base d6940b7): WIN-01 … 18 in `tests/test_eval_winners.py` (WIN-04 ×2, WIN-06 ×2, WIN-12 ×3, WIN-14 ×6; WIN-18 `data`). Lean round at the user's request: only the new file was run, plus a collection check of the suite (984 collected). Without the module all 27 fail (`ModuleNotFoundError`). With a scratch stand-in loaded as a pytest plugin (`refimpl_winners.py`, session scratchpad, not committed) 26 pass, WIN-18 included on the recorded TVSpeech run; WIN-16 fails there only because a plugin is not importable by `python -m`.
- 1006 now: 0008 Phase A (branch `qa-reviewer/phase-a-0008-winners-by-clip`, base c09055f) rewrites `tests/test_eval_winners.py` for the per-clip file: the 27 WIN items (0007) are retired and replaced by 49 WINC items, WINC-01 … 32 (WINC-06 ×2, WINC-07 ×2, WINC-13 ×5, WINC-21 ×4, WINC-22 ×2, WINC-23 ×3, WINC-25 ×6; WINC-32 `data`), so +22. Lean round at the user's request: only the rewritten file was run, plus a collection check of the suite (1006 collected). Against the per-span build on the base all 49 fail (27 failed, 22 errors: the shared fixture calls the new signature). With a scratch stand-in loaded as a pytest plugin (`refimpl_winners_clip.py`, session scratchpad, not committed) 48 pass, WINC-32 included on the recorded TVSpeech run; WINC-27 fails there only because a plugin is not importable by `python -m`.
- 1011 now: +5 for the lead's "Clarifications after qa Phase A" in 0008: WINC-33, WINC-34, WINC-35, WINC-36 ×2. Against the per-span build all 54 items fail (31 failed, 23 errors); with the updated scratch stand-in 53 pass (WINC-27 as above). The `single_digit_mismatch` case of cl. 1 is not tested: it cannot be built without faking `make_candidates`.
- 1011 still (2026-12-08, branch `qa-reviewer/phase-b-optional-manim`, Phase B of `devops-builder/optional-manim`): no item added or removed. Manim became the optional `animations` extra; user's decision, 2026-12-08: "Skip without manim (Recommended)". `tests/test_animation_frame.py` now skips all 20 ANIM items when `manim` is not installed (a `skipif` on `importlib.util.find_spec("manim")`, reason names the extra), and ANIM-02 skips with "manimpango is not installed" instead of "font … not installed" if `manimpango` is missing. With the extra: **982 passed, 29 skipped, 0 failed**, unchanged. Without it (scratch copy, not a git checkout, data paths set): **971 passed, 40 skipped, 0 failed** (20 ANIM, 19 `model`, RUND-09). Report `docs/quality/reports/2026-12-08-devops-builder-optional-manim.md`.
- 1138 now: +127 for 0009 Phase A (branch `qa-reviewer/phase-a-0009-cuda`, base 67184c2, 2026-12-09): six new files, DEV/TF32 54, PROV 11, PKG 18, DOCK-08 … 10 and CDK 24, CDOC 5, SMK 3 (`model`), plus SELF-05/06 12 in `test_helpers_selfcheck.py`. MOD-08 changed (same item). On the base, `uv sync --frozen --extra animations`, model off: **1017 passed, 66 failed, 55 skipped**. The old 1011 items are unchanged (982 passed, 29 skipped). Of the 127 new items:
  - 66 fail as intended, on missing functionality: DEV and TF32 (39: no `DEVICE_ENV`, `configure_fp32_numerics`; `device()` ignores the env and CUDA), PROV (11: no `torch_provenance`, no manifest keys), PKG (13: no `cuda` extra, index, conflict or CUDA build; `uv export --extra cuda` fails), CDOC-01 … 03 (3);
  - 35 pass now and must keep passing: SELF-05/06 (12), TF32-04 (10), DEV-01 ×2, DEV-02, DEV-03 ×1, DEV-08 ×1 (the MPS and CPU paths), PKG-06 ×2, PKG-09 ×2, PKG-11[default], DOCK-08 … 10;
  - 26 skip: CDK-01 … 12 and CDOC-04/05 (23, "definition of done … step 5": no CUDA target yet) and SMK-01 … 03 (3, model off).
  - With `MASKED_ASR_RUN_MODEL=1` on MPS: MOD-06 … 08 and SMK-01 pass; SMK-02 (cuDNN TF32 still on) and SMK-03 (no `torch_version`) fail as intended. With `MASKED_ASR_DEVICE=cuda` added, all 22 `model` items skip with "MASKED_ASR_DEVICE=cuda requested, but CUDA is not available here (torch 2.15.0, torch.version.cuda=None; …)".
  - The scratch stand-in and the mutants are under "0009: CUDA GPU support" below; with the stand-in, the model items above also pass on MPS and, for SMK-01/02 and MOD-08, with `MASKED_ASR_DEVICE=cpu`.
- 1147 now: +9 for the Phase B review of `alignment-engineer/cuda-device` @ cb5a3d7 (branch `qa-reviewer/phase-b-cuda-device`, base a4520e0; report `docs/quality/reports/2026-12-09-alignment-engineer-cuda-device.md`): DEV-05 +6 (`cuda:01`, `cuda:00`, `cuda:๑`, `cuda:١`, `"cuda\n"`, `"cpu\n"`) and SELF-05 +3. The `model` gate in `tests/conftest.py` now uses `device()`'s exact rule (`fullmatch`, ASCII digits, no leading zero) instead of `^…(\d+)…$`; it skips fewer values, never more. On cb5a3d7 (builder worktree, model off, the 1138 items): **1069 passed, 14 failed, 55 skipped**; the 14 are PKG ×13 and CDOC-01 (devops step 2). With this branch's tests (scratch extract; a git checkout gives one skip fewer, RUND-09): 1078 / 14 / 55. Model on: 22 passed on MPS and with `MASKED_ASR_DEVICE=cpu`; 22 skipped with `MASKED_ASR_DEVICE=cuda`.
  The 43 file rows below sum to 1147.
- −1 (2026-12-10, branch `qa-reviewer/cuda-lock-tests`, base 868d079; 0009 Clarifications 10 and 11): `test_cuda_packaging.py` 18 → 17 items (PKG-01 … 12 for the `cuda/` sub-project; PKG-10 and PKG-11 lose their `--extra cuda` cases, PKG-12 is new). Lean round, static only: the four changed files plus the DOCK guards (`test_docker_static.py`, `test_docker_cuda_static.py`) and `test_helpers_selfcheck.py`. On the base: **101 passed, 9 failed, 26 skipped**; the 9 are PKG-05, 07 ×2, 08 ×2, 10, 12 (no `cuda/`) and CDOC-01/02 (README still has the `--extra cuda` / root-env commands). Against a scratch copy of the delivered `devops-builder/cuda-lock` @ 4a4f75c layout: all pass (CDK skip, no CUDA target).

| File | Module | Items | Change for 0002 |
|---|---|---|---|
| `test_numbers_normalize.py` | numbers.normalize | 53 (1 `data`) | +7; +10 for PLAN-15 (0002 cl. 17) |
| `test_numbers_spans.py` | numbers.spans | 35 | +7 (SPAN-05 rewritten) |
| `test_numbers_candidates.py` | numbers.candidates | 51 | +7 |
| `test_numbers_recover.py` | TVSpeech recovery | 14 | +1 |
| `test_numbers_0003.py` | numbers (0003 span rules) | 56 | new (0003 decisions 1–6 and the lead clarifications; +14 for the ที่ rule) |
| `test_align_vocab.py` | align.vocab | 20 (3 `model`) | +4 VOC-11 |
| `test_align_model.py` | align.model | 8 (3 `model`) | new (MOD-01 … 08) |
| `test_align_ctc.py` | align.ctc | 12 | — |
| `test_align_window.py` | align.window | 12 | — |
| `test_align_emissions.py` | align.emissions | 8 (all `model`) | new; +4 EMI-04 |
| `test_scoring_span_score.py` | scoring.span_score | 21 | +2 |
| `test_scoring_decoder_score.py` | scoring.decoder_score | 19 (2 `model`) | new; +2 DEC-14 |
| `test_eval_metrics.py` | eval.metrics | 65 | rewritten (was 25); +10 in round 2; +6 EVM-45/46 (cl. 14) |
| `test_eval_bootstrap.py` | eval.bootstrap | 11 | +3 BOOT-09 … 11 (cl. 14) |
| `test_eval_run_io.py` | eval.run_io | 13 | +2 (RUN-03 parametrized); +6 RUN-07 … 12 (PLAN-16) |
| `test_eval_run.py` | eval.run, fake model | 29 | new (RUND-01 … 21); +8 RUND-22 … 27 (fix round 1) |
| `test_eval_run_model.py` | eval.run end to end | 3 (all `model`; 2 `synthetic`, 1 `data`) | new (E2E-01 … 03; E2E-01 is PLAN-03) |
| `test_eval_groups.py` | eval.groups (0004 §3, §5.2) | 39 (2 `data`) | new (GRP-01 … 12); +9 GRP-12 cases (lead decision N3) |
| `test_eval_cluster_bootstrap.py` | eval.bootstrap, cluster bootstrap (0004 dec. 3) | 13 | new (CBOOT-01 … 12) |
| `test_eval_group_ci.py` | eval.metrics.group_cis (0004 dec. 3, §3 (b), §5.1) | 31 | new (GCI-01 … 19) |
| `test_eval_run_groups.py` | eval.run group CI, eval.resummarize | 18 (1 `data`) | new (RGRP-01 … 18). In `test_eval_run.py`, `Fake.manifest` now gives FLEURS clips a `fleurs_sentence_id` (default `sent-<clip_id>`), as the real manifest has, and the fake TVSpeech ids follow the real pattern (§5.2). No assertion changed meaning. |
| `test_eval_group_ci_lead_decisions.py` | eval.resummarize, eval.run (0004 dec. 3 lead decisions 1, 2, 4) | 9 | new (RGRP-19 … 23, Phase B) |
| `test_eval_resummarize_hardening.py` | eval.resummarize, eval.run (lead decisions on qa notes N1–N3 and questions Q1–Q3) | 46 | new (RGRP-24 … 31, hardening round) |
| `test_eval_resummarize_paths.py` | eval.resummarize, `out` paths outside run_dir that are its ancestors or pass through it (0004 consequences, step 4) | 37 | new (RGRP-32 … 37, Phase B of the N1–N3 fix and the lead's answers on B1, PLAN-19, PLAN-20) |
| `test_eval_variants.py` | eval.variants (0005 §3, §6) | 75 (2 `data`) | new (VAR-01 … 26) |
| `test_eval_run_variants.py` | eval.run, summary.json `variant_best` (0005 §3.2, §6.2), fake model | 10 | new (RVAR-00 … 05) |
| `test_report_format.py` | docs/reports/*-run.md markers (0005 §4, §6.5) | 40 (15 `data`) | new (RPT-00 … 16; PROP-10a–e, PROP-08b) |
| `test_docker_static.py` | `Dockerfile`, `.dockerignore`, `animations/` (0005 §5, static; no Docker daemon) | 65 (all skip without the `Dockerfile` and `.dockerignore`) | new (DOCK-01 … 07, Phase B of the side tasks) |
| `test_animation_frame.py` | `animations/` scenes, Manim dry run (0005 §5; Phase B of `manim-animator/container-font`) | 20 (all `data`; all skip without `manim` (the `animations` extra) or without `media/animation_data`; ANIM-02 skips per font not installed) | new (ANIM-01, ANIM-02) |
| `test_data_fixtures.py` | data.fixtures, data.manifest | 17 (2 `synthetic`) | new (FIX-01 … 12, MAN-W1/2, DATA-12) |
| `test_constants.py` | constants | 10 | +2; +1 CON-09; +1 CON-10 (was PLAN-01) |
| `test_data_loading.py` | data.* | 13 (2 `data`) | — |
| `test_data_manifests.py` | built data vs raw sources | 11 (all `data`) | new (PLAN-13) |
| `test_data_tsv_input.py` | data.tsv_input, data.build TSV input (0006 dec. 2–4) | 44 (1 `data`) | new (TSV-01 … 27) |
| `test_eval_winners.py` | eval.winners, the per-clip winners file (0008; was the per-span file of 0007) | 54 (1 `data`) | new (WIN-01 … 18, 27 items); rewritten for 0008 (WINC-01 … 36; WIN-01 … 18 retired) |
| `test_project_limits.py` | all of src/ (static) | 22 | +1 LIM-07; LIM-03 allows `torch.load(..., weights_only=True)` in `align/edge_convert.py` only (0010 cl. 11) |
| `test_helpers_selfcheck.py` | test oracles and the `model` gate | 22 | +4 in round 2 (SELF-04); +12 SELF-05/06 (0009 dec. 9); +3 SELF-05 (0009 Phase B) |
| `test_cuda_device.py` | align.model device selection and numerics, align.emissions CUDA sync (0009 dec. 2, 3) | 60 | new (DEV-00 … 08, TF32-01 … 04); +6 DEV-05 (0009 Phase B) |
| `test_cuda_provenance.py` | align.model `torch_provenance`, run_manifest.json device provenance, fake model (0009 dec. 5) | 11 | new (PROV-01 … 06) |
| `test_cuda_packaging.py` | root and `cuda/` pyproject.toml and uv.lock; `uv export --frozen` (0009 dec. 1, Cl. 10, 11) | 17 | new (PKG-01 … 11); rewritten for the `cuda/` sub-project, +PKG-12 (0009 Cl. 10, 11) |
| `test_docker_cuda_static.py` | the CPU image unchanged, the CUDA image (0009 dec. 7, static) | 24 (21 CDK skip without a CUDA target) | new (DOCK-08 … 10, CDK-01 … 12) |
| `test_cuda_docs.py` | README and docker.md commands (0009 dec. 1, 7, 9) | 5 (2 skip without a CUDA target) | new (CDOC-01 … 05) |
| `test_cuda_model_smoke.py` | the `model` tests on the selected device (0009 dec. 9) | 3 (all `model`; 1 `synthetic`) | new (SMK-01 … 03) |

### numbers.normalize (§3; 0002 cl. 3–4)
| ID | Checks | Spec | Status |
|---|---|---|---|
| NORM-01 | ํ+า folds to ำ | §3.1 | active |
| NORM-02 | ๐–๙ → 0–9 | §3.1 | active |
| NORM-03 | Thai digits inside text become Arabic | §3.1 | active |
| NORM-04 | ฌ and ฯ do not survive; the output is in the vocabulary | §3.1 | active |
| NORM-05 | ๆ repeats the previous word | §3.2 | active |
| NORM-06 | no ๆ survives | §3.2 | active |
| NORM-07 | พ.ศ. → พุทธศักราช | §3.3 | active |
| NORM-08 | ค.ศ. → คริสต์ศักราช | §3.3 | active |
| NORM-09 | punctuation outside spans is stripped | §3.4 | active |
| NORM-10 | each punctuation mark is stripped | §3.4 | active |
| NORM-11 | spaces are removed | §3.5 | active |
| NORM-12 | `prenormalize` keeps spaces | §3.5, §4 | active |
| NORM-13 | number-free sentences end up in the vocabulary | §3.6 | active |
| NORM-14 | `finalize_target` is idempotent | §3.4–3.5 | active |
| NORM-15 | `prenormalize` leaves Arabic digits alone | §3.1, §4 | active |
| NORM-16 | ฌ → ช | 0002 cl. 4 | active |
| NORM-17 | กรุงเทพฯ → กรุงเทพมหานคร | 0002 cl. 4 | active |
| NORM-18 | ฯ that is not in the table is dropped | 0002 cl. 4 | active |
| NORM-19 | Latin words are removed from the target | 0002 cl. 3 | active |
| NORM-20 | `prenormalize` keeps Latin words for the flag | 0002 cl. 3 | active |
| NORM-21 (×4) | `finalize_target` removes U+200B, U+200C, U+200D and U+FEFF | 0002 cl. 17 | active |
| NORM-22 (×4) | each zero-width character is removed by the whole normalizer, mixed with spaces, ๆ and punctuation | 0002 cl. 17 | active |
| NORM-23 | ๆ after U+200B repeats the word, not the zero-width character | 0002 cl. 17, §3.2 | active |
| NORM-24 | the 9 kept FLEURS clips with U+200B normalize into the vocabulary and pass §3.6. They have no digits, so the whole transcript is the target; 3 contain the Latin word "AI". (`data`) | 0002 cl. 17, §3.6 | active |

### numbers.spans (§3.7, §4; 0002 cl. 1, 3, 4)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SPAN-01 | the `FORMATS` constant | §4 | active |
| SPAN-02 | price, time, and date spans with their unit words | §4 | active |
| SPAN-03 | a price span is exactly the number plus บาท | §4 | active |
| SPAN-04 | a phone span | §4 | active |
| SPAN-05 | "15 มกราคม 2567" is **two** date spans (values 15 and 2567); the month is in exactly one; both are `multi_span` | 0002 cl. 1 | active (rewritten) |
| SPAN-06 | a year after พ.ศ. is a date span | §3.3, §4 | active |
| SPAN-07 | a plain number | §4 | active |
| SPAN-08 | spans written in Thai digits | §3.1 | active |
| SPAN-09 | a phone number in Thai digits | §3.1 | active |
| SPAN-10 | offsets point at the span text | §4 | active |
| SPAN-11 | spans are sorted and disjoint | §4 | active |
| SPAN-12 | detected spans have no label | §2 | active |
| SPAN-13 | no number means no span | §4 | active |
| SPAN-14 | `latin_adjacent` is set when a Latin word sits directly before or after the span | §3.7 | active |
| SPAN-15 | `latin_adjacent` is clear with no Latin word | §3.7 | active |
| SPAN-16 | `latin_adjacent` is clear when the Latin word is far away | §3.7 | active |
| SPAN-17 | one Thai word between the span and the Latin word means not adjacent, on either side and after the unit word | 0002 cl. 3 | active |
| SPAN-18 | the `multi_span` flag | 0002 cl. 1 | active |
| SPAN-19 | the `single_digit` flag | 0002 cl. 4 | active |

### numbers.candidates (§3.4–3.6, §4; 0002 cl. 1, 3, 4)
| ID | Checks | Spec | Status |
|---|---|---|---|
| CAND-01 … CAND-12 | as before (digit table, main pair, hand-written targets, offsets, context, vocabulary, phone ศูนย์, โอ and สิบโมง variants, `num_to_thaiword`) | §3–4 | active |
| CAND-13 | with several spans in FLEURS, the other span is written as cardinal in both candidates | 0002 cl. 1 | active |
| CAND-14 | with several spans in TVSpeech, the other span is kept as transcribed | 0002 cl. 1 | active |
| CAND-15 | the day and the year are scored separately; the other one is cardinal in the context | 0002 cl. 1 | active |
| CAND-16 | the phone cardinal reads each group, with a leading 0 → ศูนย์ (dash and space forms) | 0002 cl. 4 | active |
| CAND-17 | Latin words are removed from the candidates; the clip is kept; targets are in the vocabulary | 0002 cl. 3 | active |
| CAND-18 | a single-digit span has identical main readings | 0002 cl. 4 | active |

### numbers recovery (§4)
| ID | Checks | Spec | Status |
|---|---|---|---|
| REC-01 … REC-05 | as before | §2, §4 | active |
| REC-06 | two recovered spans keep their own labels; both are `multi_span` | 0002 cl. 1 | active |

### numbers: 0003 span rules (`tests/test_numbers_0003.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| F3-00 | `spoken_approximations` and `tv_arabic_digits` are exported from `numbers` | 0003 dec. 3–4 | active |
| F3-01 (×2) | "N ปี" after the number is `plain`, with ปี in the span | dec. 1 | active |
| F3-02 (×4) | ปี before the number, พ.ศ., a month name, and วันที่ N stay `date` | dec. 1, lead clarification | active |
| F3-03 | a recovered age (ยี่สิบเก้าปี) is `plain` | dec. 1 | active |
| F3-04 (×3) | the clock main pair for 08:30 น. / 08.30 นาฬิกา / 08:30 นาฬิกา: digit ศูนย์แปดจุดสามศูนย์นาฬิกา, cardinal แปดนาฬิกาสามสิบนาที | dec. 2 | active |
| F3-05 | the minute is omitted at 00 (สิบนาฬิกา) | dec. 2 | active |
| F3-06 | with no written unit, the digit reading has no นาฬิกา (23:35) | dec. 2 | active |
| F3-07 | ":" is read as จุด | lead clarification | active |
| F3-08 | the โมง and จุด forms are variants, never main | dec. 2 | active |
| F3-09 (×3) | the `tv_arabic_digits` flag, including for Thai digits after prenormalize | dec. 3 | active |
| F3-10 | Arabic digits stay as transcribed in every candidate | dec. 3 | active |
| F3-11 | สามสี่ is not a span; `spoken_approximations` returns its offsets | dec. 4 | active |
| F3-12 (×3) | after ปี, a month name or an era word, the pair is one digit-read date (67, 34, 23) | dec. 4 | active |
| F3-13 | after วันที่, the pair is one digit-read date (วันที่สองสาม = 23) | dec. 4 | active (failed on 862d973: newmm splits วัน\|ที่สอง\|สาม; passes on cd2ace2) |
| F3-14 | a day after วันที่ is not split by an ordinal token (วันที่สามสิบเอ็ดธันวาคม = 31) | lead clarification "วันที่ N stays date" | active (failed on 862d973 with 11; passes on cd2ace2) |
| F3-15 | a single-digit day after วันที่ is detected and flagged `single_digit` (real TVSpeech case) | dec. 4, 0002 cl. 4 | active (failed on 862d973 with no span; passes on cd2ace2) |
| F3-16 | an approximation stays as transcribed context | dec. 4 | active |
| F3-17 (×5) | a bare 4-digit year is a date only with no unit, classifier, % or comma after it | dec. 5 | active |
| F3-18 (×7) | ดอลลาร์, ยูโร, เยน, ปอนด์, ฟรังก์, หยวน and เหรียญสหรัฐ are `price` | dec. 6 | active |
| F3-19 (×2) | เหรียญ alone (medals) is not a price | dec. 6 | active |
| F3-20 | ½ and ¾ are not spans and survive normalization, so §3.6 skips the clip | dec. 6 | active |
| F3-21 (×3) | ที่ is split off a glued number word, and the word joins the following run unless a space separates them: อยู่ที่สี่พันเหรียญ = 4000; ปีที่สี่ สิบล้าน = 4 and 10,000,000; อยู่ที่หนึ่งจุดสามหนึ่ง = 1.31 (single-digit) | lead clarification "ที่ glued to a number word" | active |
| F3-22 (×2) | ordinals after ปีที่ and ครั้งที่ are `plain` (ปีที่สามสิบ = 30, ครั้งที่สามสิบห้า = 35) | lead clarification "Ordinals after ปีที่ and ครั้งที่" | active |
| F3-23 (×6) | regression guard: สามารถ, สี่แยก, หกล้ม, ห้าม, เก้าอี้ and สองแง่สองง่าม after ที่ are not numbers | lead clarification "ที่ glued …" | active |
| F3-24 (×3) | ที่ inside a word (เจ้าหน้าที่, สถานที่, ได้ที่หนึ่ง) yields only single-digit spans, which are left out | lead clarification "ที่ glued …", 0002 cl. 4 | active |

### align.vocab, align.ctc, align.window
VOC-01 … VOC-10, CTC-01 … CTC-11 and WIN-01 … WIN-10 are unchanged and `active`. WIN-03 (W ends at the clip's real last frame) now has its rule confirmed by 0002 cl. 5.

| ID | Checks | Spec | Status |
|---|---|---|---|
| VOC-11 (×4) | `encode_target` raises `VocabError` on a space, tab or newline anywhere in the target, although " " is a head symbol | §3.5, lead answer 4 | active |

### align.model (`tests/test_align_model.py`; lead answer 3)
| ID | Checks | Spec | Status |
|---|---|---|---|
| MOD-01 | `models_dir()` reads `MASKED_ASR_MODELS_DIR` | 0002 cl. 11 | active |
| MOD-02 | a missing env folder raises `FileNotFoundError` | 0002 cl. 11 | active |
| MOD-03 | `head_symbols()` accepts a file whose download metadata names the pinned head revision (fake models folder) | 0000 pinned revisions | active |
| MOD-04 | `head_symbols()` refuses a file downloaded at another commit (`RuntimeError`) | 0000 | active |
| MOD-05 | `head_symbols()` refuses a file with no download record | 0000 | active |
| MOD-06 | `head_symbols()` on the real head equals the 80 symbols (`model`) | §3 | active |
| MOD-07 | `load_tokenizer()` is a fast tokenizer that knows `<\|th\|>` (`model`) | 0002 ch. 3 | active |
| MOD-08 | `load_model_a()` is cached, the symbols are right, `proj_out` is tied to the decoder embedding, and the whisper and head weights are fp32 (`model`) | §5.1, 0002 ch. 3 | active (replaces PLAN-14) |

### align.emissions (§5.1; 0002 cl. 5–6), all `model`
| ID | Checks | Spec | Status |
|---|---|---|---|
| EMI-01 | T equals `n_clip_frames` (1 s → 50, 2 s → 100), not 1500: the padding is cropped | §5.1, 0002 cl. 5 | active |
| EMI-02 | fp32, finite, each frame is a log-softmax | §5.1 | active |
| EMI-03 | audio over 30 s raises `ValueError` | §2 | active |
| EMI-04 (×4) | for lengths that aren't whole frames (1.013 s, 7.777 s, 29.99 s) and for exactly 30 s, T equals `n_clip_frames` and is ≤ 1500 | §5.1, 0002 cl. 5 | active |

### scoring.span_score (§5.3–§7; 0002 cl. 5)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SCO-01 … SCO-17 | as before | §5–7 | active |
| SCO-18 | a variant whose own window would be (3,5) is scored on the main pair's W (2,5) | 0002 cl. 5 | active |
| SCO-19 | a variant never changes the main W | 0002 cl. 5 | active |

### scoring.decoder_score (0002 changes 2–5)
| ID | Checks | Spec | Status |
|---|---|---|---|
| DEC-01 | span tokens are the tokens that overlap the span; touching the span at an edge does not count | ch. 2 | active |
| DEC-02 | hand-computed summed span CE (main), mean per token, and sentence CE | ch. 2 | active |
| DEC-03 | a token crossing the left or right edge sets `bpe_cross` | ch. 4 | active |
| DEC-04 | prior-subtracted score = span CE − span CE on silence | ch. 2 | active |
| DEC-05 | a length mismatch raises | — | active |
| DEC-06 | ΔDEC = CE(digit) − CE(cardinal); positive means cardinal | ch. 2 | active |
| DEC-07 | with `bpe_cross`, the decision uses the sentence CE (and the result flips here) | ch. 4 | active |
| DEC-08 | ε_dec ties are strict (`EPS_DEC`) | ch. 5 | active |
| DEC-09 | `CandidateScore` decoder fields default to empty | cl. 6 | active |
| DEC-10 | `attach_decoder` fills the decoder fields and keeps the CTC values | cl. 6 | active |
| DEC-11 | `attach_decoder` refuses a different candidate | cl. 6 | active |
| DEC-12 | real tokenizer offsets are ordered and cover the text (`model`) | ch. 3 | active |
| DEC-13 | real decoder log-probs on silence: one finite value ≤ 0 per token, offsets match (`model`) | ch. 3 | active |
| DEC-14 (×2) | `decoder_delta` raises `ValueError` for swapped arguments or a variant | lead answer 4 | active |

### eval.metrics (§6, §8; 0002 ch. 1, 4–6, cl. 2)
The toy tables are hand-computed in the test docstrings.

| ID | Checks | Spec | Status |
|---|---|---|---|
| EVM-01 | the sign of Δ | §6 | active |
| EVM-02 | the strict ε tie rule | §6 | active |
| EVM-03 | sentence winner: the lower loss | §6 | active |
| EVM-04 | combined win rate on the toy table: 0.7 / 0.3 | 0002 ch. 1 | active (was 0.625) |
| EVM-05 | win rates sum to 1 | §6 | active |
| EVM-06 | all ties (CTC and decoder) give 0.5 / 0.5 | §6, ch. 5 | active |
| EVM-07 | digit_leak spans are scored, not dropped (0.7 with them, 0.625 without) | 0002 ch. 1 | active (was "excluded") |
| EVM-08 | mean CTC Δ 0.09; mean ΔDEC 4.0 | §8, ch. 1 | active |
| EVM-09 | span-vs-sentence agreement 2/3, `[(c3, s4)]` | §6 | active |
| EVM-10 | all agree | §6 | active |
| EVM-11 | flip share 3/5: no ε on the per-character winner; main ties and latin_adjacent spans excluded | cl. 2 | active |
| EVM-12 | silver accuracy 0.75 using each span's scorer, with the exclusions | cl. 2, ch. 1 | active |
| EVM-13 | `summarize` keys | §8 | active |
| EVM-14 | counts per format and overall: spans, digit_leak, latin, single-digit, multi_span, ties, bpe_cross | §8, ch. 4, cl. 2/4 | active |
| EVM-15 | combined and per-scorer win rates per format and overall | ch. 1 | active |
| EVM-16 | CIs are present and ordered | §8 | active |
| EVM-17 | disagreements listed with clip ids | §6 | active |
| EVM-18 | reproducible with a fixed seed | §8–9 | active |
| EVM-19 | FLEURS and TVSpeech are never pooled | §8 | active |
| EVM-20 | the sign of ΔDEC | ch. 2 | active |
| EVM-21 | ΔDEC falls back to the sentence CE under `bpe_cross` | ch. 4 | active |
| EVM-22 | the strict ε_dec tie rule | ch. 5 | active |
| EVM-23 | the winner comes from the span's scorer | ch. 1 | active |
| EVM-24 | `scorer` must match `digit_leak` | ch. 1 | active |
| EVM-25 | latin_adjacent and single-digit spans are left out of the win rate | cl. 2, 4 | active |
| EVM-26 | per-scorer win rates: 0.625 (ctc), 1.0 (decoder) | ch. 1 | active |
| EVM-27 | agreement excludes ties and left-out spans | cl. 2 | active |
| EVM-28 | CTC–decoder agreement on clean spans: 2/3, `[(c1, s2)]` | ch. 1 | active |
| EVM-29 | prior check: a gap of exactly 10 points is not flagged | ch. 6 | active |
| EVM-30 | prior check: a 20-point gap is flagged | ch. 6 | active |
| EVM-31 | prior check needs labels | ch. 6 | active |
| EVM-32 | mean Δ and mean ΔDEC per format and overall | ch. 1 | active |
| EVM-33 | CTC–decoder agreement per format and overall | ch. 1 | active |
| EVM-34 | the latin_adjacent win rate is reported separately | cl. 2 | active |
| EVM-35 | decoder sentence winner: the lower decoder sentence CE | cl. 7 | active |
| EVM-36 | agreement checks a decoder-decided span against the decoder's own sentence CE (3/4; against CTC it would be 2/4) | cl. 7 | active |
| EVM-37 | decoder-decided spans vs the CTC sentence winner, reported as information: 0.0, `[(c3, s5)]` | cl. 7 | active |
| EVM-38 | CTC–decoder agreement leaves out a clean span where the decoder ties | cl. 10 | active |
| EVM-39 | decoder mean-per-token flip share is 2/4: no ε; decoder ties, latin_adjacent and CTC-decided spans excluded | cl. 10 | active |
| EVM-40 | the CTC per-character flip share ignores decoder-decided spans | cl. 10 | active |
| EVM-41 | `summarize` agreement per scorer (price 3/4, time 1, overall 5/6), plus the CTC-sentence information line | cl. 7 | active |
| EVM-42 | `bpe_cross` share over all scored spans and over decoder-decided spans | cl. 9 | active |
| EVM-43 | `summarize` reports both flip shares | cl. 10 | active |
| EVM-44 | mean CTC Δ and mean ΔDEC each have their own CI, inside their own range; never combined | cl. 8 | active. The table now has 10 clips (the 5 pairs twice), so it has 10 decoder-decided spans. The 5-span table conflicted with cl. 14 (lead decision 1, eval-build Phase B). The assertions are unchanged. |
| EVM-45 (×3) | with 1, 5 or 9 decoder-decided spans the mean ΔDEC CI is `None` and `mean_decoder_delta_ci_defined` is False; the mean and the CTC CI are still given | cl. 14 | active |
| EVM-45b | exactly 10 decoder-decided spans give a defined CI | cl. 14 | active |
| EVM-45c | a latin_adjacent decoder span does not count toward the 10 | cl. 2, 14 | active |
| EVM-46 | resamples with no decoder-decided span are skipped and counted (`mean_decoder_delta_ci_skipped`); none are skipped when every clip has one | cl. 14 | active |

Round 2 also changed `toy_table` s5 and `report_table` s8 and s9. Each gained explicit sentence losses so that the cl. 7 cross-check has hand-computed answers. EVM-01 … 34 give the same results as before.

### eval.run driver with a fake model (`tests/test_eval_run.py`)
No model and no data. The test replaces the public functions `align.model.load_model_a` / `head_symbols`, `data.audio.load_audio`, `align.emissions.clip_log_probs` and `scoring.decoder_score.token_char_offsets` / `decoder_token_logprobs`. Its emissions are uniform, so every CTC Δ is 0; a "leak" clip has digit 2 at 0.6. Its decoder uses one token per character with log p = −1, so the shorter reading wins. A fake models folder holds the two weight download records. Every output goes to `tmp_path`.

| ID | Checks | Spec | Status |
|---|---|---|---|
| RUND-01 | the run writes exactly its 4 files in `out_dir` and changes nothing else | §9 | active |
| RUND-02 | the right spans are scored; one record per candidate with the required keys; the leak span is decoder-decided | §6, ch. 1 | active |
| RUND-03 | `scores.jsonl` rebuilds the results and `summarize` gives the same summary | §9 | active |
| RUND-04 | the leak span winner comes from the decoder (CTC ties) | ch. 1 | active |
| RUND-05 | exclusion counts per format: single-digit (never scored), latin_adjacent (scored), vocabulary skip; clip counts | cl. 4, 13; §3.6–3.7; lead decision 2 | active |
| RUND-06 | `summary.json` reports the true single-digit count wherever it gives `n_single_digit` | cl. 4; lead decision 2 | active (failed on 68baf0a with 0, B1; passes on 5800114) |
| RUND-07 | TVSpeech: an approximation is counted under "n/a"; a tv_arabic_digits span is scored and counted | 0003 dec. 3–4; lead decision 2 | active |
| RUND-08 | run manifest: pinned revisions, ε / ε_dec / leak threshold, dropped ids from the meta, data manifest sha256 (PLAN-16), weights sha256 from the download records, constants | §9; lead decision on qa N3 | active |
| RUND-09 | the manifest's `git_commit` is the code checkout's HEAD. Skips if `git rev-parse` exits nonzero (not a git checkout). With no `git` binary: fails if the tree has a `.git`; otherwise asserts `git_commit == "unknown"` (the driver's fallback), then skips (P1, user-approved 2026-12-02; the Docker image) | §9; 0005 §7 | active |
| RUND-10 | `decoder_too_long` is counted under its format and the run continues; a variant over the limit keeps its CTC values with empty decoder fields | lead decisions on qa N4 and 3 | active |
| RUND-11 | 10 clip errors are counted and the run finishes | lead decision 3 | active |
| RUND-12 | the 11th clip error stops the run | lead decision 3 | active |
| RUND-13 | TVSpeech prior check passes (gap 0): not flagged, recorded in the summary and the manifest; `main` returns 0 | ch. 6 | active |
| RUND-14 | a 50-point gap is flagged, the run says STOP, and `main` returns 3 | ch. 6; lead decision 3 | active |
| RUND-15 … 18 | the FLEURS gate: not reportable without a TVSpeech summary, after a flagged one, or after a partial one; reportable after a full unflagged one; recorded in the summary and the manifest | ch. 6; lead decision 3 | active |
| RUND-19 | an existing run is not overwritten unless asked | §9 | active |
| RUND-20 | a manifest mixing datasets is refused | §8 | active |
| RUND-21 | `out_dir` has no default and the CLI requires `--out` (no default under `data/runs/`) | §9 | active |
| RUND-22 | an undefined prior check (no digit-spoken span) is a STOP: `stop` True, `main` returns 3, and FLEURS after it is not reportable | ch. 6; lead decision on qa N1 | active |
| RUND-23 | `summary.json` records eps, eps_dec, the leak threshold, the git commit and the dirty flag (equal to the run manifest's) | §9; lead decision on qa N2 | active |
| RUND-24 | the gate after a matching TVSpeech run: `settings_match` True, no mismatches, and the TVSpeech `n_selected`, `n_manifest` and `n_error` shown | lead decisions on qa N2, N4 | active |
| RUND-25 (×3) | a passing, full TVSpeech run made with another ε, ε_dec or leak threshold leaves FLEURS not reportable, naming the mismatch | §6; lead decision on qa N2 | active |
| RUND-26 | a TVSpeech summary from another git commit leaves FLEURS not reportable, with `git_commit` as the only mismatch | lead decision on qa N2 | active |
| RUND-27 | `RunOutcome.summary` is the plain summarize output; `reported_summary` equals `summary.json`'s summary and differs only in `n_single_digit` (true count) and `n_single_digit_source` | lead decision 2 (B1 fix (a)) | active |

### eval.run end to end with the real model (`tests/test_eval_run_model.py`, all `model`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| E2E-01 | **PLAN-03** (`synthetic`): the 6 TTS fixtures through `eval.run`. Each is scored once with the fixture's format; nothing is counted except `bpe_cross`; the combined scorer is right on 6/6 with no tie; CTC alone misses only on `digit_leak` spans, and on at most 1. **[DECIDE]** criterion proposed in the Phase B report. On 68baf0a + 74e07da: combined 6/6, CTC 5/6 (miss `year2567_cardinal`, leak-flagged), decoder 6/6. | §2, 0002 evidence | active (replaces PLAN-03) |
| E2E-02 | (`synthetic`) the same run: 4 files in `out_dir`, nothing under the data root changes, weights sha256 and revisions equal the real download records, the data manifest sha256 matches | §9; PLAN-16; lead decision on qa N3 | active |
| E2E-03 | (`data`) the first 12 TVSpeech clips (not a full run): `summary.json` single-digit counts are the true counts, approximations are under "n/a", the prior check has `flag` and `stop`, and nothing under the data root changes | cl. 4, ch. 6; lead decision 2 | active (failed on 68baf0a: plain and overall showed 0, true count 24, B1; passes on 5800114) |

### data.fixtures and data.manifest (`tests/test_data_fixtures.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| FIX-01 | `CASES` holds the 3 sanity texts (min20 spaced) and their formats | lead decision 4 | active |
| FIX-02 (×3) | `detect_spans` finds one span per case, of the fixture's format, holding the written number | lead decision 4; 0003 dec. 1 | active |
| FIX-03 | build then load on a fake folder: 6 fixtures, truths, offsets, relative paths, wav sha256 in the meta | 0001 dec. 5 | active |
| FIX-04 | the meta lists exactly the 2 min20 spacing differences, and the ignored FLEURS entries | lead decision 4 | active |
| FIX-05 | building does not change the wavs or `cases.json` and adds only the 2 manifest files | 0001 dec. 5 | active |
| FIX-06, 07 | building refuses a missing wav, or a text that differs beyond whitespace | — | active |
| FIX-08, 09 | loading refuses a missing manifest and a changed wav (`verify`) | — | active |
| FIX-10 | `as_clip()` is a `Clip` that `data.audio.load_audio` reads | — | active |
| FIX-11 | (`synthetic`) the real manifest loads and verifies | 0001 dec. 5 | active |
| FIX-12 | (`synthetic`) a rebuild from a copy of the real wavs gives the same records | — | active |
| MAN-W1 | `write_manifest_records`: one UTF-8 object per line, count returned | — | active |
| MAN-W2 | `write_manifest` and `read_manifest` still round-trip | — | active |
| DATA-12 | `data.clips.MAX_CLIP_SECONDS is constants.MAX_CLIP_SECONDS` | qa N1 (data build) | active |

### Built data vs raw sources (`tests/test_data_manifests.py`, all `data`; PLAN-13)
These tests read the build outputs without changing them, and import nothing from `src/`. They split the raw TSVs on tab characters, independently of the loader.

| ID | Checks | Spec | Status |
|---|---|---|---|
| MAN-01 (×2) | each extracted split folder holds exactly the TSV's file names, all regular files, with no symlinks | §2 | active |
| MAN-02 | `interim/fleurs_th_th/` holds only the split folders (markers allowed), with no `.partial-*` left behind | §2 | active |
| MAN-03 | the kept and dropped sets partition the TSV: 1,447 kept; the 13 dropped are exactly the rows over 30 s, with their durations | §2 decision 4 | active |
| MAN-04 | FLEURS meta: total and per-split counts, pinned revision `70bb2e8…`, licence `CC-BY-4.0`, maximum kept ≤ 30 s | §2, §9 | active |
| MAN-05 | the FLEURS transcript is TSV column 3 byte for byte; `fleurs_transcription` is column 4 | lead decision | active |
| MAN-06 | every FLEURS record: the audio path resolves to a regular file inside the data root, and samples, rate, mono and duration agree with the TSV and the WAV header; licence and revision are set | §2, §9 | active |
| MAN-07 | FLEURS sources: recorded revision = `hf download` metadata = pin; sizes match; tar sha256 = LFS oid; TSV sha256 recomputed | §9, 0000 | active |
| MAN-08 | TVSpeech meta: 570 / 570 / 0, licence `CC-BY, version unknown`, pinned revision `b5cca17…`, parquet sha256 = LFS oid | §2, §9 | active |
| MAN-09 | each TVSpeech record addresses its own parquet row; the id and transcript equal `audio_id` and `sentence`; the path is the parquet file | lead decision | active |
| MAN-10 | TVSpeech samples, rate, mono and duration agree with each embedded WAV header; all ≤ 30 s | §2 | active |

### eval.bootstrap, eval.run_io, constants, data, project limits, oracle self-checks
- BOOT-01 … BOOT-08, DATA-01 … DATA-11, LIM-00 … LIM-06 and SELF-01 … SELF-03 are unchanged.
- LIM-07 is new: every `from_pretrained` call in `src/` passes `local_files_only=True` (0000; hard safety rule).
- SELF-04 (4 cases) is new: `model` tests run only with `MASKED_ASR_RUN_MODEL=1`, not with it unset, `0` or empty (0002 cl. 11).
- The 19 `model` items are VOC-08 … 10, EMI-01 … 04, DEC-12 … 13, MOD-06 … 08 and E2E-01 … 03; 22 with SMK-01 … 03 (0009).
- SELF-05 (11 cases) and SELF-06 are new (0009 decision 9): the `model` gate skips every `model` item, with a reason naming `MASKED_ASR_DEVICE`, when it asks for a device the machine lacks.
- BOOT-09 … 11 are new (cl. 14): a `None` statistic is a NaN replicate and `count_skipped` counts it; `percentile_ci` skips NaN and is `None` when nothing is left; `bootstrap_ci` skips such resamples and raises only when none has a value.
- RUN-01 … RUN-05 are unchanged, with these additions:
  - RUN-03 now covers missing `scorer` and `dec_span_ce`;
  - RUN-04 checks `eps_dec`;
  - RUN-06 (inside RUN-01) requires the decoder keys (0002 ch. 1–2, 4).
- RUN-07 … 12 are new: the data manifest sha256 (PLAN-16), recomputed independently; `extra=` cannot overwrite a spec field; the public file names; `read_score_records` and `span_results_from_records` round-trip and refuse incomplete records.
- CON-01 … CON-06 are unchanged, with these additions:
  - CON-07 `EPS_DEC` is a positive float;
  - CON-08 `PRIOR_GAP_POINTS` is 10;
  - CON-06 also checks the default of `prior_check`;
  - CON-09 `BOOTSTRAP_SEED` is 20261121 (lead answer 1);
  - CON-10 (was PLAN-01; active since 2026-11-26) `EPS == 0.02` (nats per frame), `EPS_DEC == 0.5` (nats per span) and `LEAK_THRESHOLD == 0.5`, all floats, exact values (0004 decision 2, "Fix as is (Recommended)": fixed and not changed after any FLEURS run; 0004 decision 1, "Keep 0.5 (Recommended)"). CON-03, CON-04 and CON-07 stay as they are; CON-10 is the stricter check on top of them. Passes on be1e70d and 1a7ea14.

### 0004: group-level CI (decision 3, §3, §5)
**Interface, built on `evaluation-analyst/group-ci-build` @ 707feb9 (Phase B, 2026-11-26).** The names were qa's proposal for evaluation-analyst. The rules come from 0004 §5 (the user's answer to Q1 and the lead's decisions on Q2–Q5, 2026-11-26). Three declared deviations were accepted by research-lead and are now part of the contract (RGRP-19 … 23):
- lead decision 1: the re-summary document also has `manifest, manifest_sha256, run_git_commit, git_commit, git_dirty, min_groups_for_ci, min_decoder_spans_for_ci`;
- lead decision 2: `resummarize` raises `ValueError` when `run_manifest.json` records no sha256 for the run's dataset (no `data_manifests`, no entry, or no / null `sha256`);
- lead decision 4: `run_dataset` derives the group keys from the whole clip manifest before `clip_ids` / `limit` and before the model loads, so a bad id anywhere stops the run.

| Module | Name | Signature / contract |
|---|---|---|
| `eval.groups` (new) | `TVSPEECH_GROUPING`, `FLEURS_GROUPING` | `'clip_id.rsplit("_", 2)[0]'`, `"fleurs_sentence_id"`: the strings recorded in summary.json |
| | `grouping_key` | `(dataset) -> str \| None`. `"tvspeech"` → `TVSPEECH_GROUPING`; a name starting `fleurs` → `FLEURS_GROUPING`; anything else (the `tts_kanya` fixture) → `None`, and that dataset gets no group CI (§5.2) |
| | `tvspeech_video_id` | `(clip_id) -> str`. Exactly `clip_id.rsplit("_", 2)[0]`; **`ValueError` if the id does not match `^(.+)_(\d+)_(\d+)$`** (§5.2), **with ASCII digits only** in the two offsets (`re.ASCII` or `[0-9]`; lead decision N3): Thai or any other Unicode digit raises |
| | `group_key` | `(clip: Clip) -> str`. TVSpeech: the video id; FLEURS: `fleurs_sentence_id`. `ValueError` for a FLEURS clip with no sentence id (`None` or `""`) and for a dataset with no grouping. Uses only `clip_id` and `fleurs_sentence_id`; no manifest field is added (rule (a)) |
| | `group_keys` | `(clips) -> dict[clip_id, key]` |
| `eval.bootstrap` | `cluster_bootstrap_replicates` | `(results, statistic, groups: Mapping[clip_id, key], n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED) -> ndarray`. Each resample draws as many groups as `results` has, with replacement, and keeps every span of every clip of each drawn group. **Groups are taken in order of first appearance in `results`**, as the clip bootstrap takes clips. So with one clip per group the replicates are identical to `bootstrap_replicates` with the same seed and `n_resamples`. Clips in `groups` but not in `results` are ignored. A `None` statistic is a NaN replicate. `ValueError` for a scored clip with no group, an empty table, or `n_resamples <= 0`. In `__all__`. |
| | `cluster_bootstrap_ci` | `(results, statistic, groups, n_resamples, seed, level=CI_LEVEL) -> (lo, hi)`. Skips NaN; `ValueError` only if no resample has a value. In `__all__`. |
| `eval.metrics` | `MIN_GROUPS_FOR_CI` | `10` (0004 §5.1). In `__all__`. |
| | `group_cis` | `(results, groups, eps, eps_dec, n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED) -> dict[str, dict]`. The same keys as `summarize` (each format, plus `overall`), each row resampled over its own kept spans, like the clip CI. Group counts, **always given**: `n_groups` (groups with a kept span: the clusters resampled), `n_groups_ctc` and `n_groups_decoder` (groups with a kept CTC- or decoder-decided span). For every `<name>_ci` that `summarize` reports (now `win_rate_cardinal`, `mean_delta`, `mean_decoder_delta`), three keys: `<name>_group_ci`, `<name>_group_ci_skipped` and `<name>_group_ci_defined` (True exactly when the CI is not `None`). Rules (§5.1, cl. 14): a group CI is `None` (skipped 0) when its row has fewer than `MIN_GROUPS_FOR_CI` groups. The mean ΔDEC group CI also needs ≥ 10 kept decoder-decided spans **and** ≥ 10 groups holding such spans (`n_groups_decoder`). A group CI is always `None` when the clip CI is. `ValueError` for a scored clip with no group, mixed datasets, or no rows. In `__all__`. |
| | `summarize` | **Unchanged**: same signature and output, with no group key. The clip CI stays the main CI. |
| `eval.run` | `summary.json` | Adds `grouping_key` (`groups.grouping_key(dataset)`) and `group_ci` (`group_cis(results, group_keys(manifest clips), eps, eps_dec, n_resamples, seed)`). Both are `None` for a dataset with no key. `summary` (the clip table) is unchanged, so RUND-03 and RUND-27 still hold. It is a separate section, not keys merged into each row (§5.2). A TVSpeech id off the pattern, or a FLEURS clip with no sentence id, makes the run raise `ValueError`. |
| | `RunOutcome` | Adds `group_ci: dict \| None = None` (equal to summary.json's `group_ci`). |
| | run manifest `constants` | Adds `MIN_GROUPS_FOR_CI` (qa proposal, like `MIN_DECODER_SPANS_FOR_CI`). |
| `eval.resummarize` (new) | `resummarize` | `(run_dir, manifest, out, *, overwrite=False) -> dict`. Reads `scores.jsonl`, `summary.json` (eps, eps_dec, n_resamples, seed) and `run_manifest.json` from `run_dir`, plus the clip manifest. Loads no model, aligns nothing, and changes nothing in `run_dir`; writes the returned document to `out`. Keys: `dataset, run_dir, grouping_key, eps, eps_dec, n_resamples, seed, n_results, summary` (clip-level `summarize`, recomputed), `group_ci`. `ValueError` if a scored clip is not in the manifest, the manifest is of another dataset, or its sha256 differs from `run_manifest.json` `data_manifests[dataset].sha256` (§5.2: a rebuilt manifest means a new run). `FileExistsError` if `out` exists and not `overwrite`. `out` has no default. **Hardening (lead decisions N1, N2):** `ValueError`, with nothing written, if `out` resolved (symlinks, `..`, relative to the working directory) equals or is inside `run_dir` resolved; and if `summary.json` and `run_manifest.json` disagree on `eps`, `eps_dec`, `n_resamples`, `seed` / `bootstrap_seed` or `leak_threshold`, or either file does not record one of them (absent or `null`; never `KeyError` or `TypeError`; by analogy with lead decision 2, confirmed on Q1 and Q2). The containment check comes first: `ValueError` also for an existing `out` with `overwrite=False`, never `FileExistsError` (Q3). Only the top-level settings are compared, not the `constants` snapshot. |
| | `main` | `(argv) -> int`. `--run`, `--manifest`, `--out` (all required), `--overwrite`. Returns 0. |

#### eval.groups (`tests/test_eval_groups.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| GRP-01 (×7) | `tvspeech_video_id` is `rsplit("_", 2)[0]` for ids holding `_` and `-` (`_uoazRjhG_I_100_200` → `_uoazRjhG_I`, `8XnJYCa-h_A_…`, `3M_kJC8zJZg_…`, an id ending in `_`) | 0004 §3 | active |
| GRP-02 (×3) | for those ids the first-`_` split gives another key | 0004 §3 | active |
| GRP-03 | TVSpeech `group_key` / `group_keys`: one video shares a key | 0004 §3 | active |
| GRP-04 | FLEURS `group_key` is `fleurs_sentence_id`; the clip id is not used | 0004 §3 | active |
| GRP-12 (×19) | an id off `^(.+)_([0-9]+)_([0-9]+)$` raises `ValueError` in `tvspeech_video_id` and `group_key` (`t_card`, `vid_12`, `vid_12_x`, `vid_x_12`, `vid_-1_2`, `vid_1_2_`, `_1_2`, `vid_1.5_2`, `vid`, `""`). Plus 9 ids whose offsets use non-ASCII decimal digits: Thai in both, the first or the last offset (`vid_๑๒_๓`, `vid_12_๓`, `vid_๑๒_3`), a real-style video id with Thai offsets (`_uoazRjhG_I_๑๐๐_๒๐๐`), Arabic-Indic, extended Arabic-Indic, Devanagari, fullwidth and mathematical bold digits | 0004 §5.2; lead decision N3 | active (9 cases new in the hardening round; they fail on 5c6ea1c, where `\d` matches any Unicode digit) |
| GRP-05 (×2) | a FLEURS clip with no sentence id (`None`, `""`) raises `ValueError` | 0004 §3 rule (a), §5.2 | active |
| GRP-06 | `grouping_key`: the two rule strings, and `None` for `tts_kanya` | 0004 §3, §5.2 | active |
| GRP-07 | `group_key` refuses a dataset with no grouping | 0004 §5.2 | active |
| GRP-08 | the `Clip` field set is unchanged (no manifest field added) | rule (a) | active (passes now; a guard) |
| GRP-09 | keys come from a manifest written and read with today's fields; other fields don't matter | rule (a) | active |
| GRP-10 | (`data`) real TVSpeech manifest: 570 ids match the pattern (the test's own oracle is now `[0-9]`, so the real ids are checked to be ASCII; lead decision N3), keys are the 11-character video id, 18 videos, 4 underscored ids over 23 clips, and the first-`_` split gives wrong keys for exactly those 23. On this manifest the wrong keys happen to give the same partition. | 0004 §3 | active |
| GRP-11 | (`data`) real FLEURS manifest: 495 groups, sizes 464×3, 24×2, 7×1, no id in both dev and test | 0004 §3 | active |

#### Cluster bootstrap (`tests/test_eval_cluster_bootstrap.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| CBOOT-01 | defaults are 1,000 resamples and seed 20261121 (the signature and the values) | dec. 3 | active |
| CBOOT-02 | same seed, same replicates and CI; another seed differs | dec. 3; §9 | active |
| CBOOT-03 | two clips of one video are always drawn together, equally often; each resample draws exactly n_groups groups | dec. 3 | active |
| CBOOT-04 | groups of 3 + 1 clips: replicate values are only {0, 3/4, 1} | dec. 3 | active |
| CBOOT-05 | sizes 5, 1, 1: the row counts are {3, 7, 11, 15}, so single-clip groups are neither merged nor dropped | rule (b) | active |
| CBOOT-06 | every span of a clip moves with its group | dec. 3 | active |
| CBOOT-07 (×2) | **exact relation**: one clip per group gives replicates identical to `bootstrap_replicates` (seed 20261121 × 1000, and seed 5 × 200), also when group names sort in another order (first-appearance order) | dec. 3 | active |
| CBOOT-08 | the same with a statistic that is sometimes `None`: NaN at the same positions | cl. 14 | active |
| CBOOT-09 | extra clips and groups in the mapping are ignored | — | active |
| CBOOT-10 | `None` → NaN, counted; the CI skips it; raises only when none has a value | cl. 14 | active |
| CBOOT-11 | refuses a clip with no group, an empty table, and `n_resamples = 0` | — | active |
| CBOOT-12 | both names in `bootstrap.__all__` | — | active |

#### Group CIs in the report table (`tests/test_eval_group_ci.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
Which group count gates the mean Δ group CI? §5.1 says "its row" (`n_groups`). The tables are built so that `n_groups ≥ 10` exactly when `n_groups_ctc ≥ 10`, so every test holds under either reading.

| ID | Checks | Spec | Status |
|---|---|---|---|
| GCI-01 | every `<name>_ci` of `summarize` has `<name>_group_ci`, `_skipped` and `_defined` in the same row; the three group counts are ints | dec. 3; rule (b); §5.1 | active (changed: `_defined` for each CI; table report_table ×4) |
| GCI-02 | `summarize` keeps its signature and output, holds no group key, and is not changed by computing group CIs | dec. 3; §5.2 | active |
| GCI-03 (×6) | one clip per group (two labellings) × 3 tables (report ×4, ci_table(10), EVM-46): `n_groups == n_main_clips`. Where the row has ≥ 10 groups (decoder: ≥ 10 decoder groups and a defined clip CI), each group CI and its skip count equal the clip ones. Otherwise the group CI is `None`, skipped 0 and `_defined` False. | dec. 3; §5.1 | active (changed: restated under the cut-off; was "always equal") |
| GCI-04 | a group CI is `None` whenever the clip CI is | dec. 3 | active (changed: one direction only; the converse no longer holds below 10 groups) |
| GCI-05 (×3) | hand-computed `n_groups`, `n_groups_ctc`, `n_groups_decoder` per format are shown although every group CI there is undefined; groups with only left-out spans don't count | rule (b); §5.1 | active (changed: adds the undefined check) |
| GCI-06 | 10 identical videos: each group CI is (value, value), hand-computed (1.0, 0.10, 2.0) | dec. 3 | active (changed: was one video, which is now undefined, GCI-18) |
| GCI-07 | outcomes clustered by video (10 × 5 clips, 0.7): the group CI holds the clip CI and is more than 1.5× as wide | dec. 3; 0004 evidence | active (changed: 10 videos instead of 6) |
| GCI-08 | defaults 1,000 / 20261121; same seed, same output; another seed differs | dec. 3 | active |
| GCI-09 (×3) | 1, 5, 9 decoder-decided spans in their own groups (row padded to 12 groups): the mean ΔDEC group CI is undefined; the mean Δ group CI is given | cl. 14 | active (changed: padded to 12 groups) |
| GCI-10 | 10 decoder spans in 10 groups: defined, inside [1, 3], none skipped | cl. 14; §5.1 | active (changed: was 5 groups, now the GCI-19 case) |
| GCI-11 | 10 decoder spans all in one of 10 groups: the decoder group CI is undefined (1 decoder group) although the clip CI is defined; skipped 0; the mean Δ group CI is given | cl. 14; §5.1 | active (changed: was "defined, misses skipped") |
| GCI-12 | a latin_adjacent decoder span counts toward neither 10: (a) 9 kept spans + 1 latin → undefined; (b) 10 kept spans in 9 groups + a latin span in a 10th group → 9 decoder groups → undefined | cl. 2, 14; §5.1 | active (changed: adds (b); 12 groups in the row) |
| GCI-13 | refuses a clip with no group, mixed datasets, and empty input | §8 | active |
| GCI-14 | `group_cis` and `MIN_GROUPS_FOR_CI` in `metrics.__all__` | — | active (changed: adds the constant) |
| GCI-15 | `MIN_GROUPS_FOR_CI == 10 == MIN_DECODER_SPANS_FOR_CI` | §5.1 | active (new) |
| GCI-16 | `<name>_group_ci_defined` is True exactly when the group CI is given, on 3 tables | §5.1 | active (new) |
| GCI-17 (×4) | 1, 9, 10, 11 groups of 2 CTC clips: the win-rate and mean Δ group CIs are undefined at 1 and 9 and defined at 10 and 11; the count is shown; the clip CI is always given | §5.1 | active (new: **9 undefined, 10 defined**) |
| GCI-18 | the whole table in one video: every group CI undefined, `n_groups` 1 shown, the clip CIs stand | §5.1 | active (new) |
| GCI-19 | 10 decoder spans in 5 groups, with 15 groups in the row: the decoder group CI is undefined (spans ≥ 10, groups < 10) while the clip CI is defined, and the win-rate and mean Δ group CIs are given | §5.1 (both conditions) | active (new) |

Report-level skip counts: with ≥ 10 decoder groups, the chance that a resample has no decoder span is at most e⁻¹⁰ (≈ 4.5 × 10⁻⁵). So a skip almost never happens in a *defined* group CI. The skipping and counting is tested at the bootstrap level (CBOOT-08, CBOOT-10), and the `_skipped` keys are checked to be 0 where nothing can be skipped.

#### Run files and re-summarizing (`tests/test_eval_run_groups.py`, fake model)
| ID | Checks | Spec | Status |
|---|---|---|---|
| RGRP-01 | summary.json `grouping_key`: the TVSpeech rule, and `fleurs_sentence_id` for FLEURS | lead brief; §3 | active |
| RGRP-02 | summary.json `group_ci` = `group_cis` over the results with the manifest's keys and the run settings; `RunOutcome.group_ci` is the same | dec. 3 | active |
| RGRP-03 | TVSpeech ids `_uoazRjhG_I_…` ×2 and `8XnJYCa-h_A_…`: overall 2 groups, plain 2, date 1 | §3 | active |
| RGRP-04 | FLEURS: shared sentence ids give overall 2, plain 1, date 1, price 1 (the latin_adjacent clip's group is not counted) | §3 | active |
| RGRP-05 | summary.json `summary` holds no group key and is still `summarize` apart from the true `n_single_digit` | dec. 3 | active (passes now; a guard) |
| RGRP-06 | the run leaves the clip manifest folder byte-identical | rule (a) | active (passes now; a guard) |
| RGRP-15 | the run manifest's `constants` include `MIN_GROUPS_FOR_CI = 10` | §9; §5.1; qa proposal | active (new) |
| RGRP-16 | a TVSpeech clip id off the pattern makes the run raise `ValueError` | §5.2 | active (new) |
| RGRP-17 | a FLEURS clip without `fleurs_sentence_id` makes the run raise `ValueError` | §5.2 | active (new) |
| RGRP-18 | a `tts_kanya` run: `grouping_key` and `group_ci` are `None` in summary.json and `RunOutcome`; the clip summary is still written | §5.2 | active (new) |
| RGRP-07 | `resummarize` with every model, audio and decoder function replaced by a failing stub: the same `group_ci` and clip summary as the run, the run's settings, `out` written, `run_dir` unchanged | 0004 consequences, step 4 | active (proposal) |
| RGRP-08 | it works on a summary.json with no `group_ci` or `grouping_key` (as in run `20261125-tvspeech-full-b69f3be`) | step 4 | active (proposal) |
| RGRP-09 | refuses a manifest that lacks a scored clip | — | active (proposal) |
| RGRP-10 | refuses a manifest of another dataset | §8 | active (proposal) |
| RGRP-11 | refuses a manifest whose sha256 differs from run_manifest.json's record, even with the same keys | §9; PLAN-16; §5.2 | active |
| RGRP-12 | `out` has no default; `FileExistsError` unless `overwrite` | §9 | active (proposal) |
| RGRP-13 | `main` writes the same document, returns 0, and requires `--out` | — | active (proposal) |
| RGRP-14 | (`data`) re-summarizing the recorded TVSpeech run read-only: 463 main spans, 16 source videos, every recorded clip CI unchanged (overall [0.817, 0.902]), and the video-level CI **[0.754, 0.960] to 3 decimals**, as in the 0004 evidence. First-appearance group order reproduces it; sorted order gives [0.752, 0.959], and the build is held to the exact figure (§5.2). The overall win-rate group CI is defined (16 groups). In every row, `_defined` matches the CI, and a row with fewer than 10 groups (or fewer than 10 decoder groups) has no group CI. | 0004 evidence, step 4; §5 | active (changed: adds the §5.1 checks) |

#### Accepted build deviations (`tests/test_eval_group_ci_lead_decisions.py`, fake model; Phase B)
Lead decisions 1, 2 and 4 of 2026-11-26 on the deviations declared by the 0004 decision 3 build. Each test was checked to fail on a scratch mutant of 707feb9 that reverses its decision (RGRP-20 ×4, RGRP-21 ×2, RGRP-22: 7 of 7 killed).

| ID | Checks | Spec | Status |
|---|---|---|---|
| RGRP-19 | the re-summary document holds the proposed keys plus the provenance keys; `manifest` is the path given, `manifest_sha256` is the file's sha256 and equals run_manifest.json's record, `run_git_commit` is summary.json's `git_commit`, `git_commit` a non-empty string, `git_dirty` a bool or None, `min_groups_for_ci` and `min_decoder_spans_for_ci` are 10 | lead decision 1; §9 | active (new) |
| RGRP-20 (×4) | run_manifest.json with no recorded sha256 (key removed, `null`, dataset entry removed, `data_manifests` removed): `ValueError`; no `out` and no `out.tmp` written; the run folder unchanged | lead decision 2; §9; §5.2 | active (new) |
| RGRP-21 (×2) | a TVSpeech id off the pattern, last in the manifest and not selected (`clip_ids=[good id]`, `limit=1`): the run raises `ValueError` before `load_model_a` is called and creates no run folder | lead decision 4; §5.2 | active (new) |
| RGRP-22 | the same for a FLEURS clip without a sentence id, not selected; a control run of the same selection on a complete manifest succeeds (1 group) | lead decision 4; §5.2 | active (new) |
| RGRP-23 | control for RGRP-21: the same selection on a clean TVSpeech manifest runs, records the rule and has 1 group | lead decision 4 | active (new) |

#### Hardening before FLEURS (`tests/test_eval_resummarize_hardening.py`, fake model)
The Phase B report `docs/quality/reports/2026-11-26-evaluation-analyst-group-ci-build.md` raised non-blocking notes N1–N3. research-lead decided them on 2026-11-26, and answered qa's follow-up questions Q1–Q3 the same day, and the user chose "Fix before FLEURS". On 5c6ea1c every item below fails only because the fix is missing, except the controls RGRP-25 and the guard RGRP-26. With a scratch reference fix loaded as a pytest plugin (session scratchpad, `refimpl_n1n3.py`; not on any branch), all 665 items pass or skip (646 passed, 19 model skips), including RGRP-14 on the real run folder. Three scratch mutants of the N1 check were each caught: a string-prefix check (RGRP-25 ×2 fail), `os.path.abspath` without symlink resolution (2 symlink cases of RGRP-24 fail), and an unresolved path check (4 cases of RGRP-24 fail).

| ID | Checks | Spec | Status |
|---|---|---|---|
| RGRP-24 (×10) | `out` equal to or inside `run_dir`, after resolving symlinks and relative parts, raises `ValueError`: a new file in the run folder; a file in a new subfolder; `summary.json` and `scores.jsonl` with `overwrite=True`; `run_dir` itself with `overwrite=True`; `other/../out_tv/…`; a relative `out` with the working directory in the run folder; relative `run_dir` and `out`; `out` through a symlink to the run folder; `run_dir` given through a symlink. Afterwards the run folder and the whole test folder are byte-identical (no `out`, no `out.tmp`, no new folder) | lead decision N1; 0004 consequences, step 4 | active (new; fails now) |
| RGRP-25 (×2) | control: `out_tv-resum/resum.json` and `out_tv2.json`, siblings whose names start with the run folder's name, are allowed and written; the run folder is unchanged | lead decision N1 | active (new; passes now, a guard against a string-prefix check) |
| RGRP-26 | guard: a fake run writes `eps`, `eps_dec`, `n_resamples`, `seed` to summary.json and `eps`, `eps_dec`, `n_resamples`, `bootstrap_seed`, `leak_threshold` to run_manifest.json (plus `leak_threshold` in summary.json), with equal non-null values | lead decision N2 | active (new; passes now) |
| RGRP-27 (×10) | each of the five settings changed in one file only, run_manifest.json or summary.json: `ValueError`; no `out`, no `out.tmp`, nothing else written | lead decision N2 | active (new; fails now) |
| RGRP-28 (×10) | each of the five settings absent from run_manifest.json, or `null` there: `ValueError`; nothing written. consistent with deviation 2 (RGRP-20); confirmed by research-lead (Q1) | lead decision N2 (missing value); Q1 | active (new; fails now) |
| RGRP-29 | a TVSpeech manifest holding `vidThai0006_๑๐๐_๒๐๐` stops the run with `ValueError` before `load_model_a` and writes no run folder (as RGRP-16) | lead decision N3; §5.2 | active (new; fails now) |
| RGRP-30 (×2) | the containment check comes first: `out` equal to `run_dir`, or the existing `summary.json` in it, with `overwrite=False`, raises `ValueError` (not `FileExistsError`); the test folder is byte-identical afterwards | lead decision N1; Q3 | active (new; fails now with `FileExistsError`) |
| RGRP-31 (×10) | each of eps, eps_dec, n_resamples, seed and leak_threshold absent from summary.json, or `null` there: `ValueError`, never `KeyError` or `TypeError`; no `out`, no `out.tmp`, nothing written (mirrors RGRP-28) | lead decision N2; Q2 | active (new; fails now: `KeyError` / `TypeError`, or no error for leak_threshold) |

#### `out` paths outside run_dir that touch it (`tests/test_eval_resummarize_paths.py`, fake model)
Added in Phase B of the N1–N3 fix (dccb66e) to answer the builder's question on an `out` that is an ancestor of run_dir. The N1 check is on resolved paths, but dccb66e then checks existence, makes folders and writes `<out>.tmp` through the unresolved `out`. Layout: `<tmp>/area/runs/out_tv` (the run), a sibling run `out_tv_other` and a sibling file `note.txt`. With a scratch fix that uses `out.resolve()` for the existence check, the `mkdir`, the tmp file and the rename (session scratchpad, `refimpl_resolved_write.py`; not on any branch), all 678 items pass or skip (659 passed, 19 skipped). Two scratch mutants were caught: no existence check (RGRP-32 ×4 fail) and `shutil.rmtree` of an existing folder before the rename (RGRP-33 ×2 fail).

The lead then answered the Phase B questions (2026-11-26): B1 is blocking ("nothing is written" includes adding entries to the run folder; every filesystem step uses the resolved `out`). PLAN-19: a resolved `out` that exists and is a folder raises `ValueError` before any computation, whatever `overwrite` says, and nothing is written, not even `<ancestor>.tmp`. PLAN-20, in this round: an existing `<resolved out>.tmp` (`os.path.lexists`: file, folder, live or dangling symlink) raises `ValueError` before any computation, and the tmp file is created exclusively (mode "x") as a second guard. "Before any computation" is tested by making `metrics.summarize` and `metrics.group_cis` fail if called. With a scratch reference for all three (`refimpl_round1.py`), all 702 items pass or skip. A mutant of it that keeps the pre-check but drops the exclusive create fails RGRP-37 ×2 only.

**Stricter, not looser:** RGRP-32 and RGRP-33 were changed for PLAN-19. Before, they accepted `ValueError` or `OSError` (RGRP-33 after the full computation) and RGRP-33 pinned only the runs area for 2 ancestors. Now both require `ValueError` with no computation and the whole test folder byte-identical, and RGRP-33 covers all 4 ancestors. Whatever the new versions accept, the old versions accepted too (for the 2 ancestors the old RGRP-33 covered).

| ID | Checks | Spec | Status |
|---|---|---|---|
| RGRP-32 (×4) | an `out` that is an ancestor of run_dir (its parent, the folder above, `<run>/..`, `<run>/../..`) with `overwrite=False` raises `ValueError` before any computation; the whole test folder is byte-identical and no `<out>.tmp` exists next to the resolved ancestor | lead answer on PLAN-19; 0004 consequences, step 4 | active (stricter since the lead's answer; fails on dccb66e with `FileExistsError`) |
| RGRP-33 (×4) | the same 4 ancestors with `overwrite=True` raise `ValueError` before any computation; the whole test folder is byte-identical, no `<ancestor>.tmp`, the ancestor is still a folder | lead answer on PLAN-19; 0004 consequences, step 4 | active (stricter, 2 → 4 cases; fails on dccb66e: `IsADirectoryError` after the computation, `<ancestor>.tmp` left behind) |
| RGRP-34 (×7) | an `out` whose written form goes through run_dir but resolves outside it (`<run>/..` and `<run>/../..` with `overwrite=True`; `<run>/new/../..` with and without; `<run>/new/../../x.json`; `<run>/new/../../out_tv_other`; `..` with the working directory in the run folder) may raise (`ValueError` or `OSError`) or be written, but the run folder and the sibling run are byte-identical and the folder holding the runs gains nothing but the requested document: no `...tmp`, no `new/` | 0004 consequences, step 4; lead decision N1; B1 confirmed blocking | active (fails on dccb66e: B1) |
| RGRP-35 (×8) | an `out` that resolves to an existing folder other than an ancestor (a sibling run folder, an empty folder elsewhere, a symlink to a folder, a relative folder), with and without `overwrite`: `ValueError` before any computation; the whole test folder is byte-identical, no `<out>.tmp` | lead answer on PLAN-19 | active (new; fails on dccb66e) |
| RGRP-36 (×12) | `<resolved out>.tmp` already exists as a file, a folder, a live symlink to `<run>/summary.json`, a dangling symlink to `<run>/planted.json`, a live symlink to a file outside the run, or (live link to summary.json) reached through an unresolved `out` (`area/x/../resum.json`), with and without `overwrite`: `ValueError` before any computation; the whole test folder is byte-identical (summary.json untouched, no `planted.json`, the outside target untouched, the tmp entry as it was), no `out` | lead answer on PLAN-20 | active (new; fails on dccb66e) |
| RGRP-37 (×2) | second guard: a symlink at `<out>.tmp` into the run (live to `summary.json`, dangling to `planted.json`) planted while the summary is computed, i.e. after the pre-check, makes the write fail (`ValueError` or `OSError`) instead of following it; the run folder is byte-identical and no `out` is written | lead answer on PLAN-20 (exclusive create, mode "x") | active (new; fails on dccb66e) |

`test_eval_run.py` fixture change (§5.2): the fake TVSpeech ids now follow the real pattern. `t_card`, `t_dig_year`, `t_approx`, `t_arabic` and `t_dig_wrong` became `T_CARD = vidCard0001_100_200`, `T_DIG_YEAR = vidYear0002_300_400`, `T_APPROX = vidAppr0003_500_600`, `T_ARABIC = vidArab0004_700_800` and `T_DIG_WRONG = vidWron0005_900_1000`. They still avoid "err" and "leak", which steer the fake. RUND-07 names the new constants; no assertion changed meaning.

How these tests were checked: a scratch reference implementation lived outside the worktree, in the session scratchpad (`refimpl.py`), and was loaded as a pytest plugin. With it, all 601 items pass or skip (582 passed, 19 skipped), including GRP-10/11 and RGRP-14 on the real data. It is not on any branch.

### 0005 §3: the variant comparison rule and the `variant_best` flag
**Proposed interface** (0005 §3.3: qa proposes the names, evaluation-analyst builds them). Inputs are score records as in `scores.jsonl` (`run_io.read_score_records`), because `SpanResult` holds only the main pair. Each record's own `bpe_cross` says whether that candidate has a token crossing the span edge; `scorer` is the span's deciding scorer.

| Module | Name | Signature / contract |
|---|---|---|
| `eval.variants` (new) | `paired_main` | `(reading) -> "cardinal" \| "digit"`. `"cardinal"` for a name starting `cardinal_` (`cardinal_mong`, `cardinal_jud`, `cardinal_nalika`, `cardinal_o`, `cardinal_nueng`); `"digit"` for `digit_o`. `ValueError` for `"digit"`, `"cardinal"` or any other name (rule 1). |
| | `VariantComparison` | frozen dataclass: `dataset, clip_id, span_id, format, reading, main_reading, scorer, measure, margin, outcome, latin_adjacent`. `measure` is `"span_score"` (CTC), `"dec_span_ce"` or `"dec_sentence_ce"` (decoder). `margin` is how much better the variant is than its paired main under `measure`: CTC `variant − main` span score; decoder `main − variant` CE. `outcome` is `"tie"` when \|margin\| < ε (CTC) or ε_dec (decoder) **and when margin equals the threshold exactly** (0005 §6.2), on either side: \|margin\| ≤ threshold, so −ε is a tie too (lead decision at qa Phase B of the 0005 build, 2026-11-27); else `"variant"` (margin > 0) or `"main"`. |
| | `compare_variants` | `(records, eps, eps_dec) -> list[VariantComparison]`, one per variant record (`main` False), except a variant with no decoder score on a decoder-decided span, which is skipped (§6.2). Rule 1: the deciding scorer's measure. On a decoder-decided span the sentence CE is used whenever **any** of the three readings (the variant, the main cardinal, the main digit) crosses the span edge, for every comparison of that variant (§6.1; 0002 cl. 16). CTC always uses the span score. No CI. |
| | `variant_best_spans` | `(records, eps, eps_dec) -> list[(clip_id, span_id)]`: every flagged span, `latin_adjacent` ones included, each once. Rule 2: at least one variant beats the better of the two main readings by **more than** ε / ε_dec (exactly the threshold is not enough). |
| | `summarize_variant_best` | `(records, eps, eps_dec) -> dict[str, dict]`. The rows of `metrics.summarize` (each format present, in its order, plus `"overall"`). Per row: `n_main, n_variant_best, variant_best_share, variant_best_spans, n_latin_adjacent, n_variant_best_latin_adjacent, variant_best_share_latin_adjacent, variant_best_latin_adjacent_spans, n_variants_skipped_no_decoder` (the last is qa's name for the §6.2 count: variant records skipped for having no decoder score on a decoder-decided span; a CTC-decided span's variant without one is compared by CTC and not counted). `n_main` and `n_latin_adjacent` equal `summarize`'s `n_main` and `n_latin_adjacent_scored`. `variant_best_share` is over `n_main` and the latin share over `n_latin_adjacent` (§6.3), `None` when the denominator is 0. Span lists hold `[clip_id, span_id]`. No CI keys. |
| | refusals | `compare_variants` and `summarize_variant_best` raise `ValueError` for records of more than one dataset, and for a variant whose span lacks its main digit and main cardinal record. |
| | `__all__` | the five names above |
| `eval.run` | `summary.json` | adds a top-level `variant_best`: `summarize_variant_best` over the run's own records, with the run's eps and eps_dec; `None` when nothing was scored. `summary` and `group_ci` are unchanged and hold no variant key (0005 §3.2: the flag changes no main figure or CI). |
| | `RunOutcome` | adds `variant_best: dict \| None = None`, equal to summary.json's. |

The three cases first left open (PLAN-21, PLAN-22) were decided in 0005 §6.1–6.2 and are VAR-22 … 25 and RVAR-05. A margin of exactly −ε, untested in Phase A, is a tie by the lead's decision at qa Phase B of the 0005 build (the builder's symmetric tie band, accepted): VAR-26.

#### eval.variants (`tests/test_eval_variants.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| VAR-01 (×6) | `paired_main`: the five cardinal-family names → `"cardinal"`; `digit_o` → `"digit"` | 0005 §3.1 | active |
| VAR-02 (×3) | `paired_main` refuses `"digit"`, `"cardinal"` and an unknown name | §3.1 | active |
| VAR-03 | a cardinal-family variant is compared with the main cardinal only: +0.2 over the cardinal is `"variant"` though the digit is better still; better than the digit but −0.2 against the cardinal is `"main"`; neither span is flagged | §3.1 | active |
| VAR-04 (×2) | `digit_o` is compared with the main digit, CTC (+0.25) and decoder (+5); not flagged, because the main cardinal is better | §3.1 | active |
| VAR-05 | CTC: the span score with ε; ±0.01 is a tie, +0.3 a variant win; the decoder values, the per-character score and the CTC sentence loss point the other way and are not used | §3.1; 0001 §6; 0002 cl. 5 | active |
| VAR-06 | decoder: the summed span CE with ε_dec, on a span shaped like test/14078229348975221602.wav s0 (−0.02 tie, +8.98 variant, −1.02 main); CTC, mean per token and sentence CE are not used | §3.1; 0002 ch. 2, 5 | active |
| VAR-07 (×5) | the sentence CE when the variant, its paired main, both, or both main readings cross; the span CE with no crossing | §3.1; 0002 ch. 4, cl. 16 | active |
| VAR-09 (×10) | CTC flag: exactly ε above the better main reading is not flagged (ε = 0.25, and the real EPS with 0.0 − (−0.02) == 0.02 exactly); below is not; above is; with the digit or the cardinal as the better reading | §3.2 | active |
| VAR-10 (×6) | decoder flag: 10.0 − 9.5 == 0.5 == ε_dec exactly is not flagged; 9.6 is not; 9.49 is; either main reading better | §3.2 | active |
| VAR-11 (×4) | beating only one main reading, however far, is not enough (CTC and decoder; paired main only, other main only) | §3.2 | active |
| VAR-12 | one variant that beats both is enough; the span is listed once; a span whose variants don't, or with no variant, is not flagged | §3.2 | active |
| VAR-13 (×4) | the flag uses the sentence CE when the variant crosses or both main readings cross: a span CE that would flag does not, and a sentence CE that flags does | §3.1–3.2 | active |
| VAR-14 | computing the flag leaves the records unchanged; `summarize` and `group_cis` are the same with and without the variant records, before and after; no main-summary key mentions variants | §3.2 | active |
| VAR-15 (×5 + 1) | hand-computed toy table: count and share per format and overall, `latin_adjacent` counted separately, `None` shares for empty denominators, every flagged span listed (latin ones too) | §3.2 | active |
| VAR-16 | the rows are `summarize`'s rows in its order; `n_main` and `n_latin_adjacent` equal its `n_main` and `n_latin_adjacent_scored` | §3.2; 0001 §8 | active |
| VAR-17 | refuses mixed datasets and a variant without its main pair | 0001 §8 | active |
| VAR-18 | public names; `VariantComparison` is a frozen dataclass with the proposed fields | §3.3 | active |
| VAR-19 | no CI key in any row or comparison | §3.1 | active |
| VAR-20 (`data`) | the recorded FLEURS run `20261126-fleurs-full-10b351a`, read-only: **1 main span** (test/14078229348975221602.wav s0, `cardinal_jud`, 10.22 − 2.00 = 8.22) and **2 `latin_adjacent` spans** (test/12537282641170654080.wav s0, `cardinal_jud`, 9.57 − 0.55 = 9.02; test/2139244420629869820.wav s0, `cardinal_mong`, 6.64 − 1.09 = 5.55) are flagged, all time. Rows: main 6 / 15 / 104 / 227 (352), flagged 0 / 1 / 0 / 0 (1); latin 0 / 6 / 5 / 12 (23), flagged 0 / 2 / 0 / 0 (2). The 36 comparisons are all decoder, all against the cardinal, and reproduce the report §7 "beats the main cardinal (ties)" column: main `cardinal_mong` 0 (1 tie), `cardinal_jud` 1 (0); latin 1 (0) and 1 (0). The run folder is byte-identical afterwards. | §3; FLEURS report §7 | active |
| VAR-21 (`data`) | the TVSpeech gate run `20261126-tvspeech-full-10b351a`: 0 flagged (main 463, latin 7); the 2 `cardinal_nalika` comparisons (1 decoder, 1 CTC) both `"main"` | §3; FLEURS report §7 | active |
| VAR-22 (×4) | only the main reading the variant is **not** paired with crosses (the digit for `cardinal_jud`, the cardinal for `digit_o`): the rule-1 comparison and the flag both use the sentence CE. A span CE that would win (+8, flag) gives `"main"` −5 and no flag; a sentence CE that wins gives `"variant"` +10 and a flag | 0005 §6.1 (was PLAN-21); 0002 cl. 16 | active |
| VAR-23 | a CTC-decided span uses the span score although the digit and the variant cross: `"variant"` +0.3, flagged; the sentence CE is not used | §3.1, §6.1 | active |
| VAR-24 (×6) | rule 1: a margin exactly equal to ε (0.25, and the real EPS via 0.0 − (−0.02)) or ε_dec (10.0 − 9.5) is `"tie"` and not flagged; more than the threshold is `"variant"` and flagged | §6.2 (was PLAN-22) | active |
| VAR-25 | a variant with no decoder score: skipped on a decoder-decided span (not compared, cannot flag; another variant of the span still flags), compared by CTC on a CTC-decided span (flagged, not counted); `n_variants_skipped_no_decoder` time 2, plain 0, overall 2; 0 in every row of the VAR-15 table | §6.2 (was PLAN-22) | active |
| VAR-26 (×6) | rule 1: a margin of exactly −ε (−0.25, and the real EPS via −0.02 − 0.0) or −ε_dec (9.5 − 10.0) is `"tie"`, not `"main"`; beyond it is `"main"`; never flagged. Catches a tie band that is closed at +ε only | §6.2; lead decision at qa Phase B of the 0005 build (2026-11-27) | active |

VAR-20 and VAR-21 also assert `n_variants_skipped_no_decoder == 0` (no variant was over the decoder limit in either run).

The expected FLEURS count comes from the report §7 tables: the "Best of three" column gives 1 main span (`cardinal_jud`) and 2 `latin_adjacent` spans (`cardinal_mong` 1, `cardinal_jud` 1), and the rows "with a variant win or tie" name them with their span CEs. None of the three is `bpe_cross`, so the span CE decides, under every reading of the crossing rule. So yes: the 1 main span and the 2 `latin_adjacent` spans qualify under 0005 §3.2. On the 9 `bpe_cross` FLEURS time spans only the main cardinal crosses, so rule 1 gives the sentence CE there as the §7 table did. The case 0005 §6.1 settled (only the unpaired main crosses) does not occur in the recorded runs, so §6.1 changes no recorded count.

#### eval.run (`tests/test_eval_run_variants.py`, fake model)
The fake's decoder CE is the length of the span reading, so on a "leak" clip the shortest reading wins: "08:30 น." gives cardinal_mong 16 against cardinal 19 and digit 25 (flagged); "02-123-4567" gives digit_o 28 against digit 31 and cardinal 48 (flagged); "06.30 น." after a Latin word gives a flagged `latin_adjacent` span. CTC-decided clips never flag (uniform emissions).

| ID | Checks | Spec | Status |
|---|---|---|---|
| RVAR-00 | guard: the fake run's spans, formats, scorers and variants are what the expected table assumes; no crossing | — | active (passes now) |
| RVAR-01 | summary.json `variant_best` equals `summarize_variant_best` over the run's `scores.jsonl` with its eps and eps_dec; `RunOutcome.variant_best` is the same | §3.2 | active |
| RVAR-02 (×5) | the hand-computed rows: time main 2 / flagged 1, latin 1 / 1; phone 1 / 1; date and plain 1 / 0; overall 5 / 2 (0.4), latin 1 / 1 | §3.2 | active |
| RVAR-03 | with flagged spans, summary.json `summary` is still the reported `summarize` output and `group_ci` still `group_cis`; neither holds a variant key | §3.2 | active |
| RVAR-04 | a run with no scored span records `variant_best: null` and `RunOutcome.variant_best is None` | §3.2 | active |
| RVAR-05 | RUND-10's setup (`โ` = 40 tokens, limit 44): the โมง variant of "10:00 น." has no decoder score on a leak clip (decoder-decided) and a clean clip (CTC-decided). The driver counts 2 (`n_variant_decoder_too_long`); `variant_best` counts 1 skipped (time, overall; plain 0), and the only `cardinal_mong` comparison is the CTC one | §6.2 | active |

### 0005 §4: report-format checks (`tests/test_report_format.py`)
**Which files:** `docs/reports/*-run.md`, minus any name holding `listening-list` (the 0005 §1 listening list is not a run report). The file name names the dataset, `tvspeech` or `fleurs`.

**How markers are read** (qa's reading of the literal markers; a report that fails one is a finding for its author, and the tests are not loosened to fit):
- A line marker may start with a list bullet (`- ` or `* `). `Run id:` and `Commit:` hold only the value, optionally in backticks. `Commit:` is 7–40 lowercase hex.
- In `## Provenance`, each `Run id:` line is followed by its own `Commit:` line before the next `Run id:`.
- A run id names its dataset: it holds `tvspeech` or `fleurs`, as every run id so far does.
- Sections run from the exact heading line to the next `#` or `##` heading.
- Caveat sentences are matched word for word after whitespace is collapsed; markdown emphasis inside one breaks the match.
- Where the caveats apply: the never-pooled sentence in every report; the TVSpeech credit and the decoder-alone upper bound in every report that uses TVSpeech data (its own run, or the gate run a FLEURS report names); the three FLEURS sentences in FLEURS reports.

| ID | Checks | Spec | Status |
|---|---|---|---|
| RPT-00 | both existing run reports are found; each file name names one dataset. Skips only when the whole `docs/` is absent (P2, user-approved 2026-12-02; the Docker image). An empty or missing `docs/reports/` still fails, since this is the guard against the parametrized siblings skipping on an empty parameter set | 0005 §4; 0005 §7 | active (passes now) |
| RPT-00b | self-check of the selection: a listening list is excluded by name, even one named `*-run.md`; other files are ignored | 0005 §1, §4 | active (passes now) |
| RPT-01 (×2) | a `## Provenance` section with a `Run id:` line and its `Commit:` line for each run; no run named twice | §4; was PROP-10a/10e (marker rule) | active (fails now: `### Provenance`, no lines) |
| RPT-02 (×2) | every run id names its dataset; a TVSpeech report names a TVSpeech run; a FLEURS report names a FLEURS run and its TVSpeech gate run | §4; 0002 ch. 6 | active (fails now) |
| RPT-03 (×2) | a `## Dropped clips` section that lists clip ids or says "none" | §4; was PROP-10a | active (fails now) |
| RPT-04 (×2) | a line starting `Prior check:` that gives "<gap> points" | §4; was PROP-10c | active (fails now) |
| RPT-05 (×9) | the exact caveat sentences: TVSpeech report 3 (credit, never pooled, upper bound), FLEURS report 6 (credit, never pooled, without ground truth, sentence-id grouping, trained on FLEURS, upper bound) | §4; was PROP-10b, 10d | active (fails now) |
| RPT-06 (×2, `data`) | each named run folder exists under `data/runs/` with a run of its dataset; the `Commit:` value is a prefix of the `git_commit` in summary.json and run_manifest.json | §4; 0001 §9; was PROP-10e (commit part) | active (fails now: no markers) |
| RPT-07 (×2, `data`) | the ids in `## Dropped clips` are exactly the union of the named runs' `dropped_clip_ids` (FLEURS 13, TVSpeech 0); "none" when that is empty | §4; 0001 §2, §9; was PROP-10a | active (fails now) |
| RPT-08 (×2, `data`) | the gap on every `Prior check:` line equals, to its printed decimals, `prior_check.gap_points` of each named TVSpeech run and `fleurs_report_gate.gap_points` of each named FLEURS run | §4; 0002 ch. 6; was PROP-10c | active (fails now) |
| RPT-09 (`data`) | the FLEURS report contains the full clip id of every span `variant_best_spans` flags in its named FLEURS run (today the three of VAR-20) | 0005 §3.2; was PROP-08b | active (fails now: no `Run id:` line and no `eval.variants`) |

**0005 §6.5 lines (were PLAN-23)**, read with the same bullet and backtick rules:
- `Settings: eps=<n>, eps_dec=<n>, leak_threshold=<n>, n_resamples=<int>, seed=<int>`, keys in that order, exactly once in each run's block (its `Run id:` line up to the next one), none before the first run.
- The verdict: exactly one of the whole lowercase words `passed`, `flagged`, `undefined` on each `Prior check:` line (False → passed, True → flagged, None → undefined).
- `sha256 <file>: <64 lowercase hex>` lines in a run's block; `<file>` is relative to that run's folder or absolute. qa reading, so that the check is not vacuous: each run's block has at least one, and no elided (prefix…suffix) hash remains in `## Provenance`. Hashes elsewhere in a report (e.g. the model weights in §1) are not checked by RPT-14/15; RPT-16 checks that each belongs to some local file.

| ID | Checks | Spec | Status |
|---|---|---|---|
| RPT-10 (×2) | one well-formed `Settings:` line per run's block | §4, §6.5 (was PLAN-23) | active (fails now: no `## Provenance`) |
| RPT-11 (×2, `data`) | its values equal the run's summary.json `eps, eps_dec, leak_threshold, n_resamples, seed` | §6.5; 0001 §9 | active (fails now) |
| RPT-12 (×2) | exactly one verdict word on every `Prior check:` line | §4, §6.5 | active (fails now: no `Prior check:` line) |
| RPT-13 (×2, `data`) | the verdict matches every named run's flag (TVSpeech `prior_check.flag`, FLEURS `fleurs_report_gate.prior_check_flag`), which must agree | §6.5; 0002 ch. 6; was PROP-10c (verdict part) | active (fails now) |
| RPT-14 (×2) | hashes in Provenance are full `sha256 <file>: <hex>` lines inside run blocks, at least one per run; no elided hash left there | §6.5; was PROP-10e (hash part) | active (fails now) |
| RPT-15 (×2, `data`) | each named file exists and has that sha256 | §6.5; 0001 §9; was PROP-10e | active (fails now) |
| RPT-16 (×2, `data`) | every sha256 printed anywhere in the report, full (64 hex) or elided (8 hex…4 hex), is the sha256 of a file under the data root's `runs/`, `results/` or `interim/manifests/` (files up to 64 MB), or a 64-hex value in a run's `run_manifest.json` (the weights' sha256). It does not tie a hash to the file named next to it. Added in qa Phase B of the 0005 build: FLEURS report v1 and v2 printed `compare_vs_b69f3be.json` as `a0b60d9a…5715` (the file ends in 1715), outside the Provenance run blocks | 0001 §9; was PROP-10e | active |

"No pooled figure" stays a manual check, as PROP-10d proposed; the never-pooled sentence is RPT-05.

### 0005 §5: Docker image, static checks (`tests/test_docker_static.py`)
No Docker daemon needed. DOCK-01 … 06 skip when the tree has no `Dockerfile`/`.dockerignore` (reason reworded by P3, 2026-12-02: "not merged yet, or running inside the image"; the condition is unchanged). DOCK-07 skips unless the tree has both the `Dockerfile` and `animations/`. The `.dockerignore` matcher in the test follows Docker's rules for the patterns in use: `*`, `?`, `[...]`, `**`, `!`, root anchoring, and a match on a parent excluding everything below it.

| ID | Checks | Spec | Status |
|---|---|---|---|
| DOCK-01 | `.dockerignore` keeps out of the build context: data (raw, interim, runs), model weights and their HF metadata, rendered media and extracted animation JSON, `.env*` at any depth, credential and key files, token stores (`.netrc`, `.pypirc`, `.git-credentials`, `.cache/huggingface/token`, `hf_token*`, `.ssh/`, `.aws/`), `config.y*ml`, `.claude/` with every worktree, `.git`, `.venv/`, `logs/`, `user_files/`, `external_files/` | 0005 §5 ("weights and data mounted rather than baked in", ".dockerignore keeps credentials and data out") | active |
| DOCK-02 | `.dockerignore` keeps `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, `src/` (incl. `src/masked_asr_alignment/data/`) and `tests/` | 0005 §5 | active |
| DOCK-03 | no `ADD`; every `COPY` and `RUN --mount=type=bind` from the context uses only the allowlist `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, `src`, `tests` | 0005 §5 | active |
| DOCK-04 | final stage: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `MASKED_ASR_MODELS_DIR` and `MASKED_ASR_DATA_DIR` set; last `USER` is not root; every `uv sync` has `--frozen`, no pip / `uv add`; no curl, wget, HF download, `from_pretrained`, `trust_remote_code` or git clone in RUN/CMD/ENTRYPOINT; no ARG/ENV name that looks like a secret | 0005 §5; CLAUDE limits (offline, no `trust_remote_code`) | active |
| DOCK-05 | every `python:` base image tag (ARG defaults resolved) starts with `.python-version` | 0005 §5 ("Python 3.13") | active |
| DOCK-06 | final stage installs `libcairo2`, a pango runtime, `ffmpeg`, `fontconfig` and a font package that covers Thai | 0005 §5 ("with the Manim system libraries") | active |
| DOCK-07 | either no file in `animations/` uses a LaTeX-backed mobject (MathTex, Tex, DecimalNumber/Integer without `mob_class`, NumberLine/Axes with `include_numbers=True` and no `label_constructor`, …), or the final stage installs LaTeX | 0005 §5 (the image renders the animations); Phase B of the side tasks, B1 | active (fails on the two branches combined at 02afab3 + 5a20a2f; passes under either fix of B1) |

Lead decision on B1 (recorded with the report): fix (a), `label_constructor=Text` in `animations/comparison.py`, so DOCK-07 is expected to pass with no LaTeX in the image. The test still accepts fix (b) and is unchanged. Re-check round 1 (report §6): on the fixed branches combined (b35d5b8 + af1a180), all 65 DOCK items pass, DOCK-07 included. They also pass on main at 12bdb66, where both branches are merged. No DOCK item checks `docs/build/docker.md`; the doc's content (N4, N7) is a manual check in the report.

### 0005 §5: method animations, frame check (`tests/test_animation_frame.py`)
Added by a lead decision in Phase B of `manim-animator/container-font` (the builder proposed the check). Data test: it is marked `data` and also skips when the extracted animation JSON is missing (`media/animation_data/`, found upwards from the repo, or `MASKED_ASR_ANIM_DATA`), or when the tree has no `animations/`. Each font configuration runs once per session in a subprocess, `tests/_anim_frame_runner.py`:
- every scene runs as a Manim dry run (no frames, no video), with Manim's media folder in `tmp_path`;
- after every `Scene.play` and once at the end, it checks each visible `Text` / `MarkupText` (some glyph with fill opacity > 0) against the frame (±frame_width/2, ±frame_height/2, tolerance 1e-6);
- outbound sockets are refused, and the run reads `data/` only for the scenes' own `scores.jsonl` hash check;
- a forced font replaces `style.THAI_FONT` after import (and sets `MASKED_ASR_ANIM_FONT`), so the check also runs on trees that predate that variable.

| ID | Checks | Spec | Status |
|---|---|---|---|
| ANIM-01 (×5, `data`) | each of the five scenes (AlignmentPathDigitYear, AlignmentPathCardinalYear, SpanMaskWindow, CandidateComparison, DigitLeakDecoder) runs without error, plays at least one animation, and keeps every visible Text inside the frame, with the font `style.py` picks on this machine (`MASKED_ASR_ANIM_FONT` is removed from the environment) | 0005 §5 (the animations render in the image); lead decision in Phase B of `manim-animator/container-font` | active (passes on the Mac at 27b5dfa and ded0d28; in the image fails ×5 at 27b5dfa, the container overflow, and passes at ded0d28; since 2026-12-08 skips without `manim`, the optional `animations` extra) |
| ANIM-02 (×15, `data`) | the same with the Thai font forced to Waree (the image's font), DejaVu Serif (Pango's default in the image when no font is named) and Verdana (a wide sans on macOS); each case skips if that font is not installed | as ANIM-01; README "the layout does not depend on one font's widths" | active (Verdana fails ×5 at 27b5dfa on the Mac, passes at ded0d28; Waree and DejaVu Serif fail ×10 at 27b5dfa in the image, pass at ded0d28; since 2026-12-08 skips without `manim`, and with "manimpango is not installed" rather than "font not installed" if only `manimpango` is missing) |

ANIM-01 alone does not reproduce the container overflow on a Mac (Sukhumvit Set fits at 27b5dfa); ANIM-02 with Verdana does. The Verdana case goes beyond the lead's "matching layout is enough" for the image font; see the report's open questions. Overlap between texts, and N11 (the tie band over the 0 label), stay manual checks on rendered stills.

### 0006: generic TSV + audio input (`tests/test_data_tsv_input.py`)
Fake folders `<tmp>/raw/my-set/` with a TSV and 16 kHz mono PCM_16 noise WAVs; the data root is `tmp_path`. Five transcripts hold digits, `,`, `.`, `/`, `-`, a `"` quote, Thai digits, a double space and U+200B. No model is run.

| ID | What it checks | Spec | Status |
|---|---|---|---|
| TSV-01 | `DEFAULT_LICENSE`, `DEFAULT_SPLIT`, `AUDIO_DIR_NAMES` values | dec. 2 | active |
| TSV-02 (×9) | `check_dataset_name` refuses `tvspeech`, `fleurs_x`, `fleurs`, `fleurs_th_th`, `Bad-Name`, `bad name`, `""`, `x.y`, a Thai name | dec. 2 | active |
| TSV-03 (×4) | accepts `partial_gigaspeech2`, `x`, `set_2`, `my_fleurs` (only a *leading* `fleurs` is refused) | dec. 2 | active |
| TSV-04 | `load_tsv_input` applies the name rule (`ValueError`) | dec. 2 | active |
| TSV-05 | 2-field lines give clips in TSV order; each transcript's UTF-8 bytes equal the TSV field's | dec. 2 "kept unchanged" | active |
| TSV-06 (×2) | a 3-field or 1-field line is `ValueError` (its WAV exists, so the field count is the only fault) | dec. 2 | active |
| TSV-07 | a duplicate id is `ValueError` naming the id | dec. 2 | active |
| TSV-08 | an empty id is `ValueError` | dec. 2 | active |
| TSV-09 | a missing `<id>.wav` is `ValueError` naming the id | dec. 2 (1:1) | active |
| TSV-10 | an extra WAV is `ValueError` naming it | dec. 2 (1:1) | active |
| TSV-11 (×2) | `audio/` and `matched_audio/` are both found | dec. 2 | active |
| TSV-12 | `tsv=` and `audio_dir=` (relative to the folder) select one of two TSVs and a non-standard audio folder; `source_revision` is that TSV's sha256 | dec. 2 | active |
| TSV-13 | two TSVs and no `tsv=` is `ValueError` | dec. 2 | active |
| TSV-14 | Clip fields: dataset = name; `audio_row` None; `audio_path` relative and resolving to the WAV; `source_name` `<id>.wav`; `source_revision` TSV sha256; licence and split defaults; FLEURS fields and `gender` None; rate, `n_samples` and duration from the header | dec. 2 | active |
| TSV-15 | `license=` and `split=` are passed through | dec. 2 | active |
| TSV-16 | the `Clip` fields are still the GRP-08 set, and loading writes nothing under the root | dec. 2, GRP-08 | active |
| TSV-17 | `build_tsv_input`: manifest at `interim/manifests/<name>.jsonl` plus meta; 30.5 s dropped and listed with its duration, exactly 30 s kept; counts 5/4/1; meta `source_revision`, `license`, `sources.tsv.sha256`, `sources.wav_sha256` (every WAV); `read_manifest` gives the loader's kept clips; the input folder is byte-identical | dec. 2 | active |
| TSV-18 | CLI `--tsv-input/--name/--license/--split` returns 0 and writes only `<name>.jsonl` and `.meta.json` | dec. 2 | active |
| TSV-19 | CLI `--tsv` and `--audio-dir` | dec. 2 | active |
| TSV-20 (×4) | CLI with `--name tvspeech`, `fleurs_x`, `Bad-Name`, or no `--name`: non-zero exit or `ValueError`, and no `interim/` | dec. 2 | active (passes now only because the option is unknown) |
| TSV-21 | `BUILDERS` is still FLEURS + TVSpeech only; `--dataset partial_gigaspeech2` is an argparse error (exit 2) | dec. 2 | active (guard; passes now) |
| TSV-22 | the loaded clips' dataset is not `run.TVSPEECH`, does not start `fleurs`, and has `grouping_key` None; `detect_spans` finds `1,250` in a loaded transcript (existing functions only) | dec. 3 | active |
| TSV-23 (`data`) | the real `data/raw/partial-gigaspeech2`, loaded with root = the data folder and nothing written: TSV ids = WAV stems 1:1, 8,305; clip ids in TSV order; dataset `partial_gigaspeech2`; all 16 kHz and mono; `source_revision` the TSV sha256; 0 dropped; 10.71 h (±0.01) | Evidence, dec. 3 | active |
| TSV-24 | an empty transcript (`id<TAB>`, its WAV present) is `ValueError` naming the id | lead decision 1 (was PLAN-24) | active |
| TSV-25 | leading and trailing spaces in a transcript are kept, byte for byte | lead decision 2 (was PLAN-25) | active |
| TSV-26 | both `audio/` and `matched_audio/` present (same WAVs) without `audio_dir` is `ValueError`; `audio_dir="audio"` then loads | lead decision 3 (was PLAN-26) | active |
| TSV-27 (×2) | a folder outside the data root, or an absolute `audio_dir` outside it, is `ValueError` | lead decision 4 | active |

The lead decisions are research-lead's answers of 2026-12-03 to the Phase A questions, within 0006 dec. 2.

### 0007: the per-span winners file (`tests/test_eval_winners.py`)
Hand-written fake run folders in `tmp_path`: 11 scored spans as records shaped like `eval.run._record` (CTC and decoder-decided, two ties, |Δ| = ε and |ΔDEC| = ε_dec exactly, a `bpe_cross` span, a `latin_adjacent` span, a `variant_best` span), and 8 exclusion items shaped like `_Counts.add` (3 excluded spans, 1 approximation without a span_id, 4 flag items for scored spans). The run's eps and eps_dec are 0.25 and 0.5: exact in binary, and eps is not the code default. No model, no audio.

**All 18 items are `retired` since 0008 (2026-12-04)**: the per-span output is retired, and `tests/test_eval_winners.py` now holds WINC-01 … 32 (next section). The rules they checked live on in the WINC item named in each row. These WIN IDs are not the align.window items WIN-01 … 10, which are unrelated and stay `active`.

qa reading pinned here, pending research-lead (Phase A question 1; later 0007 clarification 1): an excluded span is an exclusions.jsonl item with a span_id whose span has no score record; items that only flag a scored span (`latin_adjacent`, `bpe_cross`, `tv_arabic_digits`, `variant_decoder_too_long`) add no row.

| ID | What it checks | Spec | Status |
|---|---|---|---|
| WIN-01 | returns the path written; one row per span (no duplicate), each with every 0007 field; no `<out>.tmp` left | dec. 1, 3, 6 | retired (0008): replaced by WINC-01 |
| WIN-02 | scored spans in record order (not sorted), then excluded spans in exclusions.jsonl order | dec. 3 | retired (0008): replaced by WINC-02 |
| WIN-03 | status, winner, scorer, signed delta and threshold per span from the run's eps/eps_dec; reason null when scored; the winner equals `metrics.winner` on `span_results_from_records` | dec. 2, 3 | retired (0008): replaced by WINC-05 |
| WIN-04 (×2) | CTC Δ = +ε and −ε exactly is a winner (cardinal, digit), not a tie, as `metrics.span_winner` | dec. 2 (strict) | retired (0008): replaced by WINC-06 |
| WIN-05 | a CTC tie and a decoder tie stay in the file: winner, winner_text, winner_reading null; both texts, delta and threshold set | dec. 3, 4 | retired (0008): replaced by WINC-12 |
| WIN-06 (×2) | `digit_leak` spans: scorer decoder, ΔDEC on the span CE with ε_dec, against the CTC Δ and the sentence CE; ΔDEC = −ε_dec exactly is a digit winner | dec. 2; 0002 ch. 1 | retired (0008): replaced by WINC-07 |
| WIN-07 | a decoder-decided `bpe_cross` span (only its cardinal record crosses) uses the sentence CE: ΔDEC +3, cardinal, though the span CE says digit; flag `bpe_cross` true | dec. 2, 3; 0002 ch. 4, cl. 16 | retired (0008): replaced by WINC-08 |
| WIN-08 | winner_text is the winning main record's text; winner_reading is it sliced with that record's own offsets (not the digit's, not span_text); digit_text, cardinal_text and identity fields from the records | dec. 3 | retired (0008): replaced by WINC-09 |
| WIN-09 | flags per span (latin_adjacent, digit_leak, bpe_cross, multi_span); the latin_adjacent span is a winner row, flagged | dec. 3, 4 | retired (0008): replaced by WINC-10 |
| WIN-10 | variant_best noted with best_variant (reading name) and best_variant_text; the winner and its text stay the main cardinal's; flagged spans = `variants.variant_best_spans`; others false and null | dec. 3, 5 | retired (0008): replaced by WINC-11 |
| WIN-11 | excluded rows: status excluded, reason, dataset from summary.json, format and span_text from the item; winner, texts and delta null; no row for an item without span_id or for a flag item | dec. 3, 4 | retired (0008): replaced by WINC-13 |
| WIN-12 (×3) | `out` in run_dir (a file in it; run_dir itself with overwrite; `other/../runs/run1/scores.jsonl` with overwrite) is ValueError and nothing changes under tmp_path | dec. 6 | retired (0008): replaced by WINC-23 |
| WIN-13 | an existing out is FileExistsError without overwrite (unchanged); replaced with overwrite | dec. 6 | retired (0008): replaced by WINC-24 |
| WIN-14 (×6) | eps or eps_dec absent or null in either file, or unequal between them, is ValueError and nothing is written | dec. 2, 6 | retired (0008): replaced by WINC-25 |
| WIN-15 | run folder byte-identical after an export and an overwriting export; the two outputs identical | dec. 1 | retired (0008): replaced by WINC-26 |
| WIN-16 | `python -m masked_asr_alignment.eval.winners --help` exits 0 and names `--run`, `--out`, `--overwrite` | dec. 1 | retired (0008): replaced by WINC-27 |
| WIN-17 | `main(argv)` returns 0 and writes the same bytes as `export_winners`; `--overwrite` accepted | dec. 1 | retired (0008): replaced by WINC-28 |
| WIN-18 (`data`) | recorded run `20261125-tvspeech-full-b69f3be`, output in tmp_path: 470 scored rows (= `n_spans`); 463 main rows (= `n_main`); 7 latin_adjacent; ties = `n_ties`; cardinal rate with ties as half = `win_rate_cardinal` (0.860); decoder rows = `n_decoder_decided`; 316 excluded rows, all single_digit; folder unchanged | dec. 2, 4; order of work step 3 | retired (0008): replaced by WINC-32 |

### 0008: the per-clip winners file (`tests/test_eval_winners.py`)
Fake runs in `tmp_path`, built the way `eval.run._process_clip` builds a run: the real `prenormalize`, `detect_spans` (or `recover_spoken_spans` for `tvspeech`), span ids s0, s1, …, `single_digit` exclusion items, `make_candidates` for the records, with hand-chosen scores and windows W. The main run (`fleurs_th_th`) has 17 clips in a non-sorted manifest order: multi-span clips, CTC and decoder winners, ties, |Δ| = ε and |ΔDEC| = ε_dec exactly, a `bpe_cross` span, a `latin_adjacent` span, two qualifying variants on one span, single digits (5, 7), the four non-single-digit exclusion reasons, and two clips with no number. A second run has 4 TVSpeech clips (number words, a single digit word, an approximation). Expected texts are hand-written. eps 0.25, eps_dec 0.5. No model, no audio.

qa readings, adopted by the lead in 0008 clarification 4: `unclear_spans` in span order; a tie's and an excluded span's `reading` is null and `reading_text` equals `span_text`; `reason` null on a winner and a tie (0007 dec. 3), the exclusion reason on an excluded span; a tie shown as "tie", one line per unclear clip, and "partial" in the printed summary, which is otherwise matched loosely (WINC-29 … 31). The single-digit span fields are 0008 clarification 3 (WINC-34).

| ID | What it checks | Spec | Status |
|---|---|---|---|
| WINC-01 | returns the path written; one line per manifest clip with every 0008 clip field and every span field; dataset from the manifest; no `<out>.tmp` left | dec. 3, 6 | active |
| WINC-02 | full run: every manifest clip, no_numbers included, in manifest order (not sorted); span ids s0, s1, … in order | dec. 3, 5 | active |
| WINC-03 | clip status (clear / unclear / no_numbers) and unclear_spans (the tie and excluded span ids, span order) for all 17 clips | dec. 2, 3, 4 | active |
| WINC-04 | text built right to left: hand-written texts for all clips (several replacements per clip); source_text = prenormalize(transcript) (f09's "น." → นาฬิกา); text = source_text with each span swapped for reading_text, so text outside the spans is byte-identical; spans = detect_spans | dec. 2 | active |
| WINC-05 | per scored span: status, reading, scorer, signed delta, threshold with the run's eps/eps_dec; reading = `metrics.winner` on `span_results_from_records`; reason null | 0007 dec. 2; dec. 3 | active |
| WINC-06 (×2) | CTC Δ = +ε and −ε exactly is a winner, replaced in the text, clip clear | 0007 dec. 2 (strict) | active |
| WINC-07 (×2) | digit_leak spans: decoder, ΔDEC on the span CE with ε_dec, against the CTC Δ and the sentence CE; ΔDEC = −ε_dec exactly is a digit winner | 0007 dec. 2; 0002 ch. 1 | active |
| WINC-08 | decoder-decided `bpe_cross` span (only the cardinal crosses): sentence CE, ΔDEC +3, cardinal; text "ได้เก้าสิบคะแนน" | 0007 dec. 2; 0002 ch. 4, cl. 16 | active |
| WINC-09 | reading_text = the winning main record's text[span_start:span_end] (its own offsets), hand-written for 11 winners, never span_text | dec. 2, 3 | active |
| WINC-10 | flags latin_adjacent, digit_leak, bpe_cross per scored span; the latin_adjacent span's winner goes into the text, clip clear | 0007 dec. 3, 4; dec. 3 | active |
| WINC-11 | variant_best: of two qualifying variants the larger margin over the better main wins (cardinal_jud, the later record); the text keeps the main cardinal; flagged = `variants.variant_best_spans`; others false and null | 0007 dec. 5, cl. 2 (refined); dec. 2 | active |
| WINC-12 | a CTC tie, a decoder tie and a tie beside an exclusion: kept as written, reading null, delta, threshold and times given; clip unclear, span listed, text = source_text | dec. 2, 3, 4 | active |
| WINC-13 (×5) | vocab_skip, decoder_too_long, clip_error (×2), candidate_error: status excluded, reason, format, span_text; kept as written; scores, flags, variant fields and times null; clip unclear | dec. 2, 3; 0007 cl. 3 | active |
| WINC-14 | single digits "5" → ห้า, "7" → เจ็ด; status single_digit, not unclear; times, scores and variant fields null; a single-digit-only clip and a clip with a winner are clear | dec. 2, 3 | active |
| WINC-15 | no_numbers clips: spans [], unclear_spans [], text = source_text, duration given | dec. 2, 3 | active |
| WINC-16 | duration = round(duration_s, 3), a JSON number, for every clip (no_numbers too); hand values 4.568, 3.333, 2.0, 1.234, 0.988 | dec. 3b | active |
| WINC-17 | span_start / span_duration = W start and W end − W start via `frames_to_seconds`, rounded to 3 decimals, JSON numbers, for winners and ties (hand values 0.5/0.72, 1.4/1.26, 0.2/0.6); null for single_digit and excluded | dec. 3a | active |
| WINC-18 | tvspeech: spans by recover_spoken_spans; ร้อยยี่สิบบาท and ยี่สิบห้า replaced by the digit reading; single digit ห้า stays ห้า; an approximation clip is no_numbers, unchanged | dec. 2 | active |
| WINC-19 | partial run (4 of 17 selected): only the clips in the run files, in manifest order; the selected clip without numbers and the unselected clips are not written | dec. 5 | active |
| WINC-20 | signature `(run_dir, manifest, out, *, overwrite=False)`; CLI without `--manifest` exits 2 and writes nothing | dec. 1 | active |
| WINC-21 (×4) | manifest not the run's: an edited transcript, an appended clip (sha256 differs), no sha256 recorded, another dataset with a matching sha256 → ValueError, nothing written | dec. 1, 6 | active |
| WINC-22 (×2) | a span text differing from the run's span_text (in a score record; in an exclusion item) → ValueError, nothing written | dec. 2 | active |
| WINC-23 (×3) | `out` in run_dir (a file in it; run_dir itself with overwrite; `other/../runs/run1/scores.jsonl` with overwrite) is ValueError and nothing changes under tmp_path | dec. 6 | active |
| WINC-24 | an existing out is FileExistsError without overwrite (unchanged); replaced with overwrite | dec. 6 | active |
| WINC-25 (×6) | eps or eps_dec absent or null in either file, or unequal, is ValueError and nothing is written | dec. 6; 0007 dec. 2 | active |
| WINC-26 | run folder and manifest byte-identical after an export and an overwriting export; the two outputs identical | 0007 dec. 1; dec. 7 | active |
| WINC-27 | `python -m masked_asr_alignment.eval.winners --help` exits 0 and names `--run`, `--manifest`, `--out`, `--overwrite` | dec. 1 | active |
| WINC-28 | `main(argv)` returns 0 and writes the same bytes as `export_winners`; `--overwrite` accepted | dec. 1 | active |
| WINC-29 | printed summary (stdout, stderr or logging at INFO): each status with its count (clear 8, unclear 7, no_numbers 2); each unclear clip on a line with its span ids and reasons ("tie" for a tie); clear and no_numbers clips not listed; the output path | dec. 4 | active |
| WINC-30 | 25 unclear clips: exactly 20 named; counts unclear 25, clear 1 | dec. 4 | active |
| WINC-31 | a partial run's printed summary contains "partial" (case-insensitive) | dec. 5 | active |
| WINC-32 (`data`) | recorded run `20261125-tvspeech-full-b69f3be` with `data/interim/manifests/tvspeech.jsonl`, output in tmp_path: 570 lines in manifest order (n_selected = n_manifest); 463 main spans (= `n_main`), ties = `n_ties`, cardinal rate with ties as half = `win_rate_cardinal` (0.860); 470 scored spans; 316 single_digit spans; no_numbers clips = `n_no_spans`; unclear spans are the ties; durations; each text = source_text with the reading_texts put in; folder unchanged | dec. 2–5; order of work step 2 | active |
| WINC-33 | single digits with a unit, a decimal, a leading zero: "จ่าย 5 บาท" → "จ่าย ห้าบาท", "2.4" → สองจุดสี่, "05" → ศูนย์ห้า, "iPhone 7" → เจ็ด (the `make_candidates` reading with its unit); clips clear | cl. 1 | active |
| WINC-34 | single-digit span fields: status single_digit, reading and reason null, reading_text the Thai reading, latin_adjacent the detected value (True next to iPhone); score, timing, variant fields, digit_leak and bpe_cross null | cl. 3 | active |
| WINC-35 | partial TVSpeech run: a selected clip whose only item is an `approximation` is written as no_numbers; a selected clip with no item is not written | cl. 2; dec. 5 | active |
| WINC-36 (×2) | a span the run files lack (a scored span's records removed; a single_digit item removed) → ValueError, nothing written | cl. 2; dec. 2 | active |

### 0009: CUDA GPU support (decisions 1, 2, 3, 5, 7, 9)
Phase A on `qa-reviewer/phase-a-0009-cuda` (base 67184c2), from the Accepted text in the main checkout (not yet committed when written; the user: "approve 0009 as written"). No test needs an NVIDIA GPU: CUDA, MPS and the CUDA build are faked with monkeypatch, packaging and Docker are checked statically, and the real GPU path is only the server smoke check (decision 9), which runs the `model` items there. The CUDA version is not pinned anywhere (decision 6 waits for Q1): a CUDA index is any `https://download.pytorch.org/whl/cu<digits>`.

**Definition of done, by builder and step (0009 "Order of work"):**
- devops-builder, step 2 (pyproject/uv.lock): PKG-01 … 11, CDOC-01. DOCK-08 … 10, PKG-06, PKG-09 and PKG-11[default] are guards that pass now and must keep passing ("the Mac and the Docker image must be unchanged").
- alignment-engineer, step 3 (`align/`, the run manifest): DEV-00 … 08, TF32-01 … 03, PROV-01 … 06, CDOC-02, CDOC-03; on the Mac with `MASKED_ASR_RUN_MODEL=1` also SMK-02 and SMK-03 (SMK-01 and MOD-08 pass on MPS now). TF32-04 and the MPS/CPU cases of DEV-01 … 03 and DEV-08 are guards that pass now.
- devops-builder, step 5 (CUDA image): CDK-01 … 12, CDOC-04, CDOC-05. They **skip** while the tree has no CUDA target (`Dockerfile.cuda`, or a `runtime-cuda` stage in `Dockerfile`), with the reason "definition of done for 0009 decision 7 (devops-builder, step 5) …". Only these 23 items (CDK-01 … 12 = 21, CDOC-04, CDOC-05) skip for that reason; Phase B of step 5 must see them run, not skip. DOCK-01 … 10 stay strict.
- The user, on the server (decision 9): `MASKED_ASR_DEVICE=cuda MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model`, i.e. every `model` item (MOD-06 … 08, EMI, DEC-12/13, VOC-08 … 10, E2E, SMK-01 … 03) on CUDA.

**Proposed interface (qa; for alignment-engineer):**
- `align.model.DEVICE_ENV = "MASKED_ASR_DEVICE"`.
- `align.model.device() -> str`: `$MASKED_ASR_DEVICE` if set and not empty, matched exactly (case-sensitive, no stripping) against `cuda`, `cuda:N` (N ≥ 0, canonical ASCII decimal: no leading zero, as `torch.device` requires; built so in cb5a3d7, pinned in Phase B, lead to confirm), `mps`, `cpu`, and returned as given; else `cuda` if `torch.cuda.is_available()`, else `mps` if `torch.backends.mps.is_available()`, else `cpu`. Any other value: `ValueError` naming `MASKED_ASR_DEVICE`. A valid value whose device is missing (no CUDA; N ≥ `torch.cuda.device_count()`; no MPS): `RuntimeError` naming `MASKED_ASR_DEVICE`. Never a fallback. An empty value counts as unset, as for `MASKED_ASR_MODELS_DIR`.
- `load_model_a()` resolves the device before reading any model file (qa proposal: fail fast, before 3 GB are loaded).
- `align.model.configure_fp32_numerics() -> None`: `torch.backends.cuda.matmul.allow_tf32 = False`, `torch.backends.cudnn.allow_tf32 = False`, through these legacy flags only (torch 2.15 raises `RuntimeError` on reading them once the newer `fp32_precision` API has been mixed in; checked on this Mac). Needs no GPU, idempotent, called from `_load` or `load_model_a`.
- `align.emissions.clip_log_probs` calls `torch.cuda.synchronize` (or `torch.accelerator.synchronize`) on a `cuda`/`cuda:N` model, as it does for MPS, and still returns CPU fp32.
- `align.model.torch_provenance(dev) -> dict` with exactly `torch_version` (`torch.__version__`), `cuda_version` (`torch.version.cuda`, null on a CPU or MPS build), `gpu_name` (`torch.cuda.get_device_name` of the device's index, the current device for `cuda`; null for `mps` and `cpu`, even on a CUDA build), `tf32` (`{"cuda_matmul": bool, "cudnn": bool}`, read when called).
- `eval.run.run_dataset` adds these four keys to `run_manifest.json` beside `device` and `dtype` (unchanged).
- The fakes patch `torch.cuda.is_available`, `torch.cuda.device_count`, `torch.cuda.current_device`, `torch.cuda.get_device_name`, `torch.backends.mps.is_available`, `torch.mps.is_available` and `torch.version.cuda`; the build must query them through these names.

**Changed:** MOD-08 now asserts `m.device == device()` instead of `m.device in ("mps", "cpu")`, which would fail on CUDA (decision 9: the `model` items run on the selected device). It is stricter, not looser. `tests/conftest.py` skips every `model` item when `MASKED_ASR_DEVICE` names a device the machine lacks (SELF-05, SELF-06).

#### Device selection and numerics (`tests/test_cuda_device.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| DEV-00 | `align.model.DEVICE_ENV == "MASKED_ASR_DEVICE"` | dec. 2 | active |
| DEV-01 (×4) | no env: cuda+mps → cuda, cuda → cuda, mps → mps, neither → cpu | dec. 2 | active (mps and cpu cases pass now) |
| DEV-02 | an empty `MASKED_ASR_DEVICE` counts as unset | dec. 2; qa proposal | active (passes now) |
| DEV-03 (×6) | `cpu` and `mps` win over an available GPU; `cuda`, `cuda:0`, `cuda:1` (2 GPUs), `cuda:7` (8 GPUs) are returned as given | dec. 2 | active (mps case passes now) |
| DEV-04 (×7) | requested but missing → `RuntimeError` naming `MASKED_ASR_DEVICE`, no fallback to MPS or CPU: `cuda` / `cuda:0` without CUDA (with and without MPS), `cuda:1` with 1 GPU, `cuda:2` with 2, `mps` without MPS (with and without CUDA) | dec. 2 ("never falls back silently") | active |
| DEV-05 (×23) | invalid values → `ValueError` naming `MASKED_ASR_DEVICE`, all devices available: `gpu`, `auto`, `tpu`, `xla`, `meta`, `CUDA`, `Cuda`, `" cuda"`, `"cuda "`, `cuda:`, `cuda:x`, `cuda:-1`, `cuda:0,1`, `cuda:1:0`, `cuda0`, `cpu:0`, `mps:0`; since Phase B also `cuda:01`, `cuda:00` (leading zero, which `torch.device` rejects), `cuda:๑`, `cuda:١` (non-ASCII digits), `"cuda\n"`, `"cpu\n"` (trailing newline) | dec. 2; cl. 2 ("matched exactly"); Phase B of `alignment-engineer/cuda-device` | active |
| DEV-06 | `MASKED_ASR_DEVICE=cuda` without CUDA: `load_model_a()` on an empty models folder raises the device `RuntimeError`, not the revision check's | dec. 2; qa proposal (fail fast) | active |
| DEV-07 | the same for an invalid value (`ValueError`) | dec. 2; qa proposal | active |
| DEV-08 (×3) | `clip_log_probs` with a fake model on `cuda`, `cuda:1`, `mps` calls the matching synchronize; the log-probs are CPU, fp32, (50, 80) for 1 s | dec. 2 ("CUDA does the same"); 0001 §5.1 | active (mps case passes now) |
| TF32-01 | `configure_fp32_numerics()` turns both TF32 flags off from on; `torch.get_float32_matmul_precision() == "highest"` | dec. 3 | active |
| TF32-02 | it is idempotent and does not raise on a second call | dec. 3 | active |
| TF32-03 | `_load` or `load_model_a` in `align/model.py` calls it (static; SMK-02 checks the real load) | dec. 3 ("set when the model loads") | active |
| TF32-04 (×10) | no line of `src/` uses `bfloat16`, `float16`, `.half(`, `autocast`, `torch.amp`, matmul precision `high`/`medium`, `allow_tf32 = True`, bf16/fp16 reduced-precision reductions, or `fp32_precision = "tf32"` | dec. 3 ("No bf16 or fp16"); 0000 dec. 1 | active (passes now; a guard) |

#### Provenance (`tests/test_cuda_provenance.py`; the run uses `Fake` of `test_eval_run.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| PROV-01 | `torch_provenance("cpu")` here: exactly the four keys; `torch.__version__`; `torch.version.cuda` (None on the Mac); no GPU name; `tf32` the current flags | dec. 5 | active |
| PROV-02 (×3) | faked CUDA 12.8 build with 2 GPUs: `cuda` and `cuda:0` name GPU 0, `cuda:1` names GPU 1; `cuda_version` "12.8" | dec. 5 | active |
| PROV-03 (×2) | `cpu` and `mps` on that build: `cuda_version` "12.8", `gpu_name` None | dec. 5 | active |
| PROV-04 | `tf32` shows a mixed state (matmul off, cuDNN on) as it is, as plain bools; the dict survives a JSON round trip | dec. 5 | active |
| PROV-05 (×2) | `run_manifest.json` of a fake run on `cuda` / `cuda:1`: `device`, `dtype` "float32", `torch_version`, `cuda_version`, `gpu_name`, `tf32` | dec. 5; dec. 9 step 3 | active |
| PROV-06 (×2) | the same on `cpu` / `mps` with this machine's build: the keys present, `cuda_version` = `torch.version.cuda` (null here), `gpu_name` null | dec. 5 | active |

#### Packaging (`tests/test_cuda_packaging.py`; static, plus `uv export --frozen`, which reads only the lock)
| ID | Checks | Spec | Status |
|---|---|---|---|
| PKG-01 | root: no `cuda` extra, `animations` kept; no `[tool.uv] conflicts` names `cuda` | Cl. 10 ("no `cuda` extra in the root") | active (passes now; a guard) |
| PKG-02 | root: no `[[tool.uv.index]]` at `download.pytorch.org/whl/cu…`; `pytorch-cpu` unchanged (URL, explicit) | Cl. 10; 0005 §7 | active (passes now; a guard) |
| PKG-03 (×2) | root torch / torchaudio sources: only `pytorch-cpu`, each with `sys_platform == 'linux'`, none tied to an extra | Cl. 10; 0005 §7 | active (passes now; a guard) |
| PKG-04 | root uv.lock: no `+cuNNN` / `%2BcuNNN`, no CUDA index URL, no `nvidia-*` / `cuda-*` package; the project provides no `cuda` extra | Cl. 10 ("no `+cu` in the root lock") | active (passes now; a guard) |
| PKG-05 | `cuda/pyproject.toml` and `cuda/uv.lock` exist; the sub-project depends on `masked-asr-alignment` with a `path` source resolving to the repo root; the lock's root-package entry (`editable` / `directory` / `path`) resolves there too | Cl. 10 | active (skips only without a Dockerfile, i.e. inside the CPU image) |
| PKG-06 (×2) | every torch (torchaudio) build in uv.lock and, if present, cuda/uv.lock is one release; only the local tag differs | dec. 1, 8; Cl. 5, 9, 10 | active (passes now; a guard) |
| PKG-07 (×2) | `cuda/pyproject.toml`: an explicit index at exactly `whl/cu132`, no other PyTorch index; torch / torchaudio sourced from it only | Cl. 9, 10 | active (skips as PKG-05) |
| PKG-08 (×2) | `cuda/uv.lock` resolved entries: exactly one torch `2.15.0+cu132` / torchaudio `2.11.1+cu132`, registry `whl/cu132`, a manylinux x86_64 wheel for cp313 (py3 for torchaudio) from `download(-r2).pytorch.org`; no PyPI or `+cpu` build | Cl. 9, 10, 11 (resolved entries, not raw text) | active (skips as PKG-05) |
| PKG-09 (×2) | root `uv export` without extras and with `--extra animations`, for Linux: one torch and one torchaudio, both `+cpu`; no `nvidia-*`, `cuda-*` or `triton` | Cl. 10 ("the Linux CPU default and the CPU Docker image are unchanged") | active (passes now; a guard) |
| PKG-10 | `uv export --frozen --project cuda` (offline): on Linux x86_64 exactly `torch==2.15.0+cu132`, `torchaudio==2.11.1+cu132`, `transformers`, and the root package by path (`-e ../`); on Linux aarch64 and macOS no torch / torchaudio | Cl. 10 (install `uv sync --frozen --project cuda`, Linux x86_64 only) | active (skips as PKG-05) |
| PKG-11 | root `uv export` for macOS: the PyPI torch and torchaudio (no local tag), no CUDA libraries | Cl. 10 ("the Mac install … unchanged") | active (passes now; a guard) |
| PKG-12 | drift guard: every package in both uv.lock and cuda/uv.lock has, in cuda/uv.lock, only versions the root lock also has (torch / torchaudio without the local tag); torch, torchaudio, transformers and numpy must be among the shared ones | Cl. 11 item 4 (extends PKG-06); dec. 8 | active (skips as PKG-05) |

#### Docker (`tests/test_docker_cuda_static.py`; static, no daemon)
| ID | Checks | Spec | Status |
|---|---|---|---|
| DOCK-08 | the CPU image: syntax frontend and both base images are the digests recorded on 2026-12-02 (`docker/dockerfile:1.7@sha256:a57df69d…`, `uv:0.7.8@sha256:0178a92d…`, `python:3.13-slim-trixie@sha256:168d3a5d…`), and no other base | dec. 7 ("same digests"); 0005 §8 | active (passes now; strict) |
| DOCK-09 | `runtime` is the last stage of `Dockerfile` (a plain build is still CPU) and its RUN keeps `assert torch.version.cuda is None` | dec. 7 ("same Dockerfile target … CUDA guard still passing") | active (passes now; strict) |
| DOCK-10 | every `uv sync` of the CPU image is `--frozen --extra animations`, never `--extra cuda`, `--project cuda` or `--all-extras`; no CPU stage on a CUDA base | dec. 1a, 7; Cl. 10 | active (passes now; strict) |
| CDK-01 | every external base of the CUDA image is pinned `@sha256:<64 hex>`; a separate `Dockerfile.cuda` pins its syntax frontend too | dec. 7; 0005 §8 | active (skips without a CUDA target) |
| CDK-02 | the final stage descends from a CUDA image (`cuda` in the name), not a `-devel` one | dec. 7 ("a CUDA runtime base image") | active (skips) |
| CDK-03 | every `uv sync` has `--frozen` and `--project cuda` (or `--project=cuda`, or a path ending in `/cuda`), never `--extra cuda`; no pip install / `uv pip install` / `uv add` | dec. 7; Cl. 10, 11 item 3 | active (skips) |
| CDK-04 | final stage (with its FROM chain): `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `MASKED_ASR_MODELS_DIR`, `MASKED_ASR_DATA_DIR` | dec. 7 (offline, mounted); as DOCK-04 | active (skips) |
| CDK-05 | the last `USER` is not root | dec. 7 | active (skips) |
| CDK-06 | no ADD; COPY and bind mounts from the context only for the DOCK-03 allowlist plus `cuda/pyproject.toml` and `cuda/uv.lock` | dec. 7; as DOCK-03; Cl. 10 | active (skips) |
| CDK-07 (×10) | no curl, wget, HF download, `from_pretrained`, `trust_remote_code`, git clone/lfs in RUN/CMD/ENTRYPOINT | dec. 7; as DOCK-04 | active (skips) |
| CDK-08 | no ARG/ENV name that looks like a secret | as DOCK-04 | active (skips) |
| CDK-09 | a RUN of the final stage asserts `torch.version.cuda` is set; no stage keeps the CPU guard | dec. 7 ("a check that torch.version.cuda is set"); dec. 9 | active (skips) |
| CDK-10 | nothing creates or fills `/models` or `/data` (mkdir, COPY, VOLUME, WORKDIR) | dec. 7 (no weights or data) | active (skips) |
| CDK-11 | no `Dockerfile.cuda.dockerignore` (BuildKit would use it instead of `.dockerignore`) | dec. 7 ("the same .dockerignore") | active (skips) |
| CDK-12 | any `python:` base matches `.python-version` | as DOCK-05 | active (skips) |

#### Docs (`tests/test_cuda_docs.py`; commands in fenced blocks only, continuation lines joined)
| ID | Checks | Spec | Status |
|---|---|---|---|
| CDOC-01 | README has a fenced `uv sync --frozen --project cuda` (`--project=cuda` accepted); no fenced command keeps `--extra cuda` | dec. 1a, 9 step 1; Cl. 10 | active |
| CDOC-02 | README has one fenced command with `MASKED_ASR_DEVICE=cuda`, `MASKED_ASR_RUN_MODEL=1`, `uv run --frozen --project cuda`, `pytest -m model` and `-rs` | dec. 9 step 2; Cl. 1, 10, 11 item 2 | active |
| CDOC-03 | README no longer says "no CUDA support" or "It is not supported now" | 0009 (supersedes the README's 0005 §8 wording) | active |
| CDOC-04 | docker.md: one `docker run … --gpus all` command with `MASKED_ASR_DEVICE=cuda`, `MASKED_ASR_RUN_MODEL=1`, `pytest -m model` | dec. 7, 9 (CUDA image path) | active (skips without a CUDA target) |
| CDOC-05 | docker.md: one `docker run … --gpus all` command with `MASKED_ASR_DEVICE=cuda`, `masked_asr_alignment.eval.run`, `--limit 5` | dec. 9 step 3 in the container | active (skips) |

#### Smoke check on the selected device (`tests/test_cuda_model_smoke.py`, all `model`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SMK-01 | `load_model_a().device` equals `$MASKED_ASR_DEVICE` (else `device()`); every parameter and buffer of whisper and the head is on it (type, and index when given) | dec. 2, 9 | active (passes on MPS now) |
| SMK-02 | after the real load: both TF32 flags False, matmul precision "highest", every floating parameter and buffer fp32 | dec. 3; 0000 dec. 1 | active |
| SMK-03 (`synthetic`) | the TTS fixture run shared with E2E-01/02: `run_manifest.json` has `device` = the model's, `torch_version`, `cuda_version` = `torch.version.cuda`, `gpu_name` exactly when the device is CUDA, `tf32` both False | dec. 5; dec. 9 step 3 | active |

#### Self-checks of the `model` gate (`tests/test_helpers_selfcheck.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SELF-05 (×14) | `conftest.model_device_skip_reason()`: None for unset, empty, `cpu`, available `mps`/`cuda`/`cuda:1`, and for an invalid value (left to `device()`'s `ValueError`, louder than a skip); a reason naming `MASKED_ASR_DEVICE=<value>` for `cuda`/`cuda:0` without CUDA, `cuda:1` with 1 GPU, `mps` without MPS. Since Phase B the gate uses `device()`'s exact rule (`fullmatch`, ASCII digits, no leading zero), so `cuda:01` and `cuda:๑` with 1 GPU and `"cuda\n"` without CUDA are None too (the old `^…(\d+)…$` gate skipped all three) | dec. 9 ("skip cleanly when CUDA is requested but missing"); cl. 2 | active (passes; qa's own gate) |
| SELF-06 | with `MASKED_ASR_RUN_MODEL=1`, a models folder, `MASKED_ASR_DEVICE=cuda` and no CUDA, collection skips a `model` item with that reason and leaves a plain item alone | dec. 9 | active (passes) |

**How these were checked (scratch, session scratchpad, not committed):** a stand-in in a copy of the tree (`device()`, `configure_fp32_numerics()` called first in `_load`, `torch_provenance()`, the CUDA sync, the four manifest keys; a `Dockerfile.cuda` derived from `Dockerfile` on an `nvidia/cuda:…-cudnn-runtime-…@sha256` base with `--extra cuda --extra animations` and `assert torch.version.cuda`; README and docker.md commands; a hand-written pyproject/uv.lock with a cu128 index, the `cuda` extra, a conflict and uv's conflict markers) passes all 131 items of the five static/fake files plus the self-checks; `uv export` reads the hand-written lock, so PKG-09 … 11 ran on it. Seven mutants are each caught: a silent CPU fallback (DEV-04 ×3, DEV-06), no configure call in the loader (TF32-03), no CUDA sync (DEV-08 ×2), a GPU name for MPS (PROV-03, PROV-06), the CUDA image with the CPU guard, an unpinned `-devel` base, `USER root` and its own `.dockerignore` (CDK-01, 02, 05, 09, 11), a bumped CPU digest (DOCK-08), and a CUDA torch for macOS (PKG-11).

### 0010: typhoon-asr-edge replaces model A (decisions 1–16, clarifications 1–9)
Phase A on `qa-reviewer/phase-a-0010-edge` (base `alignment-engineer/edge-conversion` @ db7fe0b), from the Accepted text in the main checkout (uncommitted when written; the user: "Approve 0010", "Add sentencepiece (Recommended)"; choices 6 (a), 9 (a), 13 (a)). 152 new items in 8 files plus `tests/_edge_helpers.py` (pinned values, a reference frame count, a fake tokenizer, synthetic emissions, `EdgeFake`). No test opens the `.nemo`; SAFE-E09 … E14 make any open of it, `tarfile`, `torch.load` or `pickle` fail the test. `model` items read `models/typhoon-asr-edge/` through the new `edge_path` fixture (same `MASKED_ASR_RUN_MODEL=1` gate). Real-tokenizer and real-encoder items are `model`; everything else runs on fakes.

**Counts (model gate off), after clarifications 6–9 (round 2):** the 1147 existing items give 1068 passed, 14 failed (PKG/CDOC of 0009, unchanged), 65 skipped, the same as before any 0010 edit. The 190 new items: 102 failed + 34 errors (the `EdgeFake` fixture cannot patch the missing `align.edge`) = 136 failing for a missing interface; 31 pass now (guards and qa self-checks: CONE-08, CONE-12, SAFE-E01 … E08, CANDS-E07, ERPT-00, ERPT-03, SELF-E01 … E07); 23 skip (21 `model` items, ERPT-01/02 until an edge report exists). With `MASKED_ASR_RUN_MODEL=1` the 21 `model` items run and fail on the missing interface (the 570-clip manifest and the published outputs are found). Round 1 (152 items) is in commits 8f001ce … cf53d87.

**Edits to existing tests (no assertion loosened):** `conftest.py` adds `edge_dir()`, `edge_path`, `model_a_dir()` and `is_edge_item()`; `models_dir()` now returns model A's folder, else the folder holding `typhoon-asr-edge/`, and the collection gate checks per item: an item taking `edge_path` needs `models/typhoon-asr-edge/model.safetensors`, any other `model` item needs model A's folder, as before (cl. 6b; SELF-E04 … E07; SELF-06 unchanged and passing). `models_path` uses `model_a_dir()`. `test_report_format.run_reports()` leaves out `*-edge-*-run.md`. `test_eval_run.Fake.run`, its 3 CLI calls (RUND-13, 14, 22) and the 2 calls in `test_eval_run_model.py` pass `model="model_a"` / `--model model_a` once `run_dataset` has a `model` parameter (`model_a_kw()`, `model_a_argv()`); a no-op today. Option K is decided (cl. 6b), so these stay.

**Proposed interface (qa):**
- `constants`: `EDGE_ID`, `EDGE_REVISION`, `EDGE_NEMO_SHA256`, `EDGE_CKPT_SHA256`, `EDGE_SAFETENSORS_SHA256`, `EDGE_CONFIG_SHA256`, `EDGE_TOKENIZER_SHA256`; front end `EDGE_SAMPLE_RATE` 16000, `EDGE_N_MELS` 80, `EDGE_WIN_LENGTH` 400, `EDGE_HOP_LENGTH` 160, `EDGE_N_FFT` 512, `EDGE_PREEMPH` 0.97, `EDGE_LOG_GUARD` 2^-24, `EDGE_MAG_POWER` 2.0, `EDGE_NORM_EPS` 1e-5, `EDGE_DITHER` 0.0, `EDGE_STFT_CENTER` True; `EDGE_N_LAYERS` 16, `EDGE_D_MODEL` 256, `EDGE_SUBSAMPLING` 8, `EDGE_FRAME_SECONDS` 0.08, `EDGE_FRAMES_PER_SECOND` 12.5; `EDGE_NUM_CLASSES` 2049, `EDGE_BLANK_ID` 2048 (provisional), `EDGE_UNK_ID` 0, `EDGE_DIGIT_PIECE_IDS` 2033 … 2042; `EDGE_EPS`, `EDGE_LEAK_THRESHOLD` (None until fixed). `MAX_CLIP_SECONDS` stays 30.
- `align.edge`: `EDGE_DIRNAME`; `check_edge_files(edge_dir=None) -> {model_id, revision, files}` (sha256 of the three files against constants; the safetensors header's `source_repo` / `source_revision` / `source_nemo_sha256` / `source_ckpt_sha256`; the tokenizer's download record names `EDGE_REVISION`; RuntimeError naming the file; FileNotFoundError when missing; never opens the `.nemo`); `log_mel_features(audio, window, fb)`; `build_edge(state_dict, config)` (strict except `decoder.*` / `joint.*`); `load_edge() -> EdgeModel(module, device, record)` (device first, then the file check, cached).
- `align.emissions.edge_log_probs(audio, sr) -> Tensor[T, 2049]`; `align.window.edge_n_frames(n)`, `frames_to_seconds(window, frame_seconds=FRAME_SECONDS)`; `align.ctc.TooFewFrames(ValueError)`, `ctc_greedy_ids(log_probs, blank)`.
- `align.pieces` (imports `sentencepiece`): `load_tokenizer()`, `encode(text) -> (ids, offsets)`, `encode_target(text)` (VocabError on `<unk>`), `decode(ids)`, `vocabulary()`, `span_pieces(offsets, s, e)`, `piece_cross(offsets, text, s, e)`.
- `numbers.prenormalize(text, *, zwsp_as_space=True)`; edge passes `False`, which removes U+200B, U+200C, U+200D and U+FEFF (cl. 8 (b)); the default keeps model A's behaviour.
- `numbers.make_candidates(..., *, spaced=False)`; edge uses `spaced=True` (cl. 8 (d)).
- `scoring.span_score`: `CandidateScore` gains `n_pieces`, `per_piece`, `piece_cross`; `score_span_edge(log_probs, candidates, encodings, blank=EDGE_BLANK_ID)`; `digit_leak_pieces(log_probs, window, *, threshold, digit_ids=EDGE_DIGIT_PIECE_IDS)`.
- `eval.metrics`: `MODEL_A`, `EDGE`; `SpanResult.model` (default `"model_a"`), `per_piece_digit`, `per_piece_cardinal`, `piece_cross`; edge leak spans left out; `per_piece_flip_share`; `summarize` refuses mixed models and adds `n_piece_cross`, `piece_cross_share`, `digit_leak_share`, `per_piece_flip_share`, `n_per_piece_flip`.
- `constants.EDGE_TVSPEECH_APPROVED_RUN_ID: str | None = None` (cl. 6): the run id (folder name) of the edge TVSpeech run the user approved; set by the lead after the approval, in the same change that records it in 0010's decision log (CONE-11/12 check both).
- `scoring.span_score.score_span_edge` leaves a variant that does not fit out of its result; the driver counts it as `variant_too_few_frames` (cl. 9).
- `eval.run.run_dataset(..., model="edge", eps=None, eps_dec=None, leak_threshold=None, tvspeech_run=None)` and `--model`, `--eps`, `--leak-threshold`, `--tvspeech-run`; records, summary.json and run_manifest.json as in the docstring of `tests/test_edge_run.py`; FLEURS: `main_split`, `validation_summary`, `validation_caveat`. `eval.run_io.span_results_from_records` reads `model` (absent → `"model_a"`). `eval.winners` / `eval.resummarize` accept an edge run.

**Definition of done, by builder (0010 order of work):**
- devops-builder (clarification 5): SPM-01 … 05 (SPM-06 with alignment-engineer); SAFE-E07/E08 keep passing. Phase B also checks by hand that the `uv.lock` diff touches only sentencepiece and the project's own dependency lists.
- alignment-engineer (decisions 3, 4, 6 (a), 7, 8, 9 (a), 10; cl. 11): CONE-01 … 10, SAFE-E09 … E17, LOAD-E01 … E11 (E07 … E11 with `MASKED_ASR_RUN_MODEL=1`; LOAD-E11 is the loader check, ≥ 565 of 570 identical, mismatches listed in a warning), PIECE-E01 … E04, SPM-06, PCE-01 … 07, LEAK-E01 … E03; SAFE-E01 … E06 keep passing. CONE-07 passes with None until PLAN-E01. (Round 2 added PCE-07.) **Cl. 11 and 13 add:** CONV-01 … 12 and CONV-14 … 17, SAFE-E18 and SAFE-E21 (fail until delivered), SAFE-E19/E20 and LIM-03 keep passing, and with `MASKED_ASR_RUN_MODEL=1` CONV-13 (the real `.nemo` converts to b1d44889…7a30 and 37df1e8a…f1f9, and its tokenizer member passes the check against `EDGE_TOKENIZER_SHA256`) and SELF-C02. The command is `masked_asr_alignment.align.edge_convert` (cl. 13); it writes the `__metadata__` keys in the Mac file's order and keeps the exact sha256 check (cl. 13 (a)); it refuses the whole archive for any unsafe member (cl. 13 (b), CONV-06) and refuses a tokenizer member whose sha256 is not `EDGE_TOKENIZER_SHA256`, checked after the listing and before `torch.load` (cl. 13 (b), CONV-14 … 17). It is not required to refuse an out folder that already holds outputs, or to delete an output whose hash does not match (not chosen by the user, cl. 13 (b)). CONV-12, the README line, belongs to this delivery (cl. 13 (d)). `pyyaml` as a direct dependency (cl. 13 (c)) is devops-builder's, with a short qa check; no test item pins it yet. **Cl. 15 adds:** PCE-02 and PIECE-E02 as corrected (cl. 15 (b)), and PCE-01's assertion that a standalone dummy-prefix `▁` at (0, 0) is never a span piece (cl. 15 (c)); the delivered code (`alignment-engineer/edge-core` @ 67baa53) passes all three. LOAD-E11 is **not** changed yet: it still asks for ≥ 565 of 570 identical, because qa's discrimination check found a wrong front-end setting under the proposed 1.0 % CER bound (see "0010 clarification 15 questions").
- thai-number-builder (decision 8; cl. 8 (b)): CANDS-E01 … E06, with CANDS-E07 kept passing. Round 2 added the `prenormalize(..., zwsp_as_space=False)` keyword, so this builder has work even though span offsets do not change (candidate texts and their offsets change; `detect_spans` / `recover_spoken_spans` offsets do not, and all 0001/0003 number tests stay as they are).
- evaluation-analyst (decisions 1, 5, 10 … 14; cl. 6, 6b, 9): EM-E01 … E08, ERUN-01 … 20 (no ERUN-11), GATE-E01 … E09, and at the first edge report ERPT-01 … 03; all existing model A driver tests keep passing with `model="model_a"` (option K). The edge constant `EDGE_TVSPEECH_APPROVED_RUN_ID` (CONE-11) is added as None by whoever adds the other edge constants; the lead sets it later.

#### Constants (`tests/test_edge_constants.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| CONE-01 | `EDGE_ID`, `EDGE_REVISION` (da33d5b…, 40 hex) | dec. 1, 2 | active |
| CONE-02 | the five sha256 values (nemo, ckpt, safetensors, config, tokenizer) | dec. 3; cl. 5 | active |
| CONE-03 | front-end constants as named values, no dither, centered STFT | dec. 4; cl. 1 | active |
| CONE-04 | 16 layers, d256, 8× subsampling, 0.08 s frames, 12.5 fps, consistent with the hop | dec. 4, 7 | active |
| CONE-05 | 2,049 classes, blank 2048 (provisional, named), `<unk>` 0 | dec. 4; cl. 2 | active |
| CONE-06 | `EDGE_DIGIT_PIECE_IDS` = 2033 … 2042 | dec. 10 | active |
| CONE-07 | `EDGE_EPS`, `EDGE_LEAK_THRESHOLD` exist; None or a positive float, leak < 1 | dec. 11 | active (PLAN-E01 pins the values) |
| CONE-08 | `MAX_CLIP_SECONDS` stays 30 | dec. 7 | active (passes now) |
| CONE-11 | `EDGE_TVSPEECH_APPROVED_RUN_ID` exists; None, or a plain run folder name | cl. 6 | active |
| CONE-12 | once set, that id appears in docs/decisions/0010-model-typhoon-asr-edge.md | cl. 6 ("as recorded in the decision log") | active (passes while None) |
| CONE-09 (`model`) | sha256 of the three files recomputed equals the constants | dec. 3 | active |
| CONE-10 (`model`) | model_config.json agrees with the constants; labels have "0" … "9" at 2033 … 2042 and no other piece holds an Arabic digit | dec. 4, 10 | active |

#### Safety (`tests/test_edge_safety.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SAFE-E01 … E06 | static over `src/`: no `torch.load` in any form (since cl. 11: aliases resolved, any reference, not only calls; the only exception is a compliant `torch.load(..., weights_only=True)` call in `align/edge_convert.py`); no pickle-family import (everywhere, the convert module included); `tarfile` only in `data/fleurs.py` and `align/edge_convert.py` (since cl. 11; importlib strings too), no `zipfile`; no `np.load(allow_pickle=…)`; no nemo import (incl. importlib / `__import__`); no code string naming a `.nemo/.ckpt/.pt/.pth/.pkl/.pickle` file (since cl. 11 the convert module may name `.nemo` and `.ckpt` only) | dec. 3, 4; cl. 11 | active (pass now; guards) |
| SAFE-E18 | in `align/edge_convert.py` every torch loader call is `torch.load(..., weights_only=True)`: literal True, given once, no `**kwargs`, no `pickle_module`; at least one call | cl. 11 | active (fails until the module exists) |
| SAFE-E19 | everywhere, the convert module included: no `add_safe_globals` / `safe_globals` / weights-only unpickler internals, no `weights_only=` other than the literal True, no `pickle_module=`, no `getattr(torch…, "load")`, no `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD` string | dec. 3 ("weights_only=False is never used"); cl. 11 | active (passes now; guard) |
| SAFE-E20 | no other file of `src/` imports or runs the convert module (import statements, importlib, `__import__`, runpy); a message naming the command is allowed | cl. 11 ("the edge loader itself still loads only model.safetensors") | active (passes now; guard) |
| SAFE-E21 | in a fresh `python -I`, importing `align.edge` leaves `align.edge_convert` out of `sys.modules` | cl. 11 | active (fails until `align.edge` exists) |
| SAFE-E07, E08 | pyproject and uv.lock have no nemo package | dec. 4 | active (pass now; guards) |
| SAFE-E09 | `check_edge_files` accepts a matching fake folder, returns the record, never touches the `.nemo` / tar / torch.load / pickle | dec. 3 | active |
| SAFE-E10 | another safetensors file → RuntimeError naming it | dec. 3 | active |
| SAFE-E11 (×2) | wrong `source_revision` or `source_nemo_sha256` in the header → refused | dec. 3 | active |
| SAFE-E12 | tokenizer download record naming another revision → refused | dec. 3; cl. 5 | active |
| SAFE-E13 (×2) | changed config or tokenizer → refused | dec. 3 | active |
| SAFE-E14 | missing safetensors → FileNotFoundError | dec. 3 | active |
| SAFE-E15 | `load_edge` runs the file check before reading weights | dec. 3 | active |
| SAFE-E16 | invalid `MASKED_ASR_DEVICE` → ValueError before the file check | 0009 dec. 2; dec. 15 | active |
| SAFE-E17 (`model`) | the real folder passes | dec. 3 | active |

Since cl. 11 the `no_nemo_access` fixture of SAFE-E09 … E14 and E17 also makes `tarfile.TarFile()`, `torch.serialization.load`, `pickle.Unpickler` and, when the module exists, `edge_convert.convert_nemo` / `main` fail the test (stricter; no assertion loosened).

#### The convert command (`tests/test_edge_convert.py`; cl. 11, the user: "Commit a convert command (Recommended)"; cl. 13, the user: "Pin the key order (Recommended)", "Check tokenizer hash, Refuse unsafe archives")
Module and CLI (fixed by cl. 13): `masked_asr_alignment.align.edge_convert`, `convert_nemo(nemo, out_dir) -> {"files": {"model.safetensors": sha256, "model_config.json": sha256}, …}`, `main(argv) -> int` (0 on success; a refusal lets the `RuntimeError` through or exits non-zero), `python -m masked_asr_alignment.align.edge_convert --nemo <path> --out <dir>`. Every refusal is a `RuntimeError`. Expected hashes are read from `constants` when called. The full contract is the test file's docstring. The order of the contract, since cl. 13:
1. `.nemo` sha256, before the tar is opened (CONV-05);
2. the member listing: the whole archive is refused for any unsafe member (CONV-06, cl. 13 (b)); a missing checkpoint, config (CONV-08) or `*_tokenizer.model` (CONV-16) is refused;
3. only the wanted members are read (CONV-07);
4. **the tokenizer member's sha256 against `EDGE_TOKENIZER_SHA256`** (CONV-14, CONV-15; after step 2, CONV-17; before `torch.load`, CONV-14);
5. `torch.load(weights_only=True)` (CONV-09); 6. `yaml.safe_load` (CONV-11);
7. the outputs, with the `__metadata__` keys in the Mac file's order (cl. 13 (a)), and their exact sha256 (CONV-03, CONV-10, CONV-13).

Why the tokenizer check sits at step 4: it needs the member's bytes, so it follows the listing and the read; it is a cheap byte check, so it runs before anything is unpickled, as the `.nemo` check does. `EDGE_TOKENIZER_SHA256` (583a8eff…f1f9) is, by its origin (cl. 5), the sha256 of the **downloaded** `tokenizer/tokenizer.model`, not of the archive member. The conversion record (models-downloaded.md §2, "Tokenizer identity") found the member `b885fe0a…_tokenizer.model` byte-identical to that file, with the same sha256, so one value serves both; CONV-13 confirms it on the real archive with the model gate on. The other two tokenizer members (`*_tokenizer.vocab`, `*_vocab.txt`) have recorded hashes but no constants, and cl. 13 does not ask for them to be checked; no test does.

Synthetic archive: a plain PAX tar with the real member names (`.`, the three tokenizer files, `model_config.yaml`, `model_weights.ckpt`), a 5-tensor checkpoint (fp32 plus an int64 counter) written with `torch.save` by the test, and a small YAML with Thai labels. The `Guard` records every `torch.load` (its kwargs), every member extracted or read (`extract`, `extractall`, `extractfile`, by data offset), and records and raises on pickle, safe globals, a load without `weights_only=True` and, for CONV-05, any tar access. A module that swallows those errors is still caught, because each test asserts `violations == []` and counts the loads.

**Output oracle and a finding.** The Mac's `model.safetensors` header has its `__metadata__` keys in the order `source_nemo_sha256, source_file, source_revision, source_repo, source_ckpt_sha256, converted_by, format`. safetensors 0.8.0 writes the metadata map in a **random order on every call** (measured: 200 saves of the same 7-key metadata gave about 190 different hashes). So a plain `save_file(..., metadata=…)` reproduces b1d44889… only by chance (1 in 5,040). The command must write the header with that order itself; cl. 13 (a) adopts this (the user: "Pin the key order (Recommended)"), and the exact sha256 check stays. qa's oracle does this: safetensors' own bytes, then the header JSON re-serialized compactly with `__metadata__` first in that order, and padded with spaces to the same length. A scratch stand-in built on the oracle converted the real `.nemo` to **exactly** b1d44889…7a30 and 37df1e8a…f1f9 (CONV-13 and SELF-C02 pass with the model gate on). `model_config.json` = `json.dumps(cfg, indent=1, ensure_ascii=False, allow_nan=False) + "\n"`, which round-trips the real file exactly.

| ID | Checks | Spec | Status |
|---|---|---|---|
| CONV-01 | `align/edge_convert.py` defines `convert_nemo` and `main` and calls `main` under `if __name__ == "__main__"` | cl. 11 | active |
| CONV-02 | `python -I -m masked_asr_alignment.align.edge_convert --help` exits 0 and names `--nemo` and `--out` | cl. 11 | active |
| CONV-03 | a matching archive: out/ holds exactly the two files, equal to the oracle byte for byte; the returned sha256 values; tensors and dtypes unchanged (int64 kept); the header metadata and its order; the JSON equals the parsed YAML; one `torch.load`, `weights_only=True`; only wanted members read (checkpoint, config and, since cl. 13, the `*_tokenizer.model` among them); no `nemo` module | cl. 11; cl. 13 (a), (b); dec. 3; cl. 2 | active (stricter since cl. 13: the tokenizer member must be read) |
| CONV-04 | `main([--nemo, --out])` returns 0 and writes the same bytes | cl. 11 | active |
| CONV-05 (×2) | wrong `.nemo` sha256 (expected value differs; file changed by one byte) → `RuntimeError` naming the nemo; the tar is never opened (`tarfile.open`, `TarFile()` guarded), no `torch.load`, nothing written | cl. 11 ("verifies … first") | active |
| CONV-06 (×8) | one unsafe member appended to a good archive (absolute path, `..`, nested `..`, symlink with a wanted name, symlink with another name, hardlink with a wanted name, hardlink inside the archive, FIFO) → `RuntimeError` naming it; nothing extracted or read, no `torch.load`, nothing written. The whole archive is refused, even for a member it would not extract (qa's reading, confirmed by cl. 13 (b): "Refuse unsafe archives") | cl. 11; cl. 13 (b); dec. 3 step 1 | active |
| CONV-07 | extra safe members (`keyword_boosting/translit_nn.pt` holding a planted pickle, a README) are never extracted or read; the command may convert (then the oracle bytes) or refuse | cl. 11 ("extracts only …") | active |
| CONV-08 (×2) | no checkpoint or no config member → `RuntimeError`, nothing written; without the checkpoint, no `torch.load` | cl. 11; dec. 3 | active |
| CONV-09 (×2, API and CLI) | a checkpoint that `weights_only=True` refuses (a planted global) → `RuntimeError` naming `weights_only` (CLI: that or a non-zero exit); exactly one `torch.load`, with `weights_only=True`; the planted object never runs; no safe globals; nothing written; `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1` set and without effect | cl. 11; dec. 3 ("never used") | active |
| CONV-10 (×2) | expected hash of `model.safetensors` or `model_config.json` changed → `RuntimeError` naming that file. It does not require the mismatching file to be deleted (cl. 13 (b): not chosen) | cl. 11 ("checks their sha256 against the Mac's"); cl. 13 (a) (exact check kept) | active |
| CONV-14 (×4: expected sha256 differs / member changed by one byte × API / CLI) | the `.nemo` sha256 matches and every member is safe, but the `*_tokenizer.model` member's sha256 is not `EDGE_TOKENIZER_SHA256` → `RuntimeError` naming the tokenizer (CLI: that error, or a non-zero exit, as CONV-09); no `torch.load`; only wanted members read; nothing written | cl. 13 (b) ("checks the tokenizer inside the archive against `EDGE_TOKENIZER_SHA256` and refuses on a mismatch") | active (new) |
| CONV-15 | the expected tokenizer hash is read when called: a matching conversion, then `EDGE_TOKENIZER_SHA256` changed, then the same call into a fresh folder refuses naming the tokenizer, with no second `torch.load` | cl. 13 (b); the contract ("read … when called") | active (new) |
| CONV-16 | an archive without the `*_tokenizer.model` member → `RuntimeError`, no `torch.load`, nothing written. qa's reading: a hash that cannot be checked is not a match | cl. 13 (b) | active (new) |
| CONV-17 | an archive with both an unsafe member (`../model_weights.ckpt`) and a wrong tokenizer is refused for the unsafe member, before any member is read; no `torch.load` | cl. 13 (b); the contract's order (listing before the tokenizer check) | active (new) |
| CONV-11 | static: no HTTP, Hub, transformers or nemo import (importlib strings too); yaml used only through `safe_load` (and `YAMLError`), which is called | cl. 11 | active |
| CONV-12 | README: the old sentence "There is no conversion command in this repository" is gone and a line shows `-m masked_asr_alignment.align.edge_convert` with `--nemo` and `--out` | cl. 11 (README) | active |
| CONV-13 (`model`) | the real `typhoon_asr_edge.nemo` with the real constants converts into tmp_path to b1d44889…7a30 and 37df1e8a…f1f9; since cl. 13 this includes the real tokenizer member passing the check against `EDGE_TOKENIZER_SHA256` (583a8eff…f1f9); one `torch.load`, `weights_only=True`; models/ unchanged | cl. 11; cl. 13 (a), (b); models-downloaded.md §2 | active |
| SELF-C01 | the oracle round-trips (tensors, metadata), fixes the key order, and is deterministic | qa self-check | active (passes) |
| SELF-C02 (`model`) | the real file's JSON header (read as JSON, nothing unpickled) has `__metadata__` first in the pinned order with the recorded values, and is compact JSON padded with spaces | qa self-check | active |

**Checked against a scratch stand-in** (session scratchpad, `conv-tests/standin`, not committed): every non-`model` item of `test_edge_convert.py`, `test_edge_safety.py` and `test_project_limits.py` passes (55 items; the loader items that need `align.edge` are left out). CONV-02, CONV-12 and SAFE-E21 were checked by hand, because the subprocess uses the editable install and the README was not edited. With the model gate on, CONV-13 and SELF-C02 pass. Each of 12 mutants is caught:
- plain `save_file` metadata order: CONV-03/04/07;
- a `weights_only=False` fallback: CONV-09 ×2, SAFE-E01, E18, E19, LIM-03;
- the sha256 checked after listing: CONV-05 ×2;
- links skipped instead of refused: CONV-06 ×4;
- `extractall` of every member: CONV-07;
- `yaml.load(FullLoader)`: CONV-11;
- no output hash check: CONV-10 ×2;
- `import pickle`: SAFE-E02, LIM-03;
- `from torch import load`: SAFE-E01;
- an ASCII-escaped config: CONV-03/04/07;
- a `.pt` name in the module: SAFE-E06;
- `align/edge.py` importing the module: SAFE-E20.

**Counts (model gate off, this worktree, base b20893e):**
- Before: 1337 items, 1099 passed, 116 failed, 34 errors, 88 skipped.
- After: 1368 items (+31), **1103 passed, 141 failed, 34 errors, 90 skipped**.
- The 31 new items: 26 in `test_edge_convert.py`, SAFE-E18 … E21, and SELF-E07 ×1 (it now covers `test_edge_convert`).
  - 25 fail on the missing module: CONV-01 … 12, SAFE-E18, E21.
  - 4 pass: SELF-C01, SAFE-E19, E20, SELF-E07[test_edge_convert].
  - 2 skip: CONV-13, SELF-C02 (`model`).
- Every existing item has the same outcome as before.

**Cl. 13 round (branch `qa-reviewer/edge-convert-tokenizer`, base fef368a, 2026-12-10).** +7 items: CONV-14 ×4, CONV-15, CONV-16, CONV-17. CONV-03 is stricter (the `*_tokenizer.model` member must be among the members read). The synthetic archive's expected tokenizer hash is set by `ready()` to the synthetic member's sha256, as for the other hashes. No assertion loosened; no other file changed.
- Checked against a scratch stand-in (session scratchpad, `tok-standin`, not committed; the cl. 11 stand-in plus the tokenizer check at step 4): every non-`model` item of `test_edge_convert.py` passes except CONV-12 (the README is not edited in the stand-in), 30 passed. Each of 6 mutants is caught:
  - no tokenizer check: CONV-14 ×4, CONV-15;
  - the check after `torch.load`: CONV-14 ×4, CONV-15;
  - the tokenizer read and checked before the member listing: CONV-06 ×8, CONV-17;
  - the expected value cached on the first call: CONV-15 (alone), CONV-14 ×2 in a full run;
  - a missing tokenizer member let through: CONV-16;
  - (control) `main` letting the `RuntimeError` through instead of returning non-zero: passes, as the contract allows.
- **Counts (model gate off).** This worktree (no `animations` extra): before, at fef368a, 1138 passed, 106 failed, 34 errors, 90 skipped; after, **1138 passed, 113 failed, 34 errors, 90 skipped**. The 7 new failures are exactly CONV-14 ×4, CONV-15, CONV-16, CONV-17 (the module is missing). In the main checkout with the `animations` extra, the base is 1148 / 106 / 34 / 80, so the expected result there is **1148 / 113 / 34 / 80** (the 10 ANIM-02 items that skip here run there).

**Main checkout vs agent worktree (1109 / 78 vs 1099 / 88 at 5b2596e).** The 10 items are ANIM-01 ×5 and ANIM-02[Verdana] ×5 (`tests/test_animation_frame.py`, the scenes AlignmentPathDigitYear, AlignmentPathCardinalYear, SpanMaskWindow, CandidateComparison, DigitLeakDecoder).
- The main checkout's `.venv` has the optional `animations` extra: `manim` and `manimpango` are installed. A worktree's `uv sync --frozen` leaves the extra out, so all 20 ANIM items skip there ("manim is not installed").
- In the main checkout, `media/animation_data` is found and Verdana is installed, so those 10 run and pass.
- The other 10 (ANIM-02 with Waree and DejaVu Serif) skip in both places, because those fonts are not installed on the Mac.
- models/ plays no part: it is found upwards from a worktree too, and the `model` items skip in both places unless `MASKED_ASR_RUN_MODEL=1`.

#### Packaging (`tests/test_edge_packaging.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SPM-01 | sentencepiece is a main dependency | cl. 5 | active |
| SPM-02 | locked once from PyPI with cp313 wheels for macOS arm64, manylinux x86_64 and aarch64 | cl. 5 | active |
| SPM-03 | the locked project lists it | cl. 5 | active |
| SPM-04 | its lock entry has no dependencies | cl. 5 ("touch only that package") | active |
| SPM-05 | importable after `uv sync --frozen` | cl. 5 | active |
| SPM-06 | `align/pieces.py` imports sentencepiece | cl. 5 (no re-implementation) | active |

#### Loader and frames (`tests/test_edge_loader.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| LOAD-E01 (×8) | `edge_n_frames`: 1 s → 13, 2 s → 26, 30 s → 376 (qa derivation: n//160+1, then three halvings) | dec. 7; cl. 1 | active |
| LOAD-E02 (×4) | 0, negative, over 30 s → ValueError | dec. 7 | active |
| LOAD-E03 | `frames_to_seconds` at 0.08 s; 20 ms default kept for model A | dec. 7 | active |
| LOAD-E04 | `TooFewFrames(ValueError)` from `force_align` (incl. repeats) | dec. 7 | active |
| LOAD-E05 | `ctc_greedy_ids` collapses repeats, drops blank | dec. 6 | active |
| LOAD-E06a … d (×7) | `log_mel_features`: shape (80, n//160+1), fp32; deterministic; per-feature mean 0 / std 1; zero fb row finite and constant; uses the given window and fb | dec. 4; cl. 1 | active |
| LOAD-E07 (`model`) | `load_edge`: cached, on `device()`, state dict = file keys minus TDT, equal tensors, fp32, 16 layers, CTC head (2049, 256, 1) | dec. 4; cl. 2 | active |
| LOAD-E08 (`model`) | `build_edge` strict: missing or extra non-TDT key → RuntimeError | dec. 4 | active |
| LOAD-E09 (`model`, ×5) | `edge_log_probs`: (edge_n_frames, 2049), CPU fp32, log-softmax, deterministic | dec. 4, 7 | active |
| LOAD-E10 (`model`) | over 30 s → ValueError | dec. 7 | active |
| LOAD-E11 (`model`, `data`) | loader check: greedy decode of the 570 TVSpeech clips (`interim/manifests/tvspeech.jsonl`, `load_audio`) equals `eval/tvspeech.ctc_greedy.jsonl` on ≥ 99 % (≥ 565); every mismatch listed | dec. 6 (a); cl. 3 | active |

#### Spaced candidates, pieces, W, leak (`tests/test_edge_pieces.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| CANDS-E01 (×9) | spaced texts and reading offsets: plain, price, collapsed runs and stripped ".", ZWNJ removed, ZWSP removed (not a space), BOM + ZWJ removed, date with ปี, Latin removed, phone | dec. 8; cl. 8 (b) | active |
| CANDS-E02 | another span in the context, no spaces inside its reading | dec. 8; 0002 cl. 1 | active |
| CANDS-E03 | spoken TVSpeech span "ยี่สิบ บาท" → reading without the space | dec. 8 | active |
| CANDS-E04 (×14) | invariants: no zero-width char, no double or edge space, no whitespace in the reading, identical context across candidates | dec. 8 | active |
| CANDS-E05 | `spaced=False` (default) keeps the old texts | 0001 §3.5 (history) | active |
| CANDS-E06 (×4) | `prenormalize(..., zwsp_as_space=False)` removes each of U+200B/C/D and U+FEFF (inside, at the ends, before ๆ) | dec. 8; cl. 8 (b) | active |
| CANDS-E07 | the default `prenormalize` is unchanged for model A (U+200B → space) | cl. 6b | active (passes now; a guard) |
| PCE-01 | `span_pieces` overlap rule; none → ValueError; a dummy-prefix piece at (0, 0) is never a span piece, even for a span starting at 0 | dec. 9 (a); cl. 15 (c) | active (changed: + the (0, 0) assertion, cl. 15 (c)) |
| PCE-02 | `piece_cross` on either edge; a leading `▁` space alone does not cross; a span piece with a space inside still crosses through the characters after it (`"ab uvw cd"`, span (3, 6), last piece (5, 9)) | dec. 9 (a); cl. 8 (a); cl. 15 (b) | active (changed: 4th assertion was span (3, 5), offsets to 8; cl. 15 (b), the user: "Approve both (Recommended)") |
| PCE-03 | hand case: W = (2, 7) from the union | dec. 9 (a) | active |
| PCE-04 (×3) | `score_span_edge` against an oracle on random emissions: shared W, sums, per-piece, per-char, sentence CTC (blank 2048), per-candidate piece_cross; a variant never widens W | dec. 9 (a), 12; 0001 §5.3, §6 | active |
| PCE-05 | a main candidate that does not fit → TooFewFrames | dec. 7 | active |
| PCE-06 | exactly one main pair | 0001 §4 | active |
| PCE-07 | a variant that does not fit (7 pieces, 4 repeats, 8 frames) is left out; the mains are scored exactly as without it | cl. 9 | active (was PLAN-E03) |
| LEAK-E01 | max posterior of pieces 2033 … 2042 over W; other pieces and frames do not count | dec. 10 | active |
| LEAK-E02 | `threshold` keyword-only with no default; default ids are the digit pieces | dec. 10, 11 | active |
| LEAK-E03 | exactly the threshold is not flagged | 0001 §7 | active |
| PIECE-E01 (`model`) | vocabulary = config labels; ▁ 1880, digits 2033 … 2042, `<unk>` 0 | cl. 5 | active |
| PIECE-E02 (`model`, ×4) | offsets contiguous and covering; spaces only at a piece's start; decode round-trips; every range non-empty except a leading dummy-prefix `▁` (id 1880) at (0, 0) | dec. 8; cl. 5; cl. 15 (b), (c) | active (changed: the leading (0, 0) `▁` is allowed; an empty range anywhere else, or on another id, still fails; cl. 15 (b), the user: "Approve both (Recommended)") |
| PIECE-E03 (`model`, ×4) | ½ € 数 ° → VocabError; ฅ ฦ ๆ encode without `<unk>` (the 80-char check is gone) | dec. 8 | active |
| PIECE-E04 | `load_tokenizer` refuses another file before parsing | cl. 5 | active |

#### Metrics (`tests/test_edge_metrics.py`; toy table in the file docstring)
| ID | Checks | Spec | Status |
|---|---|---|---|
| EM-E01 | edge spans are CTC-decided, decoder refused; model A rule unchanged | dec. 5 | active |
| EM-E02 | `model` defaults to model A | dec. 1 | active |
| EM-E03 | mixed models → ValueError | dec. 12 | active |
| EM-E04 | leak spans left out: win rate 0.625 (not 0.7), mean Δ 0.0275 | dec. 10 | active |
| EM-E05 | counts and shares per format: n_digit_leak, digit_leak_share, n_piece_cross, piece_cross_share (over n_spans), per-piece flip share | dec. 9 (a), 10, 12 | active |
| EM-E06 | `per_piece_flip_share` = 1/3 | dec. 12 | active |
| EM-E07 | leak spans out of agreement and silver accuracy | dec. 10 | active |
| EM-E08 | reproducible with a fixed seed | 0001 §8 | active |

#### Run driver (`tests/test_edge_run.py`, `EdgeFake`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| ERUN-01 | `model` defaults to "edge" | dec. 1 | active |
| ERUN-02 | 4 files; model A and the decoder never called; edge loaded once | dec. 1, 5 | active |
| ERUN-03 | records: model, scorer ctc, null decoder fields, shared W, per_piece, span_piece_cross, spaced texts | dec. 8, 9, 12 | active |
| ERUN-04 | counted per format: too_few_frames, digit_leak, piece_cross, vocab_skip; ฅ scored | dec. 7 … 10 | active |
| ERUN-05 | leak spans scored, counted, out of n_main | dec. 10 | active |
| ERUN-06 | summary.json and run_manifest.json name model, id, revision, 0.08 s, 12.5 fps; weights record; edge constants only | dec. 12; dec. 1; 0009 dec. 5 | active |
| ERUN-07 | edge thresholds used, model A's EPS / EPS_DEC / LEAK_THRESHOLD ignored | dec. 11 | active |
| ERUN-08 | FLEURS refuses while the edge constants are None, even with explicit values and an approved TVSpeech run; nothing loaded or written | dec. 11 | active |
| ERUN-09 (×2) | FLEURS refuses other eps / leak values, even with the approved run | dec. 11 | active |
| ERUN-10 | calibration (TVSpeech) needs explicit values while unset; eps_dec refused | dec. 11 | active |
| ERUN-11 | (retired in round 2: a model A TVSpeech summary marked the FLEURS run not reportable; cl. 6 makes the edge gate refuse instead, now GATE-E06 [model A run], GATE-E07) | dec. 12 | retired |
| ERUN-12 | FLEURS main result = test split; validation separate with the caveat sentence | dec. 13 (a) | active |
| ERUN-13 | records rebuild edge SpanResults; summary reproduced | dec. 12; 0001 §9 | active |
| ERUN-14 (×2) | resummarize reads an edge run | dec. 1; 0004 §5.2 | active |
| ERUN-15 | winners use 0.08 s frames | dec. 7; 0008 | active |
| ERUN-16 | CLI runs edge by default with exit 0 (no prior-check STOP on edge); unknown model refused | dec. 1; cl. 6 | active |
| ERUN-17 | records without `model` read as model A | dec. 1 | active |
| ERUN-18 (`data`) | every recorded run under data/runs/ reads as model A | dec. 1 | active |
| ERUN-19 | U+200B inside a TVSpeech word is removed in the candidate texts | dec. 8; cl. 8 (b) | active |
| ERUN-20 | a phone span whose two "โอ" variants do not fit: both skipped, counted as `variant_too_few_frames` (phone 2), no `too_few_frames`, span scored and in n_main | cl. 9 | active (was PLAN-E03) |

#### The edge FLEURS gate (`tests/test_edge_run.py`; cl. 6, "TVSpeech run + review")
Mechanism (qa, cl. 6): `run_dataset(..., tvspeech_run=<folder>)` / `--tvspeech-run`; run id = folder name; approved id = `constants.EDGE_TVSPEECH_APPROVED_RUN_ID`, set by the lead after the user approves and recorded in 0010's decision log (CONE-12). All checks run before the model loads; a refusal is a ValueError with nothing written. No accuracy pass mark.

| ID | Checks | Spec | Status |
|---|---|---|---|
| GATE-E01 | the approved, finished edge TVSpeech run with the same constants opens the gate; summary.json `fleurs_report_gate` {reportable, tvspeech_run_id, approved_run_id}; run_manifest.json `tvspeech_run_id` | cl. 6 | active (was PLAN-E02) |
| GATE-E02 | no `tvspeech_run` → refused | cl. 6 | active |
| GATE-E03 | no approved id (None) → refused | cl. 6 | active |
| GATE-E04 | another finished edge TVSpeech run with the same constants, not the approved one → refused | cl. 6 | active |
| GATE-E05 (×4) | the approved id on a folder missing any of the four run files → refused | cl. 6 ("finished") | active |
| GATE-E06 (×7) | the approved id on a run whose summary.json says FLEURS, model A, no model key, another revision, other eps, other leak threshold, or a partial (--limit) run → refused | cl. 6; dec. 12 | active |
| GATE-E07 | an edge run given a model A `prior_check_summary` → refused | cl. 6 | active |
| GATE-E08 | an edge TVSpeech run has `prior_check` null, keeps `silver_accuracy` / `n_silver`, and selected the whole manifest | cl. 6 | active |
| GATE-E09 | `--tvspeech-run` on the CLI (exit 0); without it, no summary and a non-zero exit or ValueError | cl. 6 | active |

#### qa's own gate (`tests/test_edge_conftest.py`; cl. 6b)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SELF-E04 | only `typhoon-asr-edge/` present: `models_dir()` finds it, `model_a_dir()` None; an edge `model` item runs, a model A one skips naming its folder | cl. 6b | active (passes) |
| SELF-E05 | only model A present: its items run; an edge item skips naming typhoon-asr-edge | cl. 6b | active (passes) |
| SELF-E06 | neither: both skip | cl. 6b | active (passes) |
| SELF-E07 (×5) | every `model` test in the edge files takes `edge_path` (since cl. 11 also `test_edge_convert`) | cl. 6b | active (passes) |

#### Reports (`tests/test_edge_report_format.py`)
| ID | Checks | Spec | Status |
|---|---|---|---|
| ERPT-00 | `*-edge-*-run.md` are edge reports; 0005 §4's checker skips them | dec. 1, 12 | active (passes now) |
| SELF-E01 … E03 | the checker accepts a complete synthetic report, rejects 8 mutants, needs the validation section for FLEURS | qa self-check | active (pass now) |
| ERPT-01 | every edge report: Model line (id, full revision, 12.5 fps), Settings line without eps_dec, Provenance, Dropped clips, never-pooled (datasets and models), dec. 14 sentence; FLEURS: no-truth, grouping, `## Validation split` with the dec. 13 sentence, and never "Whether the model was trained on FLEURS is not stated." | dec. 12, 13, 14 | active (skips until the first edge report) |
| ERPT-02 (`data`) | named runs are edge at the pinned revision; Settings = summary.json; FLEURS main split test | dec. 12, 13 | active (skips) |
| ERPT-03 (`data`) | model A reports name only model A runs | dec. 1, 12 | active (passes now) |

#### Planned (0010)
| ID | What | Spec | Why planned |
|---|---|---|---|
| PLAN-E01 | the fixed values of `EDGE_EPS` and `EDGE_LEAK_THRESHOLD` (as CON-10 does for model A) | dec. 11 | not fixed until the TTS + TVSpeech edge runs; qa needs the numbers |

Retired: PLAN-E02 (positive FLEURS gate) → GATE-E01 … E09 by cl. 6; PLAN-E03 (a variant that does not fit) → PCE-07, ERUN-20 by cl. 9.

#### Model A tests: kept (cl. 6b, the user: "Keep, opt-in (Recommended)")
Option K. Edge is the default; model A stays available with `model="model_a"` / `--model model_a`. No existing test is retired; the driver tests name model A through `model_a_kw()` / `model_a_argv()` once the driver takes `model`. `conftest.models_dir()` no longer needs model A's files for edge items (SELF-E04). The model A reports are history and not edited (cl. 7).

### Planned (not written)
None open. PLAN-24 … 26 were decided by research-lead on 2026-12-03 (TSV-24 … 26), and PLAN-21 … 23 in 0005 §6 (see "Retired" below); their text as planned is kept for the record.

| ID | What | Spec | Why planned |
|---|---|---|---|
| PLAN-24 (retired) | an empty transcript (`id<TAB>` with nothing after the tab) | 0006 dec. 2 | 0006 requires non-empty *ids* only; the Evidence says the real TSV has no empty transcript, but no rule refuses one. Needs research-lead: refuse (`ValueError`) or keep? |
| PLAN-25 (retired) | leading or trailing whitespace in a transcript | 0006 dec. 2 "kept unchanged" | "Unchanged" implies kept as is, but a loader that splits lines with `str.strip()` would drop it. Needs research-lead to confirm "byte for byte, spaces included" before a test pins it. |
| PLAN-26 (retired) | both `audio/` and `matched_audio/` exist and no `audio_dir` is given | 0006 dec. 2 | qa proposes `ValueError` (ambiguous, like two TSVs). Needs a ruling. |
| PLAN-21 (retired) | the measure for a variant when only the main reading it is **not** paired with has a crossing token (e.g. a cardinal-family variant on a span where only the main digit crosses), both for its rule-1 comparison and for the flag | 0005 §3.1–3.2; 0002 cl. 16 | The rule says "the variant or the main reading it is compared with". Three readings fit: (a) the sentence CE if any of the three readings crosses (all three judged with one measure, as cl. 16 does for the main pair); (b) the measure of the variant and its paired main, used for both comparisons; (c) pairwise, each comparison by its own two readings. The FLEURS §7 table, whose rule 0005 adopts, used the span-level `bpe_cross` flag, i.e. (a) for rule 1. No test has this case, and it does not occur in the recorded runs (only the main cardinal crosses there). Needs a ruling from research-lead. |
| PLAN-22 (retired) | the rule-1 outcome when the margin equals the threshold exactly; and a variant with no decoder score (`variant_decoder_too_long`) on a decoder-decided span | 0005 §3.1; 0002 ch. 5 | The main tie rule (\|x\| < ε is a tie) makes exactly ε a win, while 0005 §3.2 ("by more than") and the FLEURS §7 rule ("> ε") make it no win. VAR-09/10 test the flag at the threshold only. For a variant with empty decoder fields, skip it (not compared, not flagged) and count it? No record has one today. Needs a ruling. |
| PLAN-23 (retired) | the settings in `## Provenance` (eps, eps_dec, leak threshold, resamples, seed), the verdict on the `Prior check:` line, and the provenance file hashes (the hash part of PROP-10e) | 0005 §4; 0001 §9 | 0005 §4 lists them but gives no literal form, so a test would have to match prose. qa proposes literal lines, one per run, after its `Commit:` line: `Settings: eps=0.02, eps_dec=0.5, leak_threshold=0.5, n_resamples=1000, seed=20261121`, checked against summary.json; a verdict of exactly `passed`, `flagged` or `undefined` after the gap, checked against `flag`; and `sha256 <file>: <64 hex>` lines, checked against the run folder. Needs research-lead's choice (and evaluation-analyst's agreement, since the reports change). |

PLAN-08 (secondary variant table) and PLAN-10 (run report items) are closed by 0005 §3 and §4; see "Retired" below.

#### Check proposals for PLAN-08 and PLAN-10 (became tests)
Proposed in Phase B of the FLEURS run report (2026-11-26). 0005 §3 and §4 answered the questions they listed, and qa turned them into tests on `qa-reviewer/phase-a-0005`. Status `retired` here means "replaced by the tests named", not "dropped".

| ID | Would check | Spec | Status |
|---|---|---|---|
| PROP-10a (`data`) | every FLEURS run report lists each dropped clip id and no other id as dropped; the same ids as `run_manifest.json` `dropped_clip_ids` of each run it names | 0001 §2 (decision 4), §9 | retired: now RPT-01 (the `Run id:` / `Commit:` marker rule it needed, 0005 §4), RPT-03 and RPT-07 (for every run report, not only FLEURS; the ids are checked against the named runs' `dropped_clip_ids`, which RUND-08 and MAN-03 tie to the meta file) |
| PROP-10b | every run report that uses TVSpeech credits it and says the licence version is unknown | 0001 §2 | retired: now RPT-05, with 0005 §4's exact sentence "TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated." in both reports (the FLEURS report uses the TVSpeech gate run). The arXiv citation is not part of the literal marker and is not tested. |
| PROP-10c | every FLEURS run report states the stop rule and the gate result, equal to the named run's `fleurs_report_gate` | 0002 ch. 6; RUND-13 … 18 | retired: now RPT-04 and RPT-08 (the `Prior check:` line and its gap against `prior_check.gap_points` and `fleurs_report_gate.gap_points`), for every run report; the verdict is RPT-12 and RPT-13 (0005 §6.5). |
| PROP-10d | every FLEURS run report carries the fixed caveats | 0001 §2, §8; 0004 §3(c), §4 | retired: now RPT-05 (the four 0005 §4 sentences for FLEURS reports, never-pooled for every report). "No pooled figure" stays a manual check, as proposed. |
| PROP-10e (`data`) | the provenance hashes a report prints match the files in the run folders it names | 0001 §9 | retired: the commit part is RPT-06; the hash part is RPT-14 and RPT-15 (the `sha256 <file>: <hex>` form of 0005 §6.5) |
| PROP-08a | a public builder function for the variant comparison, tested on synthetic records | 0001 §4; 0002 cl. 5, ch. 4, cl. 16 | retired: now VAR-01 … 19 (`eval.variants`, rule of 0005 §3.1: `digit_o` against the main digit, the either-reading crossing rule) and RVAR-00 … 04 (summary.json). The proposed name `eval.metrics.variant_table` became the module `eval.variants`, because the flag needs records, not `SpanResult` rows. |
| PROP-08b (`data`) | a FLEURS run report's variant table equals the function on the named run | 0001 §4 | retired: now VAR-20 (the recorded FLEURS run, read-only) and RPT-09 (the report lists every flagged clip id, 0005 §3.2). The rest of the §7 table has no literal form and is not compared. |

VAR-08 is not used: the check that the deciding scorer comes from the span's `scorer` field is part of VAR-05 and VAR-06.

Retired from the planned list:
- PLAN-08 (secondary variant table): closed by 0005 §3 (the user: "Accept, and add a flag (Recommended)"). Now VAR-01 … 21 and RVAR-00 … 04; its edges PLAN-21 and PLAN-22 are below.
- PLAN-10 (run report: TVSpeech credit, licence version, dropped ids, prior-check stop rule): closed by 0005 §4 (the user chose "Report-format checks"). Now RPT-00 … 09; its open parts PLAN-23 are below.
- PLAN-21 (the measure when only the unpaired main reading crosses): decided by research-lead in 0005 §6.1, reading (a): any crossing among the three readings gives the sentence CE for every comparison of that variant. Now VAR-22 (and the guard VAR-23 for CTC).
- PLAN-22 (exactly at the threshold; a variant without a decoder score): decided in 0005 §6.2: a tie; skipped and counted. Now VAR-24, VAR-25 and RVAR-05, with the proposed row key `n_variants_skipped_no_decoder`.
- PLAN-23 (settings, verdict and hash lines): qa's literal forms adopted in 0005 §6.5. Now RPT-10 … 15.
- PLAN-02 (the leak detector separates known spans: ≤ 0.15 clean, ≥ 0.88 leaked): retired by the user on 2026-11-26, answer verbatim "Retire it (Recommended)". Superseded by 0004 decision 1: the leak threshold stays at 0.5, fixed, and is not re-checked against a labelled span list. 0004 Evidence and both run reports show that the posterior does not split into two groups (TVSpeech 253 of 470 spans, FLEURS 204 of 375 between 0.15 and 0.88). The fixed threshold is CON-10.
- PLAN-01 (ε and ε_dec equal their calibrated values): closed by 0004 decision 2 (ε = 0.02, ε_dec = 0.5, fixed) and decision 1 (leak threshold 0.5). Now CON-10.
- PLAN-19 (an `out` that is an existing folder): decided by research-lead on 2026-11-26 (`ValueError` before any computation, whatever `overwrite`). Now RGRP-35, with RGRP-32 and RGRP-33 made stricter.
- PLAN-20 (an existing `<out>.tmp`, including a planted symlink): decided by research-lead on 2026-11-26 (`ValueError` when `os.path.lexists`, before any computation; exclusive create). Now RGRP-36 and RGRP-37.
- PLAN-17 (minimum number of groups): closed by 0004 §5.1, "Undefined below 10 (Recommended)". Now GCI-15 … 19, with GCI-03, 05, 06, 09 … 12 changed.
- PLAN-18 (TVSpeech ids off the pattern): closed by 0004 §5.2, which says they raise `ValueError`. Now GRP-12 and RGRP-16; the fake ids in `test_eval_run.py` follow the pattern.
- PLAN-03: now E2E-01. The fixture manifest exists (`data.fixtures`), and the pass criterion is the qa proposal, marked **[DECIDE]**.
- PLAN-16: now RUN-07 and RUND-08 (the `data_manifests` keyword, as proposed).
- PLAN-14: now MOD-08 (`proj_out` tied to `embed_tokens`).
- PLAN-13: now MAN-01 … 10 (`tests/test_data_manifests.py`).
- PLAN-15: now NORM-21 … 24 (0002 cl. 17).
- PLAN-04: now EMI-01 … 03.
- PLAN-05: now CAND-13 … 15.
- PLAN-06: now NORM-19, SPAN-17, EVM-25/34.
- PLAN-07: now EVM-11, 12 and 27.
- PLAN-09: now DEC-*.
- PLAN-11: now NORM-16 … 18, CAND-16, CAND-18 and SPAN-05.
- PLAN-12: now SCO-18 and 19.

### Not testable by an automated test
- That ε and ε_dec are fixed before any FLEURS run. RUN-04 records both per run.
- That the lead stops before reporting FLEURS if the prior check flags. `prior_check` gives the flag, and the driver's file-based gate and exit code 3 are tested (RUND-13 … 18). The stop itself is a process rule.
- That TTS clips are never used as evidence.
- The licence terms.

## Round-2 resolutions (0002 clarifications 7–11, decision E)
The round-1 questions are resolved as follows:

| Q | Resolved by | Tests |
|---|---|---|
| 1 | cl. 7: each scorer is checked against its own sentence score; the CTC sentence winner is information only | EVM-35, 36, 37, 41 |
| 2 | cl. 8: separate means, each with its own CI, never added | EVM-08, 32, 44 |
| 3 (denominator) | cl. 9: the share is reported over all scored spans and over decoder-decided spans | EVM-42 |
| 4 | cl. 10: either-scorer ties are excluded; the decoder gets its own flip share | EVM-38, 39, 40, 43 |
| 5 | cl. 11: `model` tests need `MASKED_ASR_RUN_MODEL=1`; loaders use `MASKED_ASR_MODELS_DIR` | SELF-04, conftest |

## Round-3 questions (resolved by 0002 clarifications 12–16, decision F)
Q1 → cl. 12, Q2 → cl. 13, Q3 → cl. 14 (EVM-45/46, BOOT-09 … 11), Q4 → cl. 15, Q5 → cl. 16. The text below is kept for the record.
1. **Either-scorer ties in span-vs-sentence agreement.** Cl. 10 ("agreement leaves out spans where either scorer ties") is applied to CTC–decoder agreement. Should it also drop a CTC-decided span from span-vs-sentence agreement when its ΔDEC ties, and the reverse? No test asserts that case.
2. **"All scored spans" for the `bpe_cross` share.** Do latin_adjacent and single-digit spans count as scored? Tests assert only the shares that don't depend on the answer: the time group, and the decoder-decided share.
3. **Bootstrap CI for mean ΔDEC.** Few spans leak, so many clip resamples contain no decoder-decided span. Should those resamples be skipped, or the CI marked undefined below some count? EVM-44 uses a table where every clip has one.
4. **Decoder flip share for `bpe_cross` spans.** Their main decision uses the sentence CE, while the mean-per-token check is span-based. Should they count, or be excluded? No test covers this.
5. **`bpe_cross` with one crossing candidate.** This is still an assumption: the span is flagged, with the sentence-CE fallback, when *either* main candidate has a crossing token (DEC-07, EVM-21). Cl. 9 answered only the denominator.

## 0004 Phase A questions (resolved by 0004 §5, 2026-11-26)
- Q1 → §5.1, the user's answer "Undefined below 10 (Recommended)". Tests: GCI-15 … 19, with GCI-03, 05, 06, 09 … 12 and RGRP-14 changed.
- Q2 → §5.2: a separate `group_ci` section. Tests: GCI-02, RGRP-05.
- Q3 → §5.2: refuse a changed manifest. Test: RGRP-11.
- Q4 → §5.2: no key means no group CI; a FLEURS clip without a sentence id raises; a TVSpeech id off the pattern raises. Tests: GRP-05 … 07, GRP-12, RGRP-16 … 18; the fake ids were changed.
- Q5 → §5.2: groups in first-appearance order, held to [0.754, 0.960]. Tests: CBOOT-07, RGRP-14.

The questions as asked are kept below for the record.
1. **Minimum number of groups for a group CI.** Cl. 14 counts decoder-decided *spans*. The tests apply that rule to the group CI unchanged and set no group minimum (GCI-10, GCI-11: 10 spans from a single video count as defined). A one-group CI has zero width (GCI-06), and on TVSpeech some formats have very few videos. Should a group CI be undefined below N groups (per CI: `n_groups`, `n_groups_ctc`, `n_groups_decoder`), and if so, what N? (PLAN-17)
2. **Where the group CIs sit in summary.json.** The tests expect a separate `group_ci` section with the same format keys, and leave the clip-level `summary` table byte-identical. That keeps RUND-03 and RUND-27 as they are. The alternative is to add `<name>_group_ci` keys into each row of `summary`, which would change those tests. Please confirm the separate section.
3. **Re-summarize interface.** Proposed: `eval.resummarize.resummarize(run_dir, manifest, out, *, overwrite=False)` and a CLI. It takes the settings from the run's summary.json, writes only to `out`, and refuses a manifest whose sha256 differs from the one in run_manifest.json (RGRP-11). Is that refusal wanted? It makes the TVSpeech re-report fail if the manifest has been rebuilt since run b69f3be. Today the hash matches.
4. **Edge cases of the key.** (a) The `tts_kanya` fixture (E2E-01) and any other dataset have no 0004 key: `grouping_key` → `None` and no group CI (GRP-06, 07). (b) A FLEURS clip without `fleurs_sentence_id` raises (GRP-05). (c) A TVSpeech id not matching `^(.+)_(\d+)_(\d+)$` is split anyway. The tests require nothing here because the fake ids in `test_eval_run.py` don't match. Should it be refused (PLAN-18)? Please confirm or change (a) to (c).
5. **Group order, and reproducing the 0004 figure.** The tests take groups in order of first appearance (CBOOT-07). That makes singleton groups reproduce the clip bootstrap exactly, and it reproduces the evidence CI [0.754, 0.960] (RGRP-14); sorted keys give [0.752, 0.959]. Should the build be held to the exact published figure?

## 0005 Phase A questions (resolved by 0005 §6, 2026-11-26)
- Q1 → §6.1, reading (a). Tests: VAR-22, VAR-23.
- Q2 → §6.2: exactly the threshold is a tie; a variant with no decoder score on a decoder-decided span is skipped and counted. Tests: VAR-24, VAR-25, RVAR-05.
- Q3 → §6.3: `n_main` confirmed, latin shares over the latin count. Tests: VAR-15, VAR-20, RVAR-02 as written.
- Q4 → §6.4: the FLEURS report carries the TVSpeech credit and the upper-bound sentence. Test: RPT-05 as written.
- Q5 → §6.5: qa's forms adopted. Tests: RPT-10 … 15.

The questions as asked (branch `qa-reviewer/phase-a-0005` @ 8ff33aa), for the record:
1. **Crossing in the main reading a variant is not paired with (PLAN-21).** When only that main reading has a crossing token, which measure decides the variant's rule-1 comparison and the flag: (a) the sentence CE whenever any of the three readings crosses, (b) the measure of the variant and its paired main, for both comparisons, or (c) pairwise? qa suggests (a): it is what the FLEURS §7 table did, and it judges all three readings with one measure, as cl. 16 does for the main pair.
2. **Exactly at the threshold, and missing decoder scores (PLAN-22).** Is a rule-1 comparison whose margin equals ε (or ε_dec) a variant win, as the main tie rule implies, or not, as "by more than" in 0005 §3.2 implies? And should a variant with no decoder score on a decoder-decided span be skipped and counted?
3. **Share denominator.** The tests take the `variant_best` share over all main spans of the row (`n_main`, as `summarize` counts them), and the `latin_adjacent` share over all scored `latin_adjacent` spans. The other choice would be spans that have at least one variant (for FLEURS time, 12 instead of 15). Please confirm `n_main`.
4. **Which caveats a FLEURS report carries.** The tests require the TVSpeech credit and the decoder-alone upper-bound sentence in the FLEURS report too, because it uses the TVSpeech gate run and reports its prior check. Please confirm, or limit those two sentences to TVSpeech reports.
5. **Literal forms for settings, verdict and hashes (PLAN-23).** Accept qa's proposed `Settings:` line, the `passed` / `flagged` / `undefined` verdict words, and `sha256 <file>: <hex>` lines, or name other forms? Until then those parts of 0005 §4 are not tested.

## 0009 Phase A questions (open, for research-lead; branch `qa-reviewer/phase-a-0009-cuda`)
1. **A skipped smoke check reads as a pass.** If the server's torch has no CUDA, the conftest gate skips every `model` item (as asked), and `pytest -m model` ends with "0 failed" and exit code 0: decision 9's "must pass with 0 failed" is then met by 0 passed. qa proposes that the smoke check also requires **0 skipped** (docs show the command with `-rs` and the expected "N passed, 0 skipped"; CDOC-02/04 would then require `-rs`). Or should a requested-but-missing CUDA fail the run instead of skipping it?
2. **qa's choices in the device API.** Confirm: (a) an empty `MASKED_ASR_DEVICE` counts as unset (DEV-02); (b) values are matched exactly, so `CUDA` or `" cuda"` is a `ValueError` (DEV-05); (c) `load_model_a()` checks the device before reading any model file (DEV-06/07, fail fast); (d) `ValueError` for an invalid value, `RuntimeError` for a missing device.
3. **Provenance fields.** Confirm the names `torch_version`, `cuda_version`, `gpu_name`, `tf32: {cuda_matmul, cudnn}`, and that `cuda_version` is the CUDA version torch was built with (`torch.version.cuda`), not the driver's (`nvidia-smi`), and that `gpu_name` is null for an MPS run.
4. **Where the CUDA image lives.** The tests accept `Dockerfile.cuda` or a `runtime-cuda` stage in `Dockerfile` (then `runtime` must stay the last stage, DOCK-09), a `-runtime-` or `-base-` CUDA image (only `-devel` is refused, CDK-02), and the image with or without `--extra animations`. Should one of these be fixed now?
5. **One torch release on every device (PKG-06).** The tests require the PyPI, CPU and CUDA builds to be the same torch / torchaudio release (2.15.0 / 2.11.1 today). If the CUDA index for the server's driver (Q1) has no such build, the Mac and CPU torch would have to move too, against "the lock diff touches only the torch sources". Keep the rule? Related, for devops' [ASSUMPTION] check: uv's `conflicts` sets need at least two items, so "CPU unless `--extra cuda`" may need a second extra or group; the tests check only the result (PKG-09: plain `uv sync` stays `+cpu` on Linux; PKG-10: `--extra cuda` gives `+cu<NNN>`).

## 0010 Phase A questions (resolved by 0010 clarifications 6–9, 2026-12-09)
- Q1 → cl. 6 (the user: "TVSpeech run + review (Recommended)"): GATE-E01 … E09, CONE-11/12; ERUN-08/09 changed, ERUN-11 retired, ERUN-16 stricter (exit 0).
- Q2 → cl. 6b (the user: "Keep, opt-in (Recommended)"): option K; conftest gate per item, SELF-E04 … E07.
- Q3 → cl. 7: qa's literal forms adopted (ERPT-01, SELF-E01 … E03 as written); model A reports not edited.
- Q4 → cl. 8: (a), (c), (d) confirmed; (b) changed: zero-width characters removed (CANDS-E01, E04, E06, ERUN-19), the model A default kept (CANDS-E07).
- Q5 → cl. 9: denominators as proposed (EM-E05 as written); a variant that does not fit is skipped and counted (PCE-07, ERUN-20).

The questions as asked, for the record:
1. **Prior check and FLEURS gate on edge.** The 0002 prior check (TVSpeech digit- vs cardinal-spoken accuracy) and the FLEURS report gate are built on the decoder, which edge does not have. What gates an edge FLEURS report: the same check computed with the CTC span winner, a different check, or only the fixed-threshold order (ERUN-08/09)? Until then only the negative case is tested (ERUN-11); PLAN-E02 waits.
2. **Model A tests: option K or R** (the R list is in commit cf53d87). qa proposes K for now: nothing is retired, the driver keeps `model="model_a"`.
3. **Literal report forms.** Accept: file names `*-edge-*-run.md`; the line `Model: typhoon-ai/typhoon-asr-edge @ <40-hex revision>, 12.5 frames per second`; `Settings: eps=…, leak_threshold=…, n_resamples=…, seed=…` (no eps_dec); the sentence "Model A and edge results are never pooled."; and the decision 13 sentence under a `## Validation split` heading? Should old model A reports get a "model A" label? (Not required by any test.)
4. **qa readings to confirm.** (a) `piece_cross` ignores a span piece that reaches outside only by its leading `▁` space (PCE-02, ERUN-03); otherwise almost every span after a space would be flagged. (b) U+200B: prenormalize turns it into a space today; the tests only require no zero-width character and no double space. (c) The frame count n//160+1 then three halvings (LOAD-E01), checked against the real encoder by LOAD-E09. (d) `make_candidates(..., spaced=False)` as the switch, so model A texts stay unchanged.
5. **Denominators and the variant case.** `digit_leak_share` and `piece_cross_share` over all `n_spans` of the row (EM-E05); per-piece score = sum over W / number of span pieces of that candidate; and a variant that does not fit when both mains do: skip and count it (qa proposal), or exclude the span (PLAN-E03)?

## 0010 clarification 11 questions (resolved by 0010 clarification 13, 2026-12-10)
- Q1 → cl. 13 (a) (the user: "Pin the key order (Recommended)"): the command writes the keys in the Mac file's order and the exact sha256 check stays. CONV-03, CONV-13 and SELF-C02 as written.
- Q2 → cl. 13 (b) (the user: "… Refuse unsafe archives"): the whole archive is refused for any unsafe member, even one it would not extract. CONV-06 as written.
- Q3 → cl. 13 (b) (the user: "Check tokenizer hash, …"): the tokenizer member is checked against `EDGE_TOKENIZER_SHA256` and a mismatch is refused. New: CONV-14 … 17; CONV-03 stricter.
- Q4 → cl. 13 (c) (the user: "Yes, add it (Recommended)"): devops-builder adds `pyyaml` as a direct dependency; qa runs a short check in that Phase B. No test item yet.
- Q5 → cl. 13 (b), the options not chosen: the command is **not** required to refuse an out folder that already holds outputs, nor to delete an output whose hash does not match. No test requires either (CONV-10 only requires the error).

The questions as asked, for the record:
1. **Metadata order (a finding that affects cl. 11 itself).** safetensors 0.8.0 writes the `__metadata__` map in a random order on each call, so the recipe of the one-time conversion reproduces b1d44889… only by chance (1 in 5,040). The tests require the order of the Mac file (CONV-03, CONV-13, SELF-C02). Confirm that this is how cl. 11 is met. The other way would be the user relaxing "check the output sha256 against the Mac's", for example to "the same tensors and metadata".
2. **Unsafe members.** The tests refuse the whole archive for any unsafe member, even one the command would not extract (CONV-06), as the one-time conversion did. Confirm this reading.
3. **Tokenizer.** Cl. 11 says the command extracts the tokenizer, but not what it does with it. Decision 3 compared the archive copy with the downloaded `tokenizer/tokenizer.model`. Should the command check that the archive copy's sha256 equals `EDGE_TOKENIZER_SHA256` (and refuse otherwise)? Since the `.nemo` sha256 is checked first, this adds no safety. No test requires it now.
4. **`pyyaml` is not a direct dependency.** It is installed only through transformers and huggingface_hub, but the convert command imports `yaml`. Should devops-builder add `pyyaml` to `pyproject.toml`? A lock diff touching only that package would be needed. No test requires it now.
5. **Overwrite and partial outputs.** The one-time script refused to overwrite existing outputs. The tests do not require that, and they do not require removing an output whose hash differs (CONV-10 only requires the error). Should the command refuse an out folder that already holds the outputs, and remove a mismatching file?

## 0010 clarification 13 questions (open, for research-lead; branch `qa-reviewer/edge-convert-tokenizer`)
1. **The CLI form of a refusal.** The brief asked that a tokenizer mismatch raise `RuntimeError` through the CLI too. CONV-09 (cl. 11) already lets `main` either let the error through or return non-zero, so CONV-14's CLI cases follow that form, and a `main` that prints the error and returns 2 passes both. Should every CLI refusal let the `RuntimeError` through instead? Then CONV-09 and CONV-14 tighten together, in one change.
2. **A missing tokenizer member (CONV-16).** qa's reading: an archive without a `*_tokenizer.model` member is refused, because a hash that cannot be checked is not a match. Confirm.
3. **The other two tokenizer members.** `*_tokenizer.vocab` (1f4545e5…6de1) and `*_vocab.txt` (7683c26e…6a57) have recorded hashes (models-downloaded.md §2) but no constants, and cl. 13 names only `EDGE_TOKENIZER_SHA256`. No test checks them. Leave them unchecked?

## 0010 clarification 15 questions (open, for research-lead; branch `qa-reviewer/edge-load-cer`)
Cl. 15 (b) and (c) are applied: PCE-01, PCE-02 and PIECE-E02 above. Cl. 15 (a) is **not** applied: LOAD-E11 still asks for ≥ 565 of 570 identical, because the discrimination check that cl. 15 (a) requires first found a wrong front-end setting under the 1.0 % bound.

**Discrimination check (cl. 15 (a)).** A scratch copy of `log_mel_features` with one setting changed at a time (not committed); the stored model, encoder and CTC head unchanged; greedy decode of all 570 TVSpeech clips against `eval/tvspeech.ctc_greedy.jsonl`. With the in-use settings the scratch front end equals `log_mel_features` bit for bit (checked on 5 clips), and it reproduces cl. 15's numbers exactly. CER = Σ character Levenshtein edits (unit cost, Unicode code points, spaces count, no normalization) / Σ published characters (153,744 with spaces; 149,452 without). Device MPS, fp32, one clip at a time.

| Setting | Kind | CER | Edits | Identical | ≤ 10 edits | ≤ 1.0 %? |
|---|---|---|---|---|---|---|
| in-use constants (baseline) | — | 0.728 % | 1,119 | 304 | 551 | pass |
| no pre-emphasis | wrong (builder) | 1.212 % | 1,863 | 186 | 540 | fail |
| log guard 1e-5, added | wrong (builder) | 2.707 % | 4,162 | 71 | 434 | fail |
| **log guard by clamp at 2^-24** | **wrong (builder)** | **0.869 %** | **1,336** | **265** | **546** | **pass** |
| reflect padding | equivalent (builder) | 0.723 % | 1,111 | 301 | 555 | pass |
| biased std | equivalent (builder) | 0.728 % | 1,119 | 304 | 551 | pass |
| std + 0 | equivalent (builder) | 0.728 % | 1,119 | 304 | 551 | pass |
| dither 1e-5 (seed = clip index) | inference condition (builder) | 0.762 % | 1,171 | 297 | 549 | pass |
| magnitude, power 1 | wrong (qa extra) | 1.456 % | 2,239 | 163 | 520 | fail |
| pre-emphasis 0.95 | wrong (qa extra) | 0.863 % | 1,327 | 259 | 547 | pass |
| log guard by clamp at 1e-5 | wrong (qa extra) | 3.505 % | 5,389 | 49 | 385 | fail |
| log10 instead of ln | equivalent (qa extra: the per-feature normalization removes the scale) | 0.728 % | 1,119 | 304 | 551 | pass |

The first-80-clip identical counts reproduce the builder's (37, 22, 9, 34, 37). Without spaces, the baseline CER is 0.534 % and the clamp one 0.676 %.
On the CPU (`MASKED_ASR_DEVICE=cpu`) the baseline, no pre-emphasis, clamp at 2^-24 and pre-emphasis 0.95 give exactly the same edits, identical and ≤ 10-edit counts as on MPS. A CUDA run has not been measured.

**What this shows.** The 1.0 % bound catches gross front-end faults (no pre-emphasis, power 1, a wrong guard value), but not two subtle ones: the guard applied by clamp instead of by addition (0.869 %) and pre-emphasis 0.95 instead of 0.97 (0.863 %). Both are worse than the baseline by about 0.14 pt and 40 identical clips, so the data do favor the in-use settings, but the 1.0 % bound leaves room for both.

**Questions:**
1. **The bound.** The clamp guard at 2^-24, one of the builder's wrong settings, passes ≤ 1.0 %. Options: (A) adopt 1.0 % anyway, treating clamp-at-2^-24 as a small change rather than a broken front end; (B) a tighter CER bound such as ≤ 0.80 %, which passes the baseline (0.728 %), reflect padding (0.723 %) and dither 1e-5 (0.762 %) and fails every wrong setting above, with a 0.07 pt margin; (C) 1.0 % plus a second bound such as ≥ 285 identical clips (baseline 304, dither 297; clamp 265, pre-emphasis 0.95 259); (D) keep 1.0 % as the end-to-end check and add a front-end reference test (a new LOAD-E06e: `log_mel_features` equals qa's reference front end built from the cl. 1 constants, with the guard added, on synthetic audio that has near-silent bins), which pins add versus clamp and 0.97 exactly but tests our reading of NeMo's defaults, not the defaults themselves; (E) decision 6 (b), NeMo once. qa recommends (B) with (D): (B) because only the CER check validates the defaults against the published outputs, (D) because it catches a constant change without the 570-clip run. Any bound chosen after seeing these numbers should be fixed before the check is run again.
2. **Pre-emphasis 0.95** was not one of the builder's settings; qa added it. It also passes 1.0 %. Should it count as a wrong setting the check must catch?
3. **Device.** CPU and MPS agree exactly here. A CUDA (TF32 off) run may differ by a few clips; under (B) or (C), should qa measure the CUDA spread on the server before the bound is fixed?
