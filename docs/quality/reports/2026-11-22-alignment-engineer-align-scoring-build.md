# Phase B report: `alignment-engineer/align-scoring-build`

- Reviewer: qa-reviewer
- Date: 2026-11-22
- Branch under review: `alignment-engineer/align-scoring-build` at 2f20090
  - one commit on top of main 2470d2a
  - adds `constants.py`, `align/` (vocab, ctc, window, emissions, model) and `scoring/` (span_score, decoder_score)
- Review method: 2f20090 was checked out detached in the qa-reviewer worktree, read-only. The builder's worktree was not touched.
- Specs:
  - 0000 (download and safety conditions)
  - 0001 §3, §5–7 and §9
  - 0002 changes 1–6 and clarifications 1–17
  - the lead's answers to the builder's questions (2026-11-22)
- Round: 1. This is the first delivery of this branch, so no failure repeats an earlier round.

## Verdict: **pass with notes**
There are no blocking findings, and every hard safety check passes. All of the builder's claims reproduce, the sanity run exactly. There are 4 non-blocking notes.

## Scope of the diff
`git diff 2470d2a..2f20090 --stat` shows 10 files, all under `src/masked_asr_alignment/`, 973 insertions. `git diff 2470d2a..2f20090 -- tests/` is **empty**.

## Test results (2f20090, data and models set)

| Run | Total | Pass | Fail | Skip | Failure reasons |
|---|---|---|---|---|---|
| Phase A suite, `MASKED_ASR_RUN_MODEL` unset | 425 | **340** | **76** | **9** | all `ModuleNotFoundError: masked_asr_alignment.eval`: the 74 eval tests, plus CON-06 and DEC-08 (both import `eval`) |
| Phase A suite, `MASKED_ASR_RUN_MODEL=1` | 425 | **349** | **76** | **0** | same 76 |
| `-m model` only (`MASKED_ASR_RUN_MODEL=1`) | 9 | 9 | 0 | 0 | 12.7 s on a cold disk cache (11.9 s of it is the first load); the full suite with the model took 7.7 s once warm |
| With the 20 new review tests (below), changed files only, model on | 86 | 84 | 2 | 0 | DEC-08 and CON-06 (`eval`). All 20 new items pass. |

- **Builder's counts: confirmed** (340 / 76 / 9 and 349 / 76 / 0).
- **The 261 tests that passed before still pass.** Every failure is an `eval` import.
- **Model tests run serially.** In the sanity run, the MPS driver peaked at **4.43 GB**, as claimed.

## Hard safety checks

| Check | Result | Evidence |
|---|---|---|
| Offline loading | OK | All 3 `from_pretrained` calls (`WhisperConfig`, `WhisperTokenizerFast`, `WhisperFeatureExtractor`; `align/model.py:145, 181, 200`) pass `local_files_only=True`. New static guard: LIM-07. |
| safetensors only, no `torch.load` or pickle | OK | `safetensors.torch.load_file` for `head.safetensors` and `model.safetensors` (`model.py:117, 147`). LIM-03 passes, and a grep for pickle, torch.load and joblib is empty. |
| No `trust_remote_code` | OK | LIM-01; grep empty |
| `standalone_align.py` never imported or run | OK | LIM-05; grep empty. The head is re-implemented (`model.py:83-133`). I **read** the shipped file only to compare structure, without importing or running it. The re-implementation matches its `load_head`: proj → GELU → pre-norm Transformer → LayerNorm → linear, loaded with `strict=True`. It also matches the crop of the encoder output to the real frames before the head (reference line 93; `emissions.py:35`). |
| No network calls | OK | LIM-02 (15 patterns); grep for `requests`, `httpx`, `urllib`, `socket` and hub download functions is empty. The test-time socket guard was active during all runs. |
| Revisions checked against the download metadata | OK | `_check_revision` (`model.py:70-77`) compares the commit in `.cache/huggingface/download/<file>.metadata` with the pin. It is called for the head (config, vocab, weights), the encoder (config, weights, preprocessor config, tokenizer.json) and the tokenizer files. New tests MOD-03 … 05 cover the right revision, the wrong revision and a missing record. All 14 download records on disk name the pinned commits (`945a87c…`, `da0a5a6…`). |

## Spec review

