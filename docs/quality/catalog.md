# Test catalog: 0001 scoring method

- Owner: qa-reviewer
- Source spec: `docs/decisions/0001-scoring-method.md` (Accepted, Gate 2, 2026-11-21), plus `docs/decisions/0000-gate-1-model-and-data.md` (Accepted).
- Branch: `qa-reviewer/phase-a-0001-tests`
- Status values: `active` (written, runs now, fails until the module is built), `planned` (not written; a number or a rule is missing), `retired`.

## How to run

```
uv sync --frozen
uv run --frozen pytest            # needs pytest in the lock, see "Config needed"
```

Until pytest is in the lock, use a temporary overlay that changes no project file: `uv run --frozen --with pytest pytest`.

- Markers (registered in `tests/conftest.py`):
  - `model`: needs `models/typhoon-whisper-medium-ctc/`.
  - `data`: needs `data/raw/`.
  - `synthetic`: needs `data/synthetic/`.
- Marked tests are skipped when those folders are absent. The folders are found by searching upwards from the repo root, so a worktree inside the main checkout finds them. You can override the search with `MASKED_ASR_MODELS_DIR` or `MASKED_ASR_DATA_DIR`.
- An autouse fixture blocks every internet socket during tests and sets `HF_HUB_OFFLINE=1`.
- Imports of the package under test happen inside each test. A missing module shows up as a failing test, not as a collection error.

### Config needed (not changed here; qa-reviewer does not edit pyproject.toml)
1. **pytest is not in `pyproject.toml` or `uv.lock`.** `uv run --frozen pytest` fails with "Failed to spawn: pytest". Add a dev group, e.g. `[dependency-groups] dev = ["pytest>=8"]`, and re-lock.
2. **pyarrow** (decision 2) is not in the lock yet. Test DATA-09 fails until data-curator adds it.
3. `tests/` uses pytest's default `prepend` import mode (no `__init__.py`; `from _helpers import ...`). Setting `--import-mode=importlib` later would break that import.

## Proposed public interface

Builders follow these names and signatures; research-lead relays them. Anything not listed is private. Offsets are half-open `[start, end)`. Frames are 20 ms. The blank id is 0.

### `masked_asr_alignment.constants` (alignment-engineer; read by all)
`ENCODER_ID`, `ENCODER_REVISION`, `HEAD_ID`, `HEAD_REVISION` (the 0000 pins), `VOCAB_SIZE = 80`, `FRAME_SECONDS = 0.02`, `MAX_CLIP_SECONDS = 30.0`, `EPS` (starts at 0.02), `LEAK_THRESHOLD = 0.5`, `N_BOOTSTRAP = 1000`, `CI_LEVEL = 0.95`, `BOOTSTRAP_SEED: int`. Function defaults must use these constants, not private copies.

### `masked_asr_alignment.numbers` (thai-number-builder)
The normalizer lives here, as the brief asked. The pipeline is:
1. `prenormalize`
2. span detection
3. candidate generation (this calls `finalize_target` for the context).

