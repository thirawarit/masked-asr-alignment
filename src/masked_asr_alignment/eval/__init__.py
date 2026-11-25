"""Evaluation: win rates, loss differences, cross-checks, bootstrap CIs, run files.

Implements 0001 §6, §8 and §9 as amended by 0002 (changes 1, 2, 4-6;
clarifications 2 and 7-16) and the 0003 counted exclusions (owner:
evaluation-analyst). Public interface: docs/quality/catalog.md.

- `metrics`: `SpanResult`, Δ / ΔDEC, winners, win rates, agreement checks,
  flip shares, silver accuracy, the TVSpeech prior check, `summarize`.
- `bootstrap`: `bootstrap_replicates`, `bootstrap_ci` (clips are the unit).
- `run_io`: `REQUIRED_RECORD_KEYS`, `write_score_records`, `write_run_manifest`.
- `run`: the run driver (numbers -> align -> scoring -> eval) for one dataset
  manifest. It loads the model, so it is imported only on demand.
"""
