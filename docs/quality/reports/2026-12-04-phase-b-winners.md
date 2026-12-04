# Phase B (short form): `evaluation-analyst/winners-export` @ fb0518c

- Date: 2026-12-04
- Base: 60cdc50. Spec: `docs/decisions/0007-winners-by-span-export.md`, with clarifications 1 to 4 and the 2026-12-04 refinement of clarification 2. The refinement is read from the main checkout, where it is not yet committed.
- Diff: `README.md` (+8) and `src/masked_asr_alignment/eval/winners.py` (+274, new). There are no changes to `tests/`.
- **Verdict: PASS**, with no blocking items.

## Tests
| Run | Result |
|---|---|
| `uv run --frozen pytest tests/test_eval_winners.py -q` | 27 passed (WIN-01 to WIN-18) |
| `uv run --frozen pytest -q` (full suite) | 984 items: 955 passed, 29 skipped, 0 failed (as expected) |

This is the first Phase B round for 0007, so there are no earlier failures to compare against.

## Points the tests don't cover, checked by reading the code
| Point | Result |
|---|---|
| Cl. 2 (refined): `best_variant` takes the largest margin over the better main reading, and an equal margin goes to the earlier record | OK. `winners.py:110-120` computes `v - max(digit, cardinal)` for CTC `span_score` and `min(digit, cardinal) - v` for decoder CE. The measure is `judged.comparison.measure`, the one that `variants._judge` picks (span CE or sentence CE when `bpe_cross`). Only `beats_both` variants qualify (`:139`), and the strict `>` at `:142` keeps the earlier record on an equal margin. |
| Cl. 3: excluded rows have null score, flag and variant fields | OK. `_NULL_WHEN_EXCLUDED` (`:80-83`) covers every field that cl. 3 lists. `value` and `span_text` come from the exclusion item, and `reason` is the first item's reason. On the real file, 0 of the 316 excluded rows have a non-null value in any of these fields. |
| Reuse, not reimplementation | OK. The winner, delta and decoder delta come from `metrics`. Spans, `_judge` and `_value` come from `variants`. `_read_json`, `_resolved_out`, `_tmp_path`, `_write_atomic` and `_json_default` come from `resummarize`, and the readers come from `run_io`. The only new arithmetic is the cl. 2 margin, which the spec asks for. |
| README entry | OK. `--help` lists `--run`, `--out` and `--overwrite`, which matches `README.md:174-180` and decision 1. |
| Project limits | OK. No model is loaded, there is no network access and there is no `trust_remote_code`. Reads come only from `run_dir`, and the output is written only through tmp and then a rename. |

## Real file spot check (read-only)
`data/results/winners/tvspeech-winners_by_span.jsonl` has 786 rows: 468 `winner`, 2 `tie` and 316 `excluded`, as expected. Both `summary.json` and `run_manifest.json` give eps 0.02 and eps_dec 0.5. I checked 3 rows against `data/runs/20261125-tvspeech-full-b69f3be/scores.jsonl`:
1. `5c6hg2Vn43M_82976_112224/s4` (CTC, `winner` cardinal). The record gives Δ = -0.15763 - (-8.55432) = 8.39669, and the row has `delta` 8.396694. `winner_reading` is `text[171:175]` = "ร้อย". The flags match: multi_span true, and the other three are false.
2. `5c6hg2Vn43M_1604000_1619616/s0` (decoder, `tie`). The record gives ΔDEC = 0.67824 - 0.79959 = -0.12135, and the row has `delta` -0.121347. Since |ΔDEC| < 0.5, the span is a tie, and its texts are null. The flags match: digit_leak and multi_span are true.
3. `5c6hg2Vn43M_24416_53728/s0` (`excluded`). It has a single `single_digit` item, so `value` is null and `span_text` is "หนึ่ง", as cl. 3 requires.

`variant_best` is false on every row. This agrees with `variants.variant_best_spans`, which returns `[]` for the run's 2 variant records: both lose to the main reading by margins of -9.105 and -1.275.

## Notes (non-blocking)
1. `_best_variants` (`winners.py:135`) does not skip `single_digit` spans, but `variants.variant_best_spans` does. This has no effect today, because `single_digit` spans have no score records (0 in this run), so they appear only as excluded rows. If such records ever appear, the two could disagree.
2. The code relies on the private helpers `variants._spans`, `_judge` and `_value`, and on `resummarize._*`. Reusing them is what the spec asks for, but a rename in either module would break `winners.py` without warning. WIN tests would catch it.
