# 0006: Generic TSV + audio input, with `partial_gigaspeech2` as its first dataset (amends 0000 decision 3)

- Status: **Accepted** on 2026-12-03. The user's answer, verbatim: "Approve as proposed (Recommended)"
- Date: 2026-12-03
- Author: research-lead
- The user's request and answers, verbatim:
  - Request: "I just added @data/raw/partial-gigaspeech2/ and provide that should be in there. Could you update a new style of the input side?"
  - Input style: "Generic TSV + audio input (Recommended)"
  - Training overlap: "This data is different. I've modified it before. Don't worry."
  - Scope: "Build the input, no run yet (Recommended)"
  - Licence: "Record "unknown""
  - Name: "partial_gigaspeech2"
  - Plan approval: "go"
- Based on: a read-only inventory of `data/raw/partial-gigaspeech2/` and of `src/masked_asr_alignment/data/`, done on 2026-12-03.

## Evidence (read-only inventory)
- **TSV** `result-sample-part100.sorted.with_digits.tsv`:
  - 8,305 lines, UTF-8, each exactly `id<TAB>transcript`;
  - no header, no duplicate ids, no empty transcripts;
  - numbers are written as ASCII digits, the same style as FLEURS.
- **Audio** in `matched_audio/`:
  - 8,305 `<id>.wav` files, matching the TSV ids 1:1;
  - PCM_16, 16 kHz, mono, 2.00–29.98 s, 10.71 h in total;
  - none is over 30 s.
- **Ids** look like `100-<video>-<seg>`, giving 912 distinct `100-<video>` prefixes.
- **The folder holds no README, licence or Hub metadata.** It is git-ignored (`/data/`).
- **The existing `detect_spans`, run in memory:** about 4,900 non-single-digit spans with candidates, including 8 phone spans, and 0 errors. Rule gaps: "/" (5/2), digit ranges ("4-5", "955-2589") and "โควิด-19".

## Decisions
1. **Amendment to 0000 decision 3.**
   - Data that the user provides locally may be used, even when its original source is gated. Nothing is downloaded or logged in to by the team.
   - Other gated sources stay excluded unless the user provides them.
2. **Generic TSV + audio input.**
   - A folder with a TSV of `id<TAB>transcript` plus `<id>.wav` files in `audio/` or `matched_audio/` becomes a manifest. It uses the existing `Clip` schema with **no new fields** (GRP-08) and the existing `_summarize`: drop anything over 30 s, write `interim/manifests/<name>.jsonl` plus `.meta.json`.
   - Rules:
     - The transcript is kept unchanged.
     - Exactly 2 fields per line; ids unique and non-empty.
     - The ids and the WAV files must match 1:1, otherwise the build stops with an error.
     - `audio_row` is None and `audio_path` is relative to the data root.
     - `source_name` is the WAV file name, and `source_revision` is the TSV's sha256.
     - The meta records the TSV's sha256 and a sha256 per WAV.
   - Dataset name: `[a-z0-9_]+`, not "tvspeech" and not starting with "fleurs", because those names switch on dataset-specific code in `eval/`.
   - CLI: `python -m masked_asr_alignment.data.build --tsv-input <folder> --name <name> [--license …] [--split …] [--tsv …] [--audio-dir …]`.
     - The defaults are `license` "unknown (user-provided)" and `split` "test".
     - `--dataset fleurs_th_th|tvspeech|all` is unchanged, and `all` does not include TSV inputs.
3. **The first dataset is `partial_gigaspeech2`.**
   - Its licence is recorded as "unknown (user-provided)".
   - It is reported on its own, never pooled. Per the user, it carries **no training-overlap caveat**.
   - At run time it takes the written-digit span path (`detect_spans`), with no prior check, no FLEURS gate and no group CI.
4. **Scope: build the input only, with no scoring run.** No change to scoring, reports or the other datasets.

## Deferred (to decide before any scoring run)
- Span rules for "/" (house numbers such as 5/2), digit ranges ("4-5", "955-2589") and "โควิด-19". These would amend 0003.
- A source-group key, `100-<video>` (912 groups), for the group CI. This would amend 0004 §3.
- The report-format tests (`tests/test_report_format.py`), which today know only the TVSpeech and FLEURS names.

## Order of work
1. The user approves this record.
2. qa-reviewer Phase A writes the tests on `qa-reviewer/phase-a-0006-tsv-input`, and the user merges them.
3. data-curator builds `data/tsv_input.py` and the `data/build.py` CLI on `data-curator/tsv-input`, and builds the real manifest locally. A short section in `docs/research/datasets.md` and the README's Running section.
4. qa-reviewer Phase B checks the build, and the user merges.
