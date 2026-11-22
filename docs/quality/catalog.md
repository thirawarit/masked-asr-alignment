# Test catalog: 0001 scoring method, amended by 0002

- Owner: qa-reviewer
- Source specs (all Accepted):
  - `docs/decisions/0000-gate-1-model-and-data.md`
  - `docs/decisions/0001-scoring-method.md` (Gate 2, 2026-11-21)
  - `docs/decisions/0002-decoder-scorer-for-digit-leak.md` (2026-11-21; amends 0001 §7 and answers the Phase A questions in "Clarifications of 0001")
- Branch: `qa-reviewer/phase-a-0001-tests`
- Status values:
  - `active`: written; it runs now and fails until the module is built.
  - `planned`: not written; a number or a rule is missing.
  - `retired`: no longer applies.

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
| | `load_model_a` | `() -> ModelA` (`whisper, head, feature_extractor, tokenizer, symbols, device`). Loaded once per process, fp32, on MPS when available. `proj_out` is tied to the decoder embedding (0002 ch. 3). |
| | loading rules | Every file is checked against the pinned revision in its `hf download` metadata (a `RuntimeError` otherwise). Weights come from safetensors only, and `from_pretrained` always uses `local_files_only=True`. The CTC head is re-implemented from its state dict, and `standalone_align.py` is never imported or run. |
| `align.ctc` | `force_align`, `char_frame_ranges`, `sentence_ctc_loss` | unchanged |
| `align.window` | `candidate_window`, `common_window`, `frames_to_seconds`, `n_clip_frames` | unchanged. W never includes the padding. |
| `align.emissions` | `clip_log_probs` | `(audio: np.ndarray, sr: int) -> Tensor[T_clip, 80]`. fp32 log-softmax, padded to 30 s and cropped to `n_clip_frames`. Raises `ValueError` for audio over 30 s. |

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
| | `prior_check` | `(results, eps_dec, max_gap_points=PRIOR_GAP_POINTS) -> dict`. Keys: `accuracy_digit_spoken`, `accuracy_cardinal_spoken`, `n_digit_spoken`, `n_cardinal_spoken`, `gap_points`, `flag`. Uses the decoder's decision for every span; `flag` is `gap_points > max_gap_points`. Raises `ValueError` on unlabelled rows. |
| | `summarize` | `(results, eps, eps_dec, n_resamples=1000, seed=...)`. Keys per format and `overall`: `n_spans, n_digit_leak, n_latin_adjacent, n_single_digit, n_multi_span, n_ties, n_bpe_cross, win_rate_cardinal, win_rate_digit, win_rate_cardinal_ci, win_rate_cardinal_ctc, win_rate_cardinal_decoder, mean_delta, mean_delta_ci, mean_decoder_delta, mean_decoder_delta_ci, agreement, disagreements, info_decoder_vs_ctc_sentence, scorer_agreement, scorer_disagreements, bpe_cross_share_all, bpe_cross_share_decoder, per_char_flip_share, decoder_mean_flip_share, latin_adjacent_win_rate_cardinal`. Each mean Δ has its own bootstrap CI, and the two are never combined (cl. 8). `bpe_cross` is reported over all scored spans and over decoder-decided spans (cl. 9). Raises `ValueError` on mixed datasets. |
| `eval.bootstrap` | `bootstrap_replicates`, `bootstrap_ci` | unchanged |
| `eval.run_io` | `REQUIRED_RECORD_KEYS` | adds `scorer, dec_span_ce, dec_n_tokens, dec_sentence_ce, dec_prior_subtracted, bpe_cross` |
| | `write_run_manifest` | adds `eps_dec` |

### `masked_asr_alignment.data` (data-curator)
Unchanged: `clips.drop_long_clips`, `fleurs.safe_extract`, `fleurs.check_extraction`, `tvspeech.load_tvspeech`.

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

Counts are collected items, with each parametrized case counted. Total: 445 items in 20 files.
- 261 before 0002.
- 334 after round 1.
- 348 after round 2 (+14: EVM-35 … 44 and SELF-04).
- 369 after PLAN-13/15 (+10 NORM-21 … 24, +11 MAN-01 … 10).
- 411 after the 0003 tests (+42 F3-00 … 20).
- 425 after the ที่ clarification (+14 F3-21 … 24).
- 445 now: +20 for the Phase B review of the align/scoring build. That is MOD-01 … 08, VOC-11 ×4, EMI-04 ×4, DEC-14 ×2, CON-09 and LIM-07.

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
| `test_eval_metrics.py` | eval.metrics | 59 | rewritten (was 25); +10 in round 2 |
| `test_eval_bootstrap.py` | eval.bootstrap | 8 | — |
| `test_eval_run_io.py` | eval.run_io | 7 | +2 (RUN-03 parametrized) |
| `test_constants.py` | constants | 9 | +2; +1 CON-09 |
| `test_data_loading.py` | data.* | 13 (2 `data`) | — |
| `test_data_manifests.py` | built data vs raw sources | 11 (all `data`) | new (PLAN-13) |
| `test_project_limits.py` | all of src/ (static) | 22 | +1 LIM-07 |
| `test_helpers_selfcheck.py` | test oracles and the `model` gate | 7 | +4 in round 2 (SELF-04) |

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
| EVM-44 | mean CTC Δ and mean ΔDEC each have their own CI, inside their own range; never combined | cl. 8 | active |