| Module | Name | Signature / contract |
|---|---|---|
| `numbers.normalize` | `prenormalize` | `(text: str) -> str`. §3.1–3.3: ํ+า→ำ, ฌ/ฯ mapping, Thai→Arabic digits, ๆ expansion (pythainlp word tokens; skips spaces), พ.ศ./ค.ศ. table. **Keeps** spaces and punctuation. |
| | `finalize_target` | `(text: str) -> str`. §3.4–3.5: strips all punctuation (`. , - %` and others) and spaces. Used on the text outside spans. |
| `numbers.spans` | `FORMATS` | `("price", "time", "phone", "date", "plain")` |
| | `Span` | frozen dataclass: `start, end, text, format, value, latin_adjacent, label`. `text == source[start:end]` and includes the unit words. `value` is the number as Arabic digits. `label` is `None` for FLEURS, or `"digit"`/`"cardinal"` for recovered spans. |
| | `detect_spans` | `(text: str) -> list[Span]`. Input is `prenormalize` output. Spans are sorted and disjoint. |
| | `recover_spoken_spans` | `(text: str) -> list[Span]`. Input is TVSpeech text after `prenormalize`. Finds number-word runs, parses them with `thaiword_to_num`, and sets `label` to the reading found in the text. |
| `numbers.candidates` | `digit_reading` | `(digits: str) -> str`. Uses the digit-word table; 0 → ศูนย์. |
| | `Candidate` | frozen dataclass, keyword-constructible: `reading: str, main: bool, text: str, span_start: int, span_end: int`. `text` is the finished alignment target for the whole transcript. `text[span_start:span_end]` is the span reading with its units. |
| | `make_candidates` | `(text: str, span: Span) -> list[Candidate]`. Returns exactly one `main` `"digit"` and one `main` `"cardinal"`, plus variants with `main=False` (for example โอ for 0, or สิบโมง for สิบนาฬิกา). The left and right context are identical across all candidates. |

### `masked_asr_alignment.align` (alignment-engineer)
| Module | Name | Signature / contract |
|---|---|---|
| `align.vocab` | `VocabError` | subclass of `ValueError` |
| | `load_vocab` | `(path) -> list[str]`. Reads `symbols` from `ctc_vocab.json`. Raises `ValueError` unless there are exactly 80 symbols with `<blank>` first. |
| | `encode_target` | `(target: str, symbols) -> list[int]`. One id per character. Raises `VocabError` on any out-of-vocabulary character. |
| | `targets_in_vocab` | `(clip_id: str, texts, symbols) -> bool`. Returns `False` and logs a WARNING that names the clip id. |
| `align.ctc` | `force_align` | `(log_probs: Tensor[T,V], target_ids, blank=0) -> list[int]`. Returns one label per frame. Takes a tensor on any device and moves it to CPU, because `forced_align` has no MPS kernel. |
| | `char_frame_ranges` | `(path, n_chars, blank=0) -> list[tuple[int,int]]`. Raises `ValueError` on a character-count mismatch. |
| | `sentence_ctc_loss` | `(log_probs, target_ids, blank=0) -> float`. All-paths negative log-likelihood over all T frames, summed (no length division). |
| `align.window` | `candidate_window` | `(char_ranges, span_start, span_end, n_frames) -> (start, end)`. Runs from the first frame after the last left-context character to the first frame of the first right-context character. Uses 0 or `n_frames` when that context is missing. |
| | `common_window` | `(*windows) -> (min start, max end)` |
| | `frames_to_seconds` | `(window) -> (start_s, end_s)` |
| | `n_clip_frames` | `(duration_s) -> int`. Real frames only; never counts the 30 s padding. |

### `masked_asr_alignment.scoring.span_score` (alignment-engineer)
| Name | Signature / contract |
|---|---|
| `window_stats` | `(log_probs, path, window, blank=0) -> (sum, n_frames, n_blank)`. Sums `log_probs[t, path[t]]` over t in W. |
| `CandidateScore` | frozen dataclass: `reading, main, window, sum_logprob, n_frames, n_blank, n_chars, span_score (= sum/n_frames), per_char (= sum/n_chars), sentence_loss` |
| `score_span` | `(log_probs[T_clip, V], candidates, symbols, blank=0) -> list[CandidateScore]`, in input order. W is the union of the two main candidates' windows, and every candidate is scored on that W. Raises `ValueError` without exactly one main digit and one main cardinal. Raises `VocabError` on an out-of-vocabulary target. `log_probs` holds the clip's real frames only. |
| `digit_leak` | `(log_probs, window, symbols, threshold=LEAK_THRESHOLD) -> (max_posterior, flagged)`. Takes the max of `exp(log_prob)` over the digit symbols `"0"`–`"9"` and the frames of W. A span is flagged when the value is `> threshold`. |