| Rule | Where | Result |
|---|---|---|
| §3.6 vocabulary assertion | `align/vocab.py` | OK. One id per character; never `<blank>` or `<unk>`. **Whitespace is refused (accepted lead answer 4; new VOC-11).** |
| §5.1 fp32 emissions on MPS, CPU forced alignment, padded to 30 s and cropped to the real frames | `align/emissions.py`, `align/model.py:254-277`, `align/ctc.py` | OK. The real frame count comes from the feature-extractor attention mask and is checked against `n_clip_frames`. **New EMI-04:** the two agree for 1.013 s, 7.777 s, 29.99 s and 30 s, so no padding enters W. |
| §5.3 common window W; variants on the main pair's W | `scoring/span_score.py:93-135` | OK (SCO-05, 18, 19) |
| §6 raw values, main measure, per character, all-paths sentence loss | `span_score.py`, `ctc.py:69-86` | OK. The sentence loss is summed, in float64. |
| §7 digit leak: the max posterior of a single digit symbol over W, flagged when above 0.5 | `span_score.py:138-157` | OK per SCO-13/17 and the §7 wording. **The smoke test summed the digit mass; on the 10 sanity spans the two differ by ≤ 0.001** (`leak_compare.py` rerun: the only difference is 0.999 vs 1.000), and no flag changes. |
| 0002 ch. 2–4 decoder: summed span CE over overlapping BPE tokens, ΔDEC, `bpe_cross` falling back to sentence CE, prior-subtracted score | `scoring/decoder_score.py` | OK. The prompt is as specified, `proj_out` is tied (`model.py:150, 160, 207`; new MOD-08), and `<\|endoftext\|>` is not scored (accepted lead answer 2). `decoder_delta` refuses anything but (digit, cardinal) (accepted lead answer 4; new DEC-14). |
| 0002 ch. 5–6 constants | `constants.py` | OK: `EPS_DEC` 0.5, `PRIOR_GAP_POINTS` 10, `BOOTSTRAP_SEED` 20261121 (accepted lead answer 1; new CON-09) |
| 0002 cl. 11 models folder | `model.py:52-63` | OK (new MOD-01, MOD-02) |
| Decoder length limit (448 positions) | `decoder_score.py:196-198` | OK. It raises rather than truncating. With the real tokenizer the longest normalized transcript is **382** tokens (TVSpeech) and 247 (FLEURS), against a limit of 444 text tokens; none is within 50 of it. |

## Sanity numbers, rerun
I read `sanity_run.py` and `leak_compare.py` before running them. Both only read data and the model, and write only to the path given on the command line. I reran `sanity_run.py` against 2f20090 into the qa scratchpad.
- **Identical to the builder's `result.json`:** 10 of 10 rows, every field equal. The maximum numeric difference is 0.0, so the pipeline is deterministic.
- **TTS fixtures:**
  - combined scorer correct on **6 / 6**;
  - **CTC alone 5 / 6**: the miss is `year2567_cardinal`, with leak 0.903, which the decoder then decides;
  - decoder alone 6 / 6.
- **FLEURS:** the 3 FLEURS clips all come out cardinal; `ปี 1967` is clean (leak 0.149, CTC decides).

## Findings (all non-blocking)

| # | Where | Finding |
|---|---|---|
| N1 | `span_score.py:118` | `_own` is an unused loop variable (Pyright). Each candidate's own window is used where it's needed, for the main pair at line 116. Use `_`. |
| N2 | `model.py:179-181` | The tokenizer revision check covers `tokenizer.json`, `tokenizer_config.json`, `added_tokens.json` and `special_tokens_map.json`, but not `vocab.json`, `merges.txt` or `normalizer.json`, which `WhisperTokenizerFast.from_pretrained` may also read. There is no current exposure: all three download records on disk name the pinned commit. Add them to the list for completeness. |
| N3 | `model.py:70-77` | The revision check compares only the recorded commit. Unlike `data/provenance.py`, it does not compare the sha256 of the LFS weights (`model.safetensors`, `head.safetensors`) with the recorded etag, so a corrupted or replaced weights file under the right metadata would still load. Hashing about 3 GB on every load is costly; caching the result per file size and mtime would make it cheap. |
| N4 | `decoder_score.py:196-198` | A candidate past the 448-token decoder limit raises `ValueError` for the whole span. That doesn't happen on current data (longest 382 tokens), but evaluation-analyst should catch it per span and count it, rather than let it stop a run. |

## Tests added (Phase A additions on this branch, based on main 2470d2a)
20 items; the suite is now 445 items.

| ID | Checks | Source |
|---|---|---|
| MOD-01 … 05 | `models_dir()` env var and missing-folder error; `head_symbols()` accepts the pinned revision and refuses another revision or a missing download record (a tiny fake models folder, no model needed) | lead answer 3; 0000 pinned revisions |
| MOD-06 … 08 (`model`) | `head_symbols()` on the real head; `load_tokenizer()` is fast and knows `<\|th\|>`; `load_model_a()` is cached, has the right symbols, `proj_out` tied, fp32 | lead answer 3; 0002 ch. 3 (replaces PLAN-14) |
| VOC-11 (×4) | `encode_target` refuses a space, tab or newline | §3.5; lead answer 4 |
| EMI-04 (×4, `model`) | frame count for lengths that aren't whole frames, and for exactly 30 s | §5.1; 0002 cl. 5 |
| DEC-14 (×2) | `decoder_delta` refuses swapped arguments and variants | lead answer 4 |
| CON-09 | `BOOTSTRAP_SEED == 20261121` | lead answer 1 |
| LIM-07 | every `from_pretrained` uses `local_files_only=True` | 0000; hard safety rule |

On 2f20090 all 20 pass. On main (no align or scoring), they fail with `ModuleNotFoundError` until this branch lands, except LIM-07, which passes trivially.

The catalog now records:
- the `align.model` public interface;
- the accepted stricter checks;
- the end-of-text exclusion;
- the seed;
- the new test rows;
- the totals.

## Questions (to research-lead)
1. **N3:** should the model loader verify the sha256 of the weights files against the LFS etag (cached per file), as the data build does, or is the commit check enough?
2. **N4:** a candidate over the decoder's token limit raises for its span. Should evaluation-analyst count such spans as a separate exclusion, with its own count in the report?
3. **PLAN-03:** the 6 TTS fixtures now pass 6/6 combined, but their texts and truths live only in the builder's scratchpad script. Should data-curator add a small fixture manifest under `data/synthetic/` (text, truth, reading)? Then the end-to-end check can become a `synthetic` + `model` test with an agreed pass rate.