Round 2 also changed `toy_table` s5 and `report_table` s8 and s9. Each gained explicit sentence losses so that the cl. 7 cross-check has hand-computed answers. EVM-01 … 34 give the same results as before.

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
- The 16 `model` items are VOC-08 … 10, EMI-01 … 04, DEC-12 … 13 and MOD-06 … 08.
- RUN-01 … RUN-05 are unchanged, with these additions:
  - RUN-03 now covers missing `scorer` and `dec_span_ce`;
  - RUN-04 checks `eps_dec`;
  - RUN-06 (inside RUN-01) requires the decoder keys (0002 ch. 1–2, 4).
- CON-01 … CON-06 are unchanged, with these additions:
  - CON-07 `EPS_DEC` is a positive float;
  - CON-08 `PRIOR_GAP_POINTS` is 10;
  - CON-06 also checks the default of `prior_check`;
  - CON-09 `BOOTSTRAP_SEED` is 20261121 (lead answer 1).

### Planned (not written)
| ID | What | Spec | Why planned |
|---|---|---|---|
| PLAN-01 | ε and ε_dec equal their calibrated values | §6, ch. 5 | The values are fixed on TTS + TVSpeech before FLEURS. Send me the numbers. |
| PLAN-02 | the leak detector separates known spans (≤ 0.15 clean, ≥ 0.88 leaked; "20 นาที" is flagged) | §7, 0002 evidence | Needs the model and a labelled span list |
| PLAN-03 | TTS end-to-end: the known reading wins (`synthetic`, `model`) | §2, 0002 evidence | The expected pass rate is not given, and there is no fixture manifest. The 6 fixtures exist as `data/synthetic/tts_kanya/{room20,year2567,min20}_{digit,cardinal}.wav`, with their texts only in the builder's sanity script. The Phase B rerun gives 6/6 combined and 5/6 for CTC alone. |
| PLAN-08 | secondary variant table | §4 | Format not specified |
| PLAN-10 | run report: TVSpeech credit, licence version unknown, dropped ids, and the prior-check stop rule | §2, §8, ch. 6 | Report format not specified (the manifest part is RUN-04) |
| PLAN-16 | the eval run manifest records the **code git commit** and the **sha256 of each data manifest** (`interim/manifests/<dataset>.jsonl`), and the recorded sha256 matches the file | §9, lead answer (Phase B Q3) | Needs an interface extension for the eval build. Proposed: `write_run_manifest(..., data_manifests: Mapping[str, Path])`, which hashes each file and stores `{dataset: {"path", "sha256"}}`. Confirm with evaluation-analyst. There is no building-commit field in `*.meta.json`, by decision. |

Retired from the planned list:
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
- That the lead stops before reporting FLEURS if the prior check flags. `prior_check` gives the flag; the stop is a process rule.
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

## Open questions to research-lead (assumptions in these tests that 0002 does not state)
1. **Either-scorer ties in span-vs-sentence agreement.** Cl. 10 ("agreement leaves out spans where either scorer ties") is applied to CTC–decoder agreement. Should it also drop a CTC-decided span from span-vs-sentence agreement when its ΔDEC ties, and the reverse? No test asserts that case.
2. **"All scored spans" for the `bpe_cross` share.** Do latin_adjacent and single-digit spans count as scored? Tests assert only the shares that don't depend on the answer: the time group, and the decoder-decided share.
3. **Bootstrap CI for mean ΔDEC.** Few spans leak, so many clip resamples contain no decoder-decided span. Should those resamples be skipped, or the CI marked undefined below some count? EVM-44 uses a table where every clip has one.
4. **Decoder flip share for `bpe_cross` spans.** Their main decision uses the sentence CE, while the mean-per-token check is span-based. Should they count, or be excluded? No test covers this.
5. **`bpe_cross` with one crossing candidate.** This is still an assumption: the span is flagged, with the sentence-CE fallback, when *either* main candidate has a crossing token (DEC-07, EVM-21). Cl. 9 answered only the denominator.