### `masked_asr_alignment.eval` (evaluation-analyst)
| Module | Name | Signature / contract |
|---|---|---|
| `eval.metrics` | `SpanResult` | frozen dataclass: `dataset, clip_id, span_id, format, span_score_digit, span_score_cardinal, per_char_digit, per_char_cardinal, sentence_loss_digit, sentence_loss_cardinal, digit_leak=False, latin_adjacent=False, label=None` |
| | `delta` | `(r) -> float`. Equals `span_score_cardinal - span_score_digit`. |
| | `span_winner` | `(delta, eps) -> "cardinal" \| "digit" \| "tie"`. A tie when `abs(delta) < eps`. |
| | `sentence_winner` | `(r) -> "cardinal" \| "digit"`. The lower sentence loss wins. |
| | `win_rates` | `(results, eps) -> {"cardinal", "digit"}`. A tie counts 0.5 for each reading; `digit_leak` spans are excluded. |
| | `mean_delta` | `(results) -> float`. `digit_leak` spans are excluded. |
| | `agreement` | `(results, eps) -> (rate, [(clip_id, span_id), ...])` |
| | `per_char_flip_share` | `(results, eps) -> float` |
| | `silver_accuracy` | `(results, eps) -> float` |
| | `summarize` | `(results, eps, n_resamples=1000, seed=BOOTSTRAP_SEED) -> {format \| "overall": {...}}`. The keys are `n_spans, n_digit_leak, n_latin_adjacent, n_ties, win_rate_cardinal, win_rate_digit, win_rate_cardinal_ci, mean_delta, mean_delta_ci, agreement, disagreements`. Raises `ValueError` on mixed datasets. |
| `eval.bootstrap` | `bootstrap_replicates` | `(results, statistic, n_resamples=N_BOOTSTRAP, seed=BOOTSTRAP_SEED) -> np.ndarray`. Resamples whole clips with replacement. |
| | `bootstrap_ci` | `(results, statistic, n_resamples=..., seed=..., level=0.95) -> (lo, hi)` |
| `eval.run_io` | `REQUIRED_RECORD_KEYS` | `dataset, clip_id, span_id, format, reading, main, sum_logprob, n_frames, n_blank, n_chars, sentence_loss` |
| | `write_score_records` | `(run_dir, records) -> Path`. Writes JSONL, one line per candidate. Raises `ValueError` on a missing key. |
| | `write_run_manifest` | `(run_dir, *, git_commit, model_revisions, eps, leak_threshold, dropped_clip_ids) -> Path` |

### `masked_asr_alignment.data` (data-curator)
| Module | Name | Signature / contract |
|---|---|---|
| `data.clips` | `drop_long_clips` | `(durations: Mapping[str, float], max_seconds=MAX_CLIP_SECONDS) -> (kept_ids, dropped_ids)`. Keeps input order and drops only clips `> max_seconds`. |
| `data.fleurs` | `safe_extract` | `(tar_path, dest) -> list[Path]`. Extracts with `filter="data"` and returns the extracted regular files. |
| | `check_extraction` | `(extracted, tsv_path) -> None`. Raises `ValueError` unless the file names and count match the TSV's 2nd column. |
| `data.tvspeech` | `load_tvspeech` | `(parquet_path) -> list[Clip]`. Reads with pyarrow. Each `Clip` has at least `clip_id` (`audio_id`), `transcript` (`sentence`), and `duration_s`. |

## Tests

Counts are collected test items, with parametrized cases counted separately. Total: 261 items in 15 files.

