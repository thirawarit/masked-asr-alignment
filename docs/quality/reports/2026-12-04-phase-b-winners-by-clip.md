# Phase B (short form): `evaluation-analyst/winners-by-clip` @ 9746202

- Date: 2026-12-04. Base: 1ad5563. Reviewer: qa-reviewer.
- Spec: [0008](../../decisions/0008-winners-by-clip-export.md), decisions 1–7 and clarifications 1–8 (5–8 not yet committed in the main checkout), plus 0007 decisions 2, 5 and 6.
- **Verdict: PASS.** No blocking items.

## Diff and tests
- `git diff 1ad5563..9746202 --stat`: only `README.md` and `src/masked_asr_alignment/eval/winners.py`. No change to `tests/` or `docs/decisions/`.
- `uv run --frozen pytest tests/test_eval_winners.py -q`: **54 passed** (WINC-01..36).
- Full suite, `uv run --frozen pytest -q`: **982 passed, 29 skipped, 0 failed** (1011 items). This matches the expected totals.
- `winners.py` loads no model and makes no network call. There is no `trust_remote_code` and no `from_pretrained`.

## Code review against what the tests don't cover
- **Clarification 5 (spaces):** the span is replaced with `win["text"][span_start:span_end]`, the scored candidate text, at the source offsets `text[:span.start] + reading + text[span.end:]` (`winners.py:237`, `:328-329`). Spaces inside a span follow the scored text, and spaces outside it are not touched. OK.
- **Clarification 6:** `_single_digit_span` (`:275-283`) gives `excluded` / `single_digit_mismatch` when the digit reading is missing or differs from the cardinal one. `latin_adjacent` is null in that case. Excluded spans go into `unclear_spans`, so the clip is `unclear`. OK.
- **Clarification 7:** `_n_selected` returns None when neither file records it. `partial = n_selected != len(clips)` is then True, and the summary prints "an unknown number" (`:344-348`, `:386`, `:415`). OK.
- **Clarification 8:** a run-file span id with no matching found span raises ValueError (`:318-325`). OK.
- **Reuse of 0007:** `_checked_eps`, `_resolved_out`, `_write_atomic`, `_best_variants` and `_margin_over_better_main` are unchanged. `_scored_spans` keeps the 0007 winner rule (`metrics.winner`, with Δ / ΔDEC and ε / ε_dec chosen by the deciding scorer) and the `win["text"]` reading cut. This is a reshaping of the 0007 code, not a rewrite.
- **README:** the winners sections, quick-start step 5 and the Running command all use `--run --manifest --out [--overwrite]`, which matches `--help`. The field tables match the code. No per-span fields remain (`winner_text`, `winner_reading`, `digit_text`, `multi_span`, `value`, `winners_by_span`). The counts are 1011 / 982 / 29 / 0.

## Spot check (read-only) of `data/results/winners/tvspeech-winners_by_clip.jsonl`
- **570 clips:** 295 clear, 2 unclear, 273 no_numbers. Spans: 468 winner, 2 tie, 316 single_digit. The clip order equals the manifest order. The run records `n_selected` = `n_manifest` = 570.
- **Changed text,** `NpKmGZ0nZWg_780384_806464` s2 `เจ็ดสิบเจ็ด` → `เจ็ดเจ็ด`:
  - The CTC span scores are −0.2235 (digit) and −0.2554 (cardinal), so Δ = −0.0319, |Δ| > 0.02, and digit wins.
  - W = [1159, 1198] frames, which gives 23.18 s and 0.78 s.
  - `duration` 26.08 equals the manifest's `duration_s`. Nothing else in the text changed.
- **Unclear,** `5c6hg2Vn43M_1604000_1619616` s0 (date, decoder): `dec_span_ce` is 0.6782 (digit) and 0.7996 (cardinal), so ΔDEC = −0.121 and |ΔDEC| < 0.5, a tie. The span is kept as written, `unclear_spans` is `["s0"]`, and W is 3.04 s / 1.68 s.
- **Single digit,** `4OjNzVsrxBI_720416_749664`:
  - s2 `หนึ่ง` is a `single_digit` exclusion in the run. It has `status` `single_digit`, `reading_text` `หนึ่ง`, and null timing and score fields.
  - The same clip has s3 `สิบล้าน ปี` → `สิบล้านปี` (clarification 5).
  - The file has exactly 5 spans with an inner space, as clarification 5 states: 4 winners and 1 single digit (`สอง ปี` → `สองปี`).

## Notes (non-blocking)
1. Clarifications 6–8 were made after Phase A, so no WINC test hits them. The code is correct on reading. A small follow-up Phase A could pin them, once the lead commits clarifications 5–8.
2. The README project-layout line (`README.md:353`) still says `decisions/ 0000–0007`. It should now say 0000–0008.
3. In `_clip_row` (`:319-320`), the extra-span check parses ids by number, so a malformed id such as `s01` would pass as `s1`. The run never writes such ids. Also, an exception raised by `make_candidates` for a single digit would propagate instead of becoming `single_digit_mismatch`. Both cases are theoretical only.

No earlier Phase B round exists for this branch.
