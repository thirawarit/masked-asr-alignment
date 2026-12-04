# 0008: Per-clip winners file (`winners_by_clip.jsonl`) replaces the per-span file (supersedes 0007's output)

- Status: **Accepted** on 2026-12-04. The user's answer, verbatim: "Approve as proposed (Recommended)". This includes decisions 3a and 3b and the printed summary (decision 4).
- Date: 2026-12-04
- Author: research-lead
- The user's request and answers, verbatim:
  - "Last time I said find winner by span right?" and then "I want a per-clip version instead of the current version."
  - Output: "JSONL only"
  - Ties and excluded spans in the clip text: "Keep, and flag it to the user"
  - Single digits: "Write the Thai word (Recommended)"
  - Clips with no number: "Include unchanged (Recommended)"
- Carried over from 0007, verbatim: variants "Main winner (Recommended)"; review "Full pipeline, but help me save my cost too."

## What changes
- `eval.winners` writes **one JSON line per clip** in place of one per span. The per-span output is retired.
- The rules in 0007 still apply:
  - the winner rule (decision 2);
  - the variant rule (decision 5) and clarification 2, as refined;
  - the guards (decision 6).

  Per-span results now appear inside each clip's `spans` list.

## Decisions
1. **CLI:** `python -m masked_asr_alignment.eval.winners --run <run_dir> --manifest <clip manifest> --out <file.jsonl> [--overwrite]`.
   - The manifest supplies each clip's transcript. That includes the clips with no number, which never appear in the run files.
   - The manifest must be the one the run used: the same dataset, and its sha256 equal to `run_manifest.json`'s record. Otherwise the export is refused, as in `resummarize`.
2. **How the clip text is built.**
   - Start from `prenormalize(transcript)`, which is the text the run scored.
   - Find the spans with the same function the run used: `recover_spoken_spans` on TVSpeech, `detect_spans` otherwise. Span ids are `s0, s1, …`, as in the run.
   - Every span's text must equal its `span_text` in the run files. If one differs, the export is refused, because a changed span rule would mean a new run.
   - Replace each span right to left, so the offsets stay valid:
     - **winner:** the winning main reading's spoken form, the same as `winner_reading` in 0007. If a variant is flagged, the text still uses the main winner (0007 decision 5).
     - **single digit:** its Thai word (e.g. "5" → ห้า). Both readings of a single digit are the same word, so this is not a guess, and the span counts as clear.
     - **tie, or excluded for any other reason** (`decoder_too_long`, `vocab_skip`, `candidate_error`, `clip_error`): **kept as written** and **flagged** (decision 4).
   - Text outside the spans is unchanged. TVSpeech approximations are not spans, so they are left as they are.
3. **One JSON line per clip, in manifest order.**

   | Field | Value |
   |---|---|
   | `dataset`, `clip_id` | From the manifest |
   | `duration` | The clip's length in seconds, from the manifest's `duration_s`, rounded to 3 decimals (decision 3b) |
   | `text` | The clip text after the replacements above |
   | `source_text` | `prenormalize(transcript)` before any replacement |
   | `status` | `"clear"`: every span has a winner or is a single digit. `"unclear"`: at least one tie or excluded span. `"no_numbers"`: no span at all. |
   | `unclear_spans` | Span ids kept as written, e.g. `["s1"]`; empty otherwise |
   | `spans` | One object per span: `span_id`, `format`, `span_text`, `span_start`, `span_duration` (decision 3a), `status` (`winner` / `tie` / `excluded` / `single_digit`), `reading` (`digit` / `cardinal` / null), `reading_text` (what went into `text`), `reason`, `scorer`, `delta`, `threshold`, `latin_adjacent`, `digit_leak`, `bpe_cross`, `variant_best`, `best_variant`, `best_variant_text`. A field with no meaning for that span is null, as in 0007 clarification 3. |

3a. **Span timing.** The user asked, verbatim: "Add "span_start" and "span_duration" fields in seconds with three decimal places".
   - **Source:** the span's common window **W**, the `window` field of its score records, in frames [start, end). It is converted with `align.window.frames_to_seconds` (20 ms frames).
   - **Values:** `span_start` = W start in seconds, and `span_duration` = (W end − W start) in seconds. Both are rounded to 3 decimals and are JSON numbers.
   - **What W covers.** W is the union of the digit and cardinal readings' windows. Each window runs from the end of the character before the span to the start of the character after it, so it can include short pauses around the number. W is the region the scores were computed on, and it is the same for both readings.
   - **What isn't available.** The winner's own alignment window is not stored in the run files, so getting it would need a re-run.
   - **Null** for single-digit and excluded spans, which were never aligned. A tie has a W, so its times are given.
   - These are times **in seconds**. They are not the character offsets that `span_start` means inside `scores.jsonl`.