| File | Module | Items |
|---|---|---|
| `tests/test_numbers_normalize.py` | numbers.normalize | 36 |
| `tests/test_numbers_spans.py` | numbers.spans | 28 |
| `tests/test_numbers_candidates.py` | numbers.candidates | 44 |
| `tests/test_numbers_recover.py` | numbers.spans (recovery) | 13 |
| `tests/test_align_vocab.py` | align.vocab | 16 (3 `model`) |
| `tests/test_align_ctc.py` | align.ctc | 12 |
| `tests/test_align_window.py` | align.window | 12 |
| `tests/test_scoring_span_score.py` | scoring.span_score | 19 |
| `tests/test_eval_metrics.py` | eval.metrics | 25 |
| `tests/test_eval_bootstrap.py` | eval.bootstrap | 8 |
| `tests/test_eval_run_io.py` | eval.run_io | 5 |
| `tests/test_constants.py` | constants | 6 |
| `tests/test_data_loading.py` | data.* | 13 (2 `data`) |
| `tests/test_project_limits.py` | all of src/ (static) | 21 |
| `tests/test_helpers_selfcheck.py` | test oracles only | 3 |

### numbers.normalize (§3)
| ID | Checks | Spec | Status |
|---|---|---|---|
| NORM-01 | ํ+า folds to ำ | §3.1 | active |
| NORM-02 | ๐–๙ → 0–9 | §3.1 | active |
| NORM-03 | Thai digits inside text become Arabic | §3.1 | active |
| NORM-04 | ฌ and ฯ do not survive; the output is in the vocabulary (the exact mapping is not checked) | §3.1 | active |
| NORM-05 | ๆ repeats the previous word (เด็กๆ, ช้า ๆ with a space, ไปๆมาๆ) | §3.2 | active |
| NORM-06 | no ๆ survives | §3.2 | active |
| NORM-07 | พ.ศ. → พุทธศักราช, and the year is kept | §3.3 | active |
| NORM-08 | ค.ศ. → คริสต์ศักราช | §3.3 | active |
| NORM-09 | punctuation outside spans is stripped | §3.4 | active |
| NORM-10 | each punctuation mark, including `. , - %`, is stripped | §3.4 | active |
| NORM-11 | spaces are removed | §3.5 | active |
| NORM-12 | `prenormalize` keeps spaces, so span detection still sees them | §3.5, §4 | active |
| NORM-13 | number-free sentences normalize into the vocabulary | §3.6 | active |
| NORM-14 | `finalize_target` is idempotent | §3.4–3.5 | active |
| NORM-15 | `prenormalize` leaves Arabic digits for the candidates | §3.1, §4 | active |

### numbers.spans (§3.7, §4)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SPAN-01 | the `FORMATS` constant | §4 | active |
| SPAN-02 | price, time (นาฬิกา, โมง), date (ปี), and สตางค์ spans: format, value, and the span includes its unit | §4 | active |
| SPAN-03 | a price span is exactly the number plus บาท | §4 | active |
| SPAN-04 | phone span `081-234-5678` | §4 | active |
| SPAN-05 | a date with a month name: all spans are dates and cover the month and both numbers | §4 | active |
| SPAN-06 | a year after พ.ศ. is a date span | §3.3, §4 | active |
| SPAN-07 | plain number; the span is just the number | §4 | active |
| SPAN-08 | Thai-digit price, date, and plain spans | §3.1, §4 | active |
| SPAN-09 | Thai-digit phone span | §3.1, §4 | active |
| SPAN-10 | `source[start:end] == span.text` | §4 | active |
| SPAN-11 | spans are sorted and disjoint | §4 | active |
| SPAN-12 | detected spans carry no label | §2 | active |
| SPAN-13 | no number means no span | §4 | active |
| SPAN-14 | `latin_adjacent` is set when a Latin word sits directly before or after the span | §3.7 | active |
| SPAN-15 | `latin_adjacent` is clear with no Latin word | §3.7 | active |
| SPAN-16 | `latin_adjacent` is clear when the Latin word is far away | §3.7 | active |

