# 0007: Per-span winners file (`winners_by_span.jsonl`) from a finished run

- Status: **Accepted** on 2026-12-03. The user's answer, verbatim: "Approve as proposed (Recommended)"
- **Partly superseded on 2026-12-04 by [0008](0008-winners-by-clip-export.md).** The per-span output file (decision 3) is replaced by a per-clip file. Decisions 2 (the winner rule), 5 (variants) and 6 (guards), and the clarifications, still apply.
- Date: 2026-12-03
- Author: research-lead
- The user's request and answers, verbatim:
  - Request: "I also need to use this project to find text that can use from winning by score. Can you add that file too?"
  - Form: "Per span only"
  - Unclear spans: "Keep, and mark it"
  - Variants: "Main winner (Recommended)"
  - Review: "Full pipeline, but help me save my cost too."
  - Plan approval: "go"
- Based on:
  - `src/masked_asr_alignment/eval/run.py`: `_record` writes the full candidate transcript `text` and the span offsets; `exclusions.jsonl` holds the excluded spans with their reason.
  - `eval/metrics.py`: `winner`, `delta`, `decoder_delta`, `span_winner`.
  - `eval/variants.py`: `variant_best_spans`, `compare_variants`.
  - `eval/resummarize.py`: how to read a run and guard the output.

## Problem
A run writes one record per candidate in `scores.jsonl`. The winner is computed only inside the summary, and no file lists the winning reading or its text for each span.

## Decisions
1. **A new read-only export, `eval/winners.py`.**
   - CLI: `python -m masked_asr_alignment.eval.winners --run <run_dir> --out <file.jsonl> [--overwrite]`.
   - It loads no model and aligns nothing. It reads `scores.jsonl`, `exclusions.jsonl`, `summary.json` and `run_manifest.json` from `run_dir`, and writes only `--out`.
2. **The winner rule.** The winner is `metrics.winner(r, eps, eps_dec)`, the same rule as the reported win rates:
   - the span's deciding scorer;
   - a tie when |Δ| < ε (CTC) or |ΔDEC| < ε_dec (decoder), strictly.

   eps and eps_dec come from the run, and `summary.json` and `run_manifest.json` must agree on them, as in `resummarize`.
3. **One JSON line per span.** Scored spans come first, in record order, followed by the excluded spans from `exclusions.jsonl` that carry a `span_id`. The fields:

   | Field | Value |
   |---|---|
   | Identity | `dataset`, `clip_id`, `span_id`, `format`, `span_text`, `value` |
   | `status` | `"winner"`, `"tie"` or `"excluded"` |
   | `winner` | `"digit"`, `"cardinal"` or null |
   | `winner_text` | The winning main record's `text` (the full transcript). Null on a tie or an exclusion. |
   | `winner_reading` | `winner_text[span_start:span_end]`, the spoken form alone. Null when `winner_text` is null. |
   | `digit_text`, `cardinal_text` | Both main candidate transcripts. Null for excluded spans. |
   | Score | `scorer`, `delta` (CTC Δ or ΔDEC, signed as in `metrics`: positive means cardinal), `threshold` (ε or ε_dec) |
   | Flags | `latin_adjacent`, `digit_leak`, `bpe_cross`, `multi_span` |
   | Variant | `variant_best` (bool); `best_variant` and `best_variant_text` when it is true, otherwise null |
   | `reason` | The exclusion reason for excluded spans; null otherwise |

4. **Unclear spans are kept and marked** (the user: "Keep, and mark it"). Ties and excluded spans stay in the file, with their `status`; nothing is dropped. `latin_adjacent` spans are included and flagged, because they are scored but left out of the main win rate.
5. **Variants** (the user: "Main winner (Recommended)"). The text is always the digit-vs-cardinal winner. A variant that beats both main readings is only noted, through `variant_best` and `best_variant`.
6. **Guards**, as in `resummarize` (qa N1/N2, PLAN-19/20):
   - An `--out` equal to or inside `run_dir` (resolved) is refused before anything is written.
   - An existing `--out` is refused unless `--overwrite` is given.
   - The file is written to a temporary file first and then renamed.
   - Missing or mismatched eps or eps_dec values are refused.
7. **Scope.** No change to scoring, summaries, reports, the existing tests or the datasets. The README gets a short entry in its Running section.

## Clarifications after qa Phase A (`qa-reviewer/phase-a-0007-winners` @ 4e2f2b0)
These are lead decisions, made on 2026-12-04, within the accepted text.
1. **Which spans count as excluded** (decision 3). An excluded span has a `span_id` in `exclusions.jsonl` and no score record. It gets one row, however many items it has.
   - Items about spans that *were* scored (`latin_adjacent`, `bpe_cross`, `tv_arabic_digits`, `variant_decoder_too_long`) add no rows; the scored row already carries those flags.
   - Items with no `span_id` (for example `approximation`) add no rows.
2. **`best_variant` when several variants qualify.** Among the variants that beat both main readings, the one with the largest margin wins. The margin is measured under the span's deciding scorer, as in 0005 §3.1. Equal margins go to the earlier record.
   - *Refined on 2026-12-04, after the build asked.* "Largest margin" means the margin over the **better of the two main readings**, measured with the deciding scorer's measure. This is the same baseline for every variant, so the variant that scores best wins. It is not the rule-1 margin against each variant's own paired main reading, because when a `digit_o` and a `cardinal_*` variant both qualify, that margin could pick the worse-scoring one.
3. **The fields on excluded rows.** Nothing was scored, so all of these are null rather than false: `winner`, the texts, `delta`, `scorer`, `threshold`, `best_variant`, `best_variant_text`, the four flags and `variant_best`. `value` is null when the exclusion item has none, which is the case for `single_digit` items; `span_text` is still given.
4. **The API** follows qa's proposal:
   - `export_winners(run_dir, out, *, overwrite=False) -> Path`, and `main(argv) -> int`.
   - ValueError for an `out` inside `run_dir` (checked first) and for an eps or eps_dec problem; FileExistsError for an existing `out` when `overwrite` isn't given.
   - `bpe_cross` on a row is the span-level flag, taken from `span_bpe_cross`.

## Order of work (lean on cost, per the user)
1. The user approves this record.
2. qa-reviewer Phase A, on `qa-reviewer/phase-a-0007-winners`: one test file, `tests/test_eval_winners.py`, using fake runs in `tmp_path`, plus one `data`-marked check against the real TVSpeech run, and a catalog update. → The user merges.
3. evaluation-analyst, on `evaluation-analyst/winners-export`: `eval/winners.py` and the README lines. It writes the real file locally (git-ignored) for TVSpeech run `20261125-tvspeech-full-b69f3be`.
4. qa-reviewer Phase B, short form: the new tests, one full-suite run, a diff review, and a one-page report. → The user merges.