3b. **Clip duration.** The user asked, verbatim: "Check whether the "duration" field exists. If not, add it to each record."
   - **Check.** The per-clip line drafted in this record had no duration field. The run files have none either. The clip manifest does: `duration_s`, the `Clip` field read from the audio header.
   - **Decision.** Every clip line gets `duration`, which is the manifest's `duration_s` in seconds, rounded to 3 decimals. That includes `no_numbers` clips.
4. **Flag to the user.** This is the lead's reading of "Keep, and flag it to the user". Unclear clips are marked in the file (`status` `"unclear"`, `unclear_spans`). After writing, the command also prints a short summary:
   - the clip counts by status;
   - the unclear clips (up to 20), each with its span ids and reasons;
   - the path to the file, which holds the full list.
5. **Partial runs.** A run made with `--limit` or `--clip-id` didn't cover every manifest clip. In that case only the clips the run selected can be placed, so `no_numbers` clips are written only for a run that selected every clip (summary `n_selected` equal to the manifest count). For a partial run, the file covers just the clips in the run files, and the printed summary says so.
6. **Guards, unchanged from 0007 decision 6:**
   - an `--out` inside `run_dir` is refused;
   - an existing `--out` needs `--overwrite`;
   - the file is written to a temporary file and then renamed;
   - eps and eps_dec must agree between the run's summary and manifest.

   A manifest mismatch is refused too (decision 1).
7. **Scope.**
   - Only `eval/winners.py`, its tests and the README change. Scoring, reports and datasets do not.
   - The tests for the per-span output (WIN-01..18) are rewritten or retired by qa; they are not loosened.
   - The local per-span file for TVSpeech stays as an old artifact, and a per-clip file is written beside it.

## Clarifications after qa Phase A (`qa-reviewer/phase-a-0008-winners-by-clip` @ 0dd1f75)
These are lead decisions, made on 2026-12-04, within the accepted text.
1. **Single digits with a unit or a decimal** (for example "5 บาท", "05" or "2.4"). The text uses the reading that `make_candidates` builds for the span, with its unit, exactly as a scored span's target would be written (for example "ห้าบาท").
   - The digit and cardinal readings of a single-digit span are the same, so either one is that reading.
   - If they ever differ, the span is kept as written and the clip is `unclear`, with the reason `single_digit_mismatch`.
2. **Partial runs.** "In the run files" means the clip id appears in `scores.jsonl` or `exclusions.jsonl`.
   - So a selected clip whose only item is an `approximation` is written as `no_numbers`.
   - A span that the export finds but the run files don't have is refused with ValueError, like a mismatched span text (decision 2).
3. **Single-digit span fields.**
   - `status` is `single_digit`.
   - `reading` and `reason` are null.
   - `reading_text` is the Thai reading.
   - `latin_adjacent` is the value detected for the span.
   - The score, timing and variant fields, `digit_leak` and `bpe_cross` are null.
4. **The choices pinned by qa are adopted:**
   - `unclear_spans` is in span order;
   - a tie or an excluded span has `reading` null and `reading_text` = `span_text`;
   - a tie has `reason` null, and its reason shows as "tie" in the printed summary;
   - each unclear clip takes one line in the printed summary;
   - a partial run's summary contains the word "partial".

5. **Spaces inside a span** (raised by the build). `reading_text` is the winner's spoken form exactly as the candidate builder wrote it, and that is the text the model scored. So a space inside a span is not kept: on TVSpeech, "แสนล้าน ปี" becomes "แสนล้านปี", which affects 5 spans. Spaces outside spans are unchanged.
6. **A single digit with no single reading** (the two readings differ, or `make_candidates` gives none). The span gets `status` `excluded` with reason `single_digit_mismatch`. It is kept as written, and the clip is `unclear`.
7. **Unknown selection count.** If neither `summary.json` nor `run_manifest.json` records `n_selected`, the run is treated as partial, which is the safer reading of decision 5.
8. **An extra refusal from the build is adopted.** A span id that is in the run files but not found in the manifest text is refused with ValueError. This is the counterpart of clarification 2.

## Order of work (lean, per the user's review choice)
1. The user approves this record.
2. qa-reviewer Phase A: rewrite `tests/test_eval_winners.py` for the per-clip output, keeping the rule checks that still apply, and add one `data`-marked check on the real TVSpeech run. Update the catalog (retired IDs stay listed as `retired`). → The user merges.
3. evaluation-analyst: change `eval/winners.py` and the README's winners entries. Write the real per-clip file for TVSpeech locally. → qa Phase B, short form. → The user merges.