### numbers.candidates (§3.4–3.6, §4)
| ID | Checks | Spec | Status |
|---|---|---|---|
| CAND-01 | the digit-word table | §4 | active |
| CAND-02 | exactly one main digit and one main cardinal | §4 | active |
| CAND-03 | full target texts, hand-written, for price, Thai-digit price, time, year, and plain | §3–4 | active |
| CAND-04 | span offsets cover the reading and its units | §4 | active |
| CAND-05 | candidates differ only inside the span (same left and right context, variants included) | §4 | active |
| CAND-06 | the context equals the normalized original | §3.4–3.5, §4 | active |
| CAND-07 | candidate offsets are valid | §4 | active |
| CAND-08 | targets are fully verbalized and in the vocabulary (phone dashes replaced) | §3.4, §3.6 | active |
| CAND-09 | the main digit reading of a phone uses ศูนย์ | §4 | active |
| CAND-10 | โอ for 0 is a variant, never main | §4 | active |
| CAND-11 | สิบโมง for 10 นาฬิกา is a variant, never main | §4 | active |
| CAND-12 | the cardinal reading equals pythainlp `num_to_thaiword` | §4 | active |

### numbers recovery (§4, TVSpeech)
| ID | Checks | Spec | Status |
|---|---|---|---|
| REC-01 | label, value, format, and span text for words read as cardinal or digit (price, year, time) | §4 | active |
| REC-02 | offsets point at the span text | §4 | active |
| REC-03 | a phone number read digit by digit gets the label `digit` | §4 | active |
| REC-04 | no number words means no spans | §4 | active |
| REC-05 | the labelled candidate reproduces the transcript; the other reading is generated | §2, §4 | active |

### align.vocab (§3.6)
| ID | Checks | Spec | Status |
|---|---|---|---|
| VOC-01 | `load_vocab` reads 80 symbols | §3 | active |
| VOC-02 | `load_vocab` rejects a wrong size | §3 | active |
| VOC-03 | the character count is the same before and after lookup; round-trips; never `<blank>` or `<unk>` | §3.6 | active |
| VOC-04 | raises on ๆ, Thai digits, ฯ, ฌ, decomposed ำ, Latin, `!` | §3.6 | active |
| VOC-05 | `VocabError` is a `ValueError` | §3.6 | active |
| VOC-06 | a failing clip is skipped and logged with its id | §3.6 | active |
| VOC-07 | a passing clip is not logged | §3.6 | active |
| VOC-08 | the embedded test vocabulary equals the model file (`model`) | §3 | active |
| VOC-09 | `load_vocab` works on the model file (`model`) | §3 | active |
| VOC-10 | the head config has `vocab_size` 80 and 50 frames/s (`model`) | §3, §5.1 | active |

### align.ctc (§5.1–5.2, §6)
| ID | Checks | Spec | Status |
|---|---|---|---|
| CTC-01 | the best path follows peaked synthetic emissions | §5.2 | active |
| CTC-02 | one label per frame, and the path collapses to the target | §5.2 | active |
| CTC-03 | hand-computed character frame ranges | §5.3 | active |
| CTC-04 | repeated characters are separated by a blank | §5.3 | active |
| CTC-05 | a wrong character count raises | §5.3 | active |
| CTC-06 | ranges are monotonic and inside the clip | §5.3 | active |
| CTC-07 | the sentence loss equals a brute-force sum over all paths | §6 | active |
| CTC-08 | the sentence loss is not length-normalized | §6 | active |
| CTC-09 | the sentence loss covers the first and last frames | §6 | active |
| CTC-10 | the spoken transcript has the lower sentence loss | §6 | active |
| CTC-11 | MPS log-probs are aligned on CPU (skipped without MPS) | §5.1 | active |

### align.window (§5.3–5.4)
| ID | Checks | Spec | Status |
|---|---|---|---|
| WIN-01 | hand-computed W; boundary blanks inside | §5.3–5.4 | active |
| WIN-02 | no left context: W starts at frame 0 | §5.3 | active |
| WIN-03 | no right context: W ends at the clip's own frame count | §5.3 | active |
| WIN-04 | W depends only on the context characters | §5.3 | active |
| WIN-05 | `common_window` is the union, including the [47,73) vs [47,69) case | §5.3 | active |
| WIN-06 | `common_window` is symmetric | §5.3 | active |
| WIN-07 | 20 ms frames to seconds | §5.1 | active |
| WIN-08 | `n_clip_frames` on whole seconds (30 s → 1500) | §5.1 | active |
| WIN-09 | `n_clip_frames` stays ≤ 1500 | §5.1 | active |
| WIN-10 | W's time interval stays inside the clip | §5.3 | active |

### scoring.span_score (§5.3–§7)
| ID | Checks | Spec | Status |
|---|---|---|---|
| SCO-01 | `window_stats` hand-computed (sum, frames, blanks) | §6 | active |
| SCO-02 | the mask: frames outside W don't matter, frames inside do | §5.3 | active |
| SCO-03 | the per-frame mean is unchanged when W is padded with identical-score frames | §5.3, §6 | active |
| SCO-04 | the spoken reading wins; exact sums and means for both candidates; `n_blank`, `n_chars`, `per_char` | §6 | active |
| SCO-05 | per-candidate windows differ ((2,5) vs (3,5)); both candidates are scored on the union (2,5) | §5.3 | active |
| SCO-06 | padding invariance through `score_span` | §5.3, §6 | active |
| SCO-07 | W is inside the clip, and `n_frames == end - start` | §5.3 | active |
| SCO-08 | span at the transcript end: W ends at the last clip frame | §5.3 | active |
| SCO-09 | `sentence_loss` equals the full-transcript CTC loss | §6 | active |
| SCO-10 | variants are scored and returned in order with `main=False` | §4 | active |
| SCO-11 | raises without exactly one main digit and one main cardinal | §4 | active |
| SCO-12 | raises `VocabError` on an out-of-vocabulary target | §3.6 | active |
| SCO-13 | `digit_leak` flags a posterior of 0.6 | §7 | active |
| SCO-14 | `digit_leak` does not flag 0.4 | §7 | active |
| SCO-15 | `digit_leak` looks only at the frames of W | §7 | active |
| SCO-16 | the default threshold is 0.5 (0.55 flags, 0.45 does not) | §7 | active |
| SCO-17 | digits are found by symbol in the real 80-symbol vocabulary | §7 | active |

### eval.metrics (§6, §8)
| ID | Checks | Spec | Status |
|---|---|---|---|
| EVM-01 | Δ sign: positive means cardinal | §6 | active |
| EVM-02 | tie rule `|Δ| < ε` (strict); boundary ±ε is not a tie | §6 | active |
| EVM-03 | sentence winner: the lower loss | §6 | active |
| EVM-04 | win rate on the toy table: 0.625 / 0.375 | §6, §7(a) | active |
| EVM-05 | win rates sum to 1 | §6 | active |
| EVM-06 | all ties give 0.5 / 0.5 | §6 | active |
| EVM-07 | `digit_leak` spans leave the main win rate | §7 decision 1(a) | active |
| EVM-08 | mean Δ on the toy table: 0.09 | §8 | active |
| EVM-09 | agreement 2/3, disagreement list `[(c3, s4)]` | §6 | active |
| EVM-10 | agreement 1.0 with an empty list | §6 | active |
| EVM-11 | per-character flip share: 0.5 | §8 | active |
| EVM-12 | silver accuracy: 0.75 | §8 | active |
| EVM-13 | `summarize` keys: each format plus `overall` | §8 | active |
| EVM-14 | counts: spans, `digit_leak`, `latin_adjacent`, ties per format and overall | §8 | active |
| EVM-15 | win rate and mean Δ per format and overall | §8 | active |
| EVM-16 | CIs are present and ordered | §8 | active |
| EVM-17 | disagreements are listed with clip ids | §6 | active |
| EVM-18 | `summarize` is reproducible with a fixed seed | §8–9 | active |
| EVM-19 | mixing FLEURS and TVSpeech raises | §8 | active |

### eval.bootstrap (§8–9)
| ID | Checks | Spec | Status |
|---|---|---|---|
| BOOT-01 | 1,000 resamples by default | §8 | active |
| BOOT-02 | same seed gives the same replicates | §8–9 | active |
| BOOT-03 | the default seed is fixed | §8–9 | active |
| BOOT-04 | different seeds give different replicates | §8 | active |
| BOOT-05 | the resampling unit is the clip (values only in {0, 0.75, 1}) | §8 | active |
| BOOT-06 | the CI is ordered and within the replicates | §8 | active |
| BOOT-07 | one clip gives a degenerate CI | §8 | active |
| BOOT-08 | the 95 % CI contains the 50 % CI | §8 | active |

### eval.run_io (§6, §9)
| ID | Checks | Spec | Status |
|---|---|---|---|
| RUN-01 | the required record keys cover every raw value from §6 | §6, §9 | active |
| RUN-02 | JSONL, one line per candidate | §9 | active |
| RUN-03 | a record missing a raw value is rejected | §9 | active |
| RUN-04 | manifest fields: git commit, model revisions, ε, leak threshold, dropped clip ids | §9 | active |
| RUN-05 | the records and the manifest are separate files | §9 | active |

### constants
| ID | Checks | Spec | Status |
|---|---|---|---|
| CON-01 | pinned encoder and head revisions | 0000 #1 | active |
| CON-02 | 80 symbols, 20 ms frames, 30 s limit | §2, §5.1 | active |
| CON-03 | leak threshold 0.5 | §7 | active |
| CON-04 | ε is a float in (0, 1) | §6 | active |
| CON-05 | 1,000 resamples, 95 % CIs, integer seed | §8 | active |
| CON-06 | function defaults are the constants | §6–9 | active |

### data (§2)
| ID | Checks | Spec | Status |
|---|---|---|---|
| DATA-01 | longer than 30 s is dropped; exactly 30.0 s is kept | §2 decision 4 | active |
| DATA-02 | nothing to drop | §2 | active |
| DATA-03 | `safe_extract` extracts regular files inside `dest` | §2 | active |
| DATA-04 | refuses `../` path traversal; nothing written outside | §2 | active |
| DATA-05 | refuses an absolute symlink | §2 | active |
| DATA-06 | every `extract`/`extractall` call in `src/` passes `filter="data"`; FLEURS extraction exists | §2 | active |
| DATA-07 | `check_extraction` accepts a matching TSV | §2 | active |
| DATA-08 | `check_extraction` rejects a missing file, an extra file, or the same count with a different file | §2 | active |
| DATA-09 | pyarrow is importable | §2 decision 2 | active |
| DATA-10 | FLEURS: 1,460 clips, 13 over 30 s, 1,447 kept (`data`) | §2 | active |
| DATA-11 | TVSpeech: 570 clips, unique ids, all ≤ 29.74 s, none dropped (`data`) | §2 | active |

### project limits (0000 conditions, 0001 §9)
| ID | Checks | Spec | Status |
|---|---|---|---|
| LIM-00 | the `src/` package exists | — | active |
| LIM-01 | no `trust_remote_code` other than `False` (AST plus text match) | 0000 | active |
| LIM-02 | no network inference: no InferenceClient or hosted endpoints, no openai or anthropic, no raw HTTP clients (15 patterns) | brief | active |
| LIM-03 | no `torch.load` or `pickle`/`dill`/`joblib` | 0000 (.safetensors only) | active |
| LIM-04 | `from_pretrained` never sets `use_safetensors=False` | 0000 | active |
| LIM-05 | `standalone_align` is never referenced | 0000 | active |
| LIM-06 | Hub downloads pass `revision=`, and the file sets `HF_HUB_DISABLE_XET` | 0000, §9 | active |

### Oracle self-checks
| ID | Checks | Status |
|---|---|---|
| SELF-01..03 | peaked emissions are normalized; the brute-force CTC equals torch `ctc_loss(reduction="sum")`; torchaudio's reference path matches CTC-01 | active |

### Planned (not written)
| ID | What | Spec | Why planned |
|---|---|---|---|
| PLAN-01 | ε equals its calibrated value | §6 | The number is fixed on TTS and TVSpeech before FLEURS. Give qa-reviewer the value. |
| PLAN-02 | leak detector separation on known spans (≤ 0.15 clean, ≥ 0.88 affected) | §7 | Needs the model and a list of labelled spans to check against; the 0.5 cut-off is `[ASSUMPTION]`. |
| PLAN-03 | TTS end-to-end: the known reading wins (`synthetic` and `model`) | §2 decision 5 | The fixture manifest format and the expected pass rate are not given. |
| PLAN-04 | emissions: fp32 on MPS, padded to 30 s, cropped to `n_clip_frames` (`model`) | §5.1 | Needs an emissions interface. Proposed: `align.emissions.clip_log_probs(audio: np.ndarray, sr: int) -> Tensor[T_clip, 80]`. Confirm before I write it. |
| PLAN-05 | transcripts with several spans: how the other spans read in each candidate's context | §4 | Open question 1 |
| PLAN-06 | `latin_adjacent` spans in or out of the main win rate; the "within 1 word" distance; Latin removal from targets | §3.7 | Open questions 2 and 3 |
| PLAN-07 | ties, `digit_leak`, and `latin_adjacent` in agreement, per-character flip, and silver accuracy | §6, §8 | Open question 2 |
| PLAN-08 | secondary variant table | §4 | Format not specified |
| PLAN-09 | (d) Whisper-decoder scorer for flagged spans | §7 | Smoke test only; becomes testable after the spec amendment |
| PLAN-10 | the run report credits TVSpeech, records the licence version as unknown, and lists the dropped FLEURS ids | §2, §8 | Report format not specified (the manifest part is RUN-04) |
| PLAN-11 | ฌ/ฯ exact mapping; phone cardinal reading; single-digit spans (identical readings); date split into spans | §3.1, §4 | Open question 4 |
| PLAN-12 | which W the variants use | §4, §5.3 | Open question 5 |
| PLAN-13 | after extraction, `data/interim/fleurs_th_th/` matches the TSVs (`data`) | §2 | Waits for the extraction location and layout from data-curator |

### Not testable by an automated test
- That ε is fixed before any FLEURS run and never changed. This is a process rule. RUN-04 records ε per run, so a change becomes visible.
- That synthetic TTS clips are "never evidence". This is a reporting rule.
- Non-commercial use and licence terms.

## Open questions for research-lead
1. **Multi-span transcripts:** when a transcript has several number spans, how are the other spans written in each candidate's context? Kept as digits (they're in the vocabulary, but 0000 says to verbalize every digit), as cardinal, or as the same reading? Both candidates need identical context.
2. **Which spans enter each statistic:**
   - Are `latin_adjacent` spans excluded from the main win rate, like `digit_leak`?
   - For agreement, per-character flip share, and silver accuracy: are ties and flagged spans excluded?
   - How is a span tie compared with the sentence winner?
   - Does the per-character measure use the same ε, even though ε is defined per frame?
3. **Latin words:** the vocabulary has no Latin symbols, and §3.6 skips any clip with an out-of-vocabulary character. Are Latin words removed from the target (and how), or is every clip with Latin skipped? Does "within 1 word" mean directly adjacent, or at most one word between?
4. **Missing rules:**
   - the ฌ and ฯ mapping (for example ฌ→ช; ฯ dropped, or กรุงเทพฯ expanded);
   - the cardinal reading of phone numbers (leading 0, digit grouping);
   - single-digit spans, where both readings are the same word: count them as a tie, or exclude them?
   - whether "15 มกราคม 2567" is one date span or two.
5. **W edges and variants:**
   - Confirm that W never includes the 30 s padding. Tests assume W ends at the clip's real last frame when there is no right context.
   - Confirm that variants are scored on the main pair's W. This is the current interface, but it is not tested.
