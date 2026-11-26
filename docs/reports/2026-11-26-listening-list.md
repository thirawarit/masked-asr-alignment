# Listening list: FLEURS digit winners, the FLEURS variant span, and the TVSpeech silver disagreements

- Status: **for the user to fill in** (0005 §1)
- Date: 2026-11-26
- Author: evaluation-analyst
- Based on: `docs/decisions/0005-gate-4-results-review.md` §1; `docs/reports/2026-11-26-fleurs-run.md` (Draft v2) §6.1 A, §6.1 G and §7; `docs/reports/2026-11-25-tvspeech-run.md` (final, v2) §4 and §6.1 B
- Runs (read-only): `20261126-fleurs-full-10b351a` and `20261126-tvspeech-full-10b351a`, both at commit 10b351a

**Listening is evidence on a small set, not a relabelling** (0005 §1). No figure in either report changes because of what is heard. The notes will be quoted verbatim in a separate "Listening check" section of the FLEURS report (items 1–13) and of the TVSpeech report (items 14–19).

## How to use this list

For each item:
1. Play the audio between the start and end times given (or the short excerpt file, which already covers that stretch with 1 s on each side).
2. Write what you heard after **Heard:**, as one of:
   - **digit**: read digit by digit, as in the "Main digit reading" line (e.g. หนึ่งเก้าหกหก for 1966);
   - **cardinal**: read as a whole number, as in the "Main cardinal reading" line (e.g. หนึ่งพันเก้าร้อยหกสิบหก);
   - **variant**: another reading. If it is one of the listed variants, name it; otherwise write what you heard in Notes;
   - **unclear**: you cannot tell.
3. Add anything else under **Notes:** (what exactly was said, hesitations, a word dropped or added, noise, or a time that seems off).

You do not need to check the scores. They are given so that each item can be traced back to the reports.

## Items

There are **19 items** covering the 20 entries named in 0005 §1 (13 + 1 + 6). The FLEURS variant span (test/14078229348975221602 s0) is also one of the 13 FLEURS digit winners, so it appears once, as item 6, and is marked as both. Listening to it once answers both questions: digit or cardinal, and whether a variant was spoken.

| # | Why listed | Dataset | Clip | Span | Span text | Time (s) | Deciding scorer | Method's pick | Heard |
|---|---|---|---|---|---|---|---|---|---|
| 1 | digit winner | FLEURS | test/3472137306956782480.wav | s0 | ปี 1966 | 5.46–8.02 | decoder | digit | |
| 2 | digit winner | FLEURS | test/14380183912220461756.wav | s1 | 1940 | 2.44–4.06 | decoder | digit | |
| 3 | digit winner | FLEURS | test/2934829104495491554.wav | s1 | 1940 | 4.86–6.36 | decoder | digit | |
| 4 | digit winner | FLEURS | test/7958544032156726211.wav | s0 | 1989 | 4.44–7.08 | decoder | digit | |
| 5 | digit winner | FLEURS | test/10238045899288506400.wav | s0 | 1920 | 1.42–3.32 | decoder | digit | |
| 6 | digit winner and variant preferred | FLEURS | test/14078229348975221602.wav | s0 | 12.00 นาฬิกา | 5.10–8.22 | decoder | digit (main pair); `cardinal_jud` beats both | |
| 7 | digit winner | FLEURS | test/11957172548473900093.wav | s0 | ปี 1940 | 7.74–12.58 | decoder | digit | |
| 8 | digit winner | FLEURS | test/16928976584164368169.wav | s0 | ปี 1940 | 9.32–12.10 | decoder | digit | |
| 9 | digit winner | FLEURS | test/18006633090076958133.wav | s0 | ปี 1976 | 0.98–2.80 | decoder | digit | |
| 10 | digit winner | FLEURS | test/11961264386618792363.wav | s0 | ปี 1963 | 2.56–4.54 | decoder | digit | |
| 11 | digit winner | FLEURS | test/14013190948028316425.wav | s0 | 403 | 3.24–4.82 | CTC | digit | |
| 12 | digit winner | FLEURS | test/4897025022696049964.wav | s0 | 403 | 2.16–3.30 | CTC | digit | |
| 13 | digit winner | FLEURS | dev/6627820026240552118.wav | s0 | ปี 1767 | 4.60–6.34 | decoder | digit | |
| 14 | combined ≠ silver | TVSpeech | NpKmGZ0nZWg_780384_806464 | s2 | เจ็ดสิบเจ็ด | 23.18–23.96 | CTC | digit (silver: cardinal) | |
| 15 | combined ≠ silver | TVSpeech | NDR985mXdBY_2189552_2219168 | s3 | เจ็ดพันสองร้อยยี่สิบสี่ | 9.50–11.74 | CTC | digit (silver: cardinal) | |
| 16 | combined ≠ silver | TVSpeech | pE1Dza6ezMU_1010912_1033376 | s1 | ปีสองพันห้าร้อยห้าสิบห้า | 4.44–5.94 | CTC | digit (silver: cardinal) | |
| 17 | combined ≠ silver | TVSpeech | pE1Dza6ezMU_1644640_1672256 | s0 | พฤษภาสองพันห้าร้อยสามสิบห้า | 7.76–10.62 | CTC | digit (silver: cardinal) | |
| 18 | combined ≠ silver | TVSpeech | pE1Dza6ezMU_1786976_1814048 | s0 | ปีสองพันห้าร้อยสามสิบเจ็ด | 18.32–20.84 | CTC | digit (silver: cardinal) | |
| 19 | combined ≠ silver | TVSpeech | pE1Dza6ezMU_1837744_1864160 | s1 | พฤษภาสองพันห้าร้อยสามสิบห้า | 9.32–11.42 | CTC | digit (silver: cardinal) | |

Items 1–13 follow the order of FLEURS report §6.1 G; items 14–19 follow TVSpeech report §6.1 B.

## How the times were derived

- **Source.** Each time is the span window W recorded in `scores.jsonl` (field `window`, frames [start, end)), multiplied by 20 ms (`constants.FRAME_SECONDS`). Times are seconds from the start of the clip's own audio: the FLEURS WAV file, or the TVSpeech clip stored in its parquet row.
- **Whose alignment.** W is not one candidate's alignment. It is the **union of the two main candidates' CTC forced-alignment windows**, digit and cardinal (`align.window.common_window`, 0001 §5.3, 0002 cl. 5). Each candidate's own window runs from one frame past the last frame of the character before the span to the first frame of the character after it. Variants are scored on the same W. For every item, all of the span's records (main digit, main cardinal and any variant) carry the same W; the helper checks this.
- **Per-candidate windows are not recorded.** `scores.jsonl` keeps only the union, so this list cannot say which candidate sets which edge. Recovering that would mean re-running the forced alignment, which this task does not do.
- **W can be wider than the spoken number.** W includes the blank frames at both edges, so it can include a pause before or after the number (item 7 is 4.84 s for "ปี 1940"). The 1 s padding in the excerpt files is there so that the number is not cut off.
- **Timing could be derived for all 19 items.**

[ASSUMPTION] Seconds are counted from the first sample of the decoded audio, at 16 kHz, with no offset. This is how the model input is built (`data.audio.load_audio`), and every clip here is 16 kHz.

## Audio files

- **FLEURS:** the WAV files under `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/`, as the manifest's `audio_path` gives them.
- **TVSpeech:** the manifest points to one parquet file, `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/raw/tvspeech/data/test-00000-of-00001.parquet`, with a row index per clip. An audio player cannot open a parquet row, so the helper also wrote a playable WAV of each whole TVSpeech clip.
- **Excerpts and helper (git-ignored).** The helper `listening_list.py` (sha256 `aaa1134f…33bf`) writes the item text below and, with `--extract`, one 16 kHz PCM WAV excerpt per item (W with 1 s each side), plus the whole-clip WAVs for TVSpeech. They are in `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/`. That folder is in evaluation-analyst's worktree, not in the main checkout, because this agent could not write to the main checkout. It is lost if the worktree is removed, but the original audio paths above stay valid. To keep the helper, copy the folder to the main checkout's `data/results/`. The script reads only the main checkout's paths, so it works from there, and it can regenerate everything with `uv run --frozen python <path>/listening_list.py --extract <dir>`. It refuses to write under `data/runs/`.

## Checks behind the selection

- The helper derives the items from `scores.jsonl` with the project's own functions (`eval.run_io.span_results_from_records`, `eval.metrics.winner`), then compares them with the lists in the reports:
  - FLEURS: main spans (not `latin_adjacent`, not `single_digit`) whose deciding scorer picks digit beyond its tie threshold. This gives exactly the 13 spans of FLEURS report §6.1 G.
  - TVSpeech: labelled main spans where the combined winner is not a tie and differs from the silver label. This gives exactly the 6 spans of TVSpeech report §6.1 B.
- The variant line for item 6 applies 0005 §3 rule 1 (`cardinal_jud` against the main cardinal, with the decoder's summed span CE and ε_dec = 0.5) and rule 2 (better than both main readings by more than ε_dec).
- Every score below equals the value in the reports, to the reports' rounding (FLEURS §6.1 A, G and §7; TVSpeech §6.1 B).

### 1. FLEURS digit winner, test/3472137306956782480.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/3472137306956782480.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/3472137306956782480.wav`.
- Span time: **5.46 s to 8.02 s** from the start of the clip (W = frames [273, 401), 128 frames × 20 ms; clip length 20.70 s).
- Excerpt 4.46 s to 9.02 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/01_test_3472137306956782480_s0_span.wav`.
- FLEURS sentence id: test/1712.
- Transcript: สุนทรพนเป็นพื้นที่เขตรักษาพันธุ์สัตว์ป่ามาตั้งแต่ปี 1966 โดยคาดว่าในปัจจุบัน พื้นที่แห่งนี้มีเสือโคร่งเบงกอลอยู่ราว ๆ 400 ตัว และมีกวางดาวอยู่ประมาณ 30,000 ตัว
- Span in the transcript: ปี 1966 (value 1966).
- Main digit reading: ปีหนึ่งเก้าหกหก
- Main cardinal reading: ปีหนึ่งพันเก้าร้อยหกสิบหก
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.518, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 0.62, cardinal 1.39; ΔDEC = digit − cardinal = -0.77 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.044, cardinal 0.063; decoder sentence CE digit 32.98, cardinal 34.29; CTC span score digit -0.079, cardinal -1.130 (Δ -1.051); CTC sentence loss digit 36.48, cardinal 168.34; silent lean +1.53.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 2. FLEURS digit winner, test/14380183912220461756.wav s1

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/14380183912220461756.wav`, s1 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/14380183912220461756.wav`.
- Span time: **2.44 s to 4.06 s** from the start of the clip (W = frames [122, 203), 81 frames × 20 ms; clip length 12.60 s).
- Excerpt 1.44 s to 5.06 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/02_test_14380183912220461756_s1_span.wav`.
- FLEURS sentence id: test/1705.
- Transcript: เมื่อวันที่ 15 สิงหาคม 1940 ฝ่ายสัมพันธมิตรเข้ารุกรานภาคใต้ของฝรั่งเศส การรุกรานครั้งนี้มีชื่อว่า "ปฏิบัติการดรากูน"
- Span in the transcript: 1940 (value 1940).
- Main digit reading: หนึ่งเก้าสี่ศูนย์
- Main cardinal reading: หนึ่งพันเก้าร้อยสี่สิบ
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.998, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 1.30, cardinal 4.18; ΔDEC = digit − cardinal = -2.87 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.081, cardinal 0.232; decoder sentence CE digit 11.08, cardinal 13.65; CTC span score digit -1.113, cardinal -2.761 (Δ -1.649); CTC sentence loss digit 156.31, cardinal 288.95; silent lean +7.68.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 3. FLEURS digit winner, test/2934829104495491554.wav s1

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/2934829104495491554.wav`, s1 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/2934829104495491554.wav`.
- Span time: **4.86 s to 6.36 s** from the start of the clip (W = frames [243, 318), 75 frames × 20 ms; clip length 14.58 s).
- Excerpt 3.86 s to 7.36 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/03_test_2934829104495491554_s1_span.wav`.
- FLEURS sentence id: test/1705.
- Transcript: เมื่อวันที่ 15 สิงหาคม 1940 ฝ่ายสัมพันธมิตรเข้ารุกรานภาคใต้ของฝรั่งเศส การรุกรานครั้งนี้มีชื่อว่า "ปฏิบัติการดรากูน"
- Span in the transcript: 1940 (value 1940).
- Main digit reading: หนึ่งเก้าสี่ศูนย์
- Main cardinal reading: หนึ่งพันเก้าร้อยสี่สิบ
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.992, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 0.81, cardinal 3.56; ΔDEC = digit − cardinal = -2.75 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.051, cardinal 0.198; decoder sentence CE digit 18.41, cardinal 23.60; CTC span score digit -0.859, cardinal -2.444 (Δ -1.585); CTC sentence loss digit 159.24, cardinal 277.82; silent lean +7.68.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 4. FLEURS digit winner, test/7958544032156726211.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/7958544032156726211.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/7958544032156726211.wav`.
- Span time: **4.44 s to 7.08 s** from the start of the clip (W = frames [222, 354), 132 frames × 20 ms; clip length 12.54 s).
- Excerpt 3.44 s to 8.08 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/04_test_7958544032156726211_s0_span.wav`.
- FLEURS sentence id: test/1986.
- Transcript: การมี “ ทีมล่องหน” ที่แท้จริง (ลาร์สัน และ ลาฟาสโต, 1989, หน้า 109) ยังเป็นองค์ประกอบเฉพาะของทีมเสมือนอีกด้วย
- Span in the transcript: 1989 (value 1989).
- Main digit reading: หนึ่งเก้าแปดเก้า
- Main cardinal reading: หนึ่งพันเก้าร้อยแปดสิบเก้า
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.823, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 5.32, cardinal 8.76; ΔDEC = digit − cardinal = -3.44 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.355, cardinal 0.381; decoder sentence CE digit 19.32, cardinal 23.08; CTC span score digit -0.228, cardinal -1.212 (Δ -0.984); CTC sentence loss digit 76.70, cardinal 204.22; silent lean -2.82.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 5. FLEURS digit winner, test/10238045899288506400.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/10238045899288506400.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/10238045899288506400.wav`.
- Span time: **1.42 s to 3.32 s** from the start of the clip (W = frames [71, 166), 95 frames × 20 ms; clip length 8.88 s).
- Excerpt 0.42 s to 4.32 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/05_test_10238045899288506400_s0_span.wav`.
- FLEURS sentence id: test/1988.
- Transcript: ในทศวรรษที่ 1920 พลเมืองและประเทศส่วนใหญ่ต้องการความสงบและการเป็นเอกเทศ
- Span in the transcript: 1920 (value 1920).
- Main digit reading: หนึ่งเก้าสองศูนย์
- Main cardinal reading: หนึ่งพันเก้าร้อยยี่สิบ
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.992, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 0.64, cardinal 9.85; ΔDEC = digit − cardinal = -9.21 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.040, cardinal 0.547; decoder sentence CE digit 5.52, cardinal 14.65; CTC span score digit -0.654, cardinal -2.093 (Δ -1.439); CTC sentence loss digit 64.78, cardinal 198.20; silent lean +3.03.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 6. FLEURS digit winner + variant preferred, test/14078229348975221602.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G); also the 1 FLEURS main time span where the deciding scorer prefers a variant to both main readings (FLEURS report §6.1 A and §7; 0005 §1).
- Dataset, clip, span: fleurs_th_th, `test/14078229348975221602.wav`, s0 (format time).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/14078229348975221602.wav`.
- Span time: **5.10 s to 8.22 s** from the start of the clip (W = frames [255, 411), 156 frames × 20 ms; clip length 12.24 s).
- Excerpt 4.10 s to 9.22 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/06_test_14078229348975221602_s0_span.wav`.
- FLEURS sentence id: test/1854.
- Transcript: มีการนำยานพาหนะดังกล่าวออกจากที่เกิดเหตุในเวลาประมาณ 12.00 น. เวลามาตรฐานกรีนิช ในวันเดียวกันนั้น
- Span in the transcript: 12.00 นาฬิกา (value 12.00). The transcript writes "12.00 น."; the span text is the scored, normalised form. Two variants are listed below, and the question for this item is which of the four readings was spoken.
- Main digit reading: หนึ่งสองจุดศูนย์ศูนย์นาฬิกา
- Main cardinal reading: สิบสองนาฬิกา
- Variant `cardinal_mong`: สิบสองโมง
- Variant `cardinal_jud`: สิบสองจุดศูนย์ศูนย์นาฬิกา
- Deciding scorer: **decoder** (leak p 0.980, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 10.22, cardinal 10.98; ΔDEC = digit − cardinal = -0.76 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.365, cardinal 0.915; decoder sentence CE digit 23.55, cardinal 22.85; CTC span score digit -0.630, cardinal -0.244 (Δ +0.386); CTC sentence loss digit 115.57, cardinal 57.10; silent lean +23.36.
- Variant `cardinal_mong` under the deciding scorer: decoder summed span CE 11.01 vs main cardinal 10.98 (main − variant -0.03; ε_dec = 0.5). Better than both main readings by more than the tie threshold: **no**.
- Variant `cardinal_jud` under the deciding scorer: decoder summed span CE 2.00 vs main cardinal 10.98 (main − variant +8.98; ε_dec = 0.5). Better than both main readings by more than the tie threshold: **yes**.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 7. FLEURS digit winner, test/11957172548473900093.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/11957172548473900093.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/11957172548473900093.wav`.
- Span time: **7.74 s to 12.58 s** from the start of the clip (W = frames [387, 629), 242 frames × 20 ms; clip length 17.04 s).
- Excerpt 6.74 s to 13.58 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/07_test_11957172548473900093_s0_span.wav`.
- FLEURS sentence id: test/1749.
- Transcript: ที่นี่ถูกปกครองโดยชาวฝรั่งเศสจาก "เขตวีชี" ซึ่งเป็นชาวฝรั่งเศสที่สร้างสันติภาพกับชาวเยอรมันในปี 1940 และทำงานร่วมกับผู้รุกรานแทนที่จะต่อสู้กับพวกเขา
- Span in the transcript: ปี 1940 (value 1940).
- Main digit reading: ปีหนึ่งเก้าสี่ศูนย์
- Main cardinal reading: ปีหนึ่งพันเก้าร้อยสี่สิบ
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.863, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 1.06, cardinal 2.48; ΔDEC = digit − cardinal = -1.42 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.059, cardinal 0.124; decoder sentence CE digit 16.84, cardinal 19.06; CTC span score digit -0.102, cardinal -0.597 (Δ -0.495); CTC sentence loss digit 37.89, cardinal 157.43; silent lean +0.74.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 8. FLEURS digit winner, test/16928976584164368169.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/16928976584164368169.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/16928976584164368169.wav`.
- Span time: **9.32 s to 12.10 s** from the start of the clip (W = frames [466, 605), 139 frames × 20 ms; clip length 16.80 s).
- Excerpt 8.32 s to 13.10 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/08_test_16928976584164368169_s0_span.wav`.
- FLEURS sentence id: test/1749.
- Transcript: ที่นี่ถูกปกครองโดยชาวฝรั่งเศสจาก "เขตวีชี" ซึ่งเป็นชาวฝรั่งเศสที่สร้างสันติภาพกับชาวเยอรมันในปี 1940 และทำงานร่วมกับผู้รุกรานแทนที่จะต่อสู้กับพวกเขา
- Span in the transcript: ปี 1940 (value 1940).
- Main digit reading: ปีหนึ่งเก้าสี่ศูนย์
- Main cardinal reading: ปีหนึ่งพันเก้าร้อยสี่สิบ
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.880, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 0.53, cardinal 1.71; ΔDEC = digit − cardinal = -1.17 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.030, cardinal 0.085; decoder sentence CE digit 7.75, cardinal 9.49; CTC span score digit -0.206, cardinal -1.040 (Δ -0.834); CTC sentence loss digit 38.12, cardinal 153.86; silent lean +0.74.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 9. FLEURS digit winner, test/18006633090076958133.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/18006633090076958133.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/18006633090076958133.wav`.
- Span time: **0.98 s to 2.80 s** from the start of the clip (W = frames [49, 140), 91 frames × 20 ms; clip length 11.04 s).
- Excerpt 0.00 s to 3.80 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/09_test_18006633090076958133_s0_span.wav`.
- FLEURS sentence id: test/1928.
- Transcript: ในปี 1976 สามสิบเปอร์เซ็นต์ของมาชูปิกชูได้รับการฟื้นฟูซ่อมแซม และการบูรณะยังคงดำเนินอยู่จนถึงวันนี้
- Span in the transcript: ปี 1976 (value 1976).
- Main digit reading: ปีหนึ่งเก้าเจ็ดหก
- Main cardinal reading: ปีหนึ่งพันเก้าร้อยเจ็ดสิบหก
- Variants: none.
- Deciding scorer: **decoder** (leak p 1.000, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 0.59, cardinal 2.07; ΔDEC = digit − cardinal = -1.49 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.037, cardinal 0.086; decoder sentence CE digit 14.49, cardinal 18.29; CTC span score digit -1.243, cardinal -3.069 (Δ -1.825); CTC sentence loss digit 197.66, cardinal 361.10; silent lean +3.70.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 10. FLEURS digit winner, test/11961264386618792363.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/11961264386618792363.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/11961264386618792363.wav`.
- Span time: **2.56 s to 4.54 s** from the start of the clip (W = frames [128, 227), 99 frames × 20 ms; clip length 11.16 s).
- Excerpt 1.56 s to 5.54 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/10_test_11961264386618792363_s0_span.wav`.
- FLEURS sentence id: test/1721.
- Transcript: หลังจากการสร้างเขื่อนในปี 1963 ช่วยยับยั้งไม่ให้เกิดน้ำท่วมตามฤดูกาลที่ทำให้ตะกอนกระจายไปทั่วแม่น้ำ
- Span in the transcript: ปี 1963 (value 1963).
- Main digit reading: ปีหนึ่งเก้าหกสาม
- Main cardinal reading: ปีหนึ่งพันเก้าร้อยหกสิบสาม
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.995, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 0.48, cardinal 1.87; ΔDEC = digit − cardinal = -1.39 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.034, cardinal 0.085; decoder sentence CE digit 8.61, cardinal 11.34; CTC span score digit -0.584, cardinal -2.004 (Δ -1.420); CTC sentence loss digit 73.49, cardinal 212.92; silent lean +2.58.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 11. FLEURS digit winner, test/14013190948028316425.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/14013190948028316425.wav`, s0 (format plain).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/14013190948028316425.wav`.
- Span time: **3.24 s to 4.82 s** from the start of the clip (W = frames [162, 241), 79 frames × 20 ms; clip length 10.38 s).
- Excerpt 2.24 s to 5.82 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/11_test_14013190948028316425_s0_span.wav`.
- FLEURS sentence id: test/1805.
- Transcript: รถโดยสาร Scotturb สาย 403 ซึ่งเดินทางไป Sintra เป็นประจำ จอดที่ Cabo da Roca
- Span in the transcript: 403 (value 403).
- Main digit reading: สี่ศูนย์สาม
- Main cardinal reading: สี่ร้อยสาม
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.098, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.063, cardinal -0.537; Δ = cardinal − digit = -0.474 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 157.88, cardinal 195.63; decoder summed span CE digit 1.04, cardinal 7.50 (ΔDEC -6.46); decoder sentence CE digit 27.91, cardinal 34.34.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 12. FLEURS digit winner, test/4897025022696049964.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `test/4897025022696049964.wav`, s0 (format plain).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/test/4897025022696049964.wav`.
- Span time: **2.16 s to 3.30 s** from the start of the clip (W = frames [108, 165), 57 frames × 20 ms; clip length 8.88 s).
- Excerpt 1.16 s to 4.30 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/12_test_4897025022696049964_s0_span.wav`.
- FLEURS sentence id: test/1805.
- Transcript: รถโดยสาร Scotturb สาย 403 ซึ่งเดินทางไป Sintra เป็นประจำ จอดที่ Cabo da Roca
- Span in the transcript: 403 (value 403).
- Main digit reading: สี่ศูนย์สาม
- Main cardinal reading: สี่ร้อยสาม
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.172, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.126, cardinal -0.752; Δ = cardinal − digit = -0.626 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 172.18, cardinal 208.30; decoder summed span CE digit 1.33, cardinal 6.93 (ΔDEC -5.60); decoder sentence CE digit 26.27, cardinal 32.01.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 13. FLEURS digit winner, dev/6627820026240552118.wav s0

- Why listed: digit winner in the main rate (FLEURS report §6.1 G).
- Dataset, clip, span: fleurs_th_th, `dev/6627820026240552118.wav`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/interim/fleurs_th_th/dev/6627820026240552118.wav`.
- Span time: **4.60 s to 6.34 s** from the start of the clip (W = frames [230, 317), 87 frames × 20 ms; clip length 10.50 s).
- Excerpt 3.60 s to 7.34 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/13_dev_6627820026240552118_s0_span.wav`.
- FLEURS sentence id: dev/1593.
- Transcript: ในที่สุดล้อเหล็กก็มาแทนที่ล้อไม้ และในปี 1767 ก็มีการใช้รางเหล็กล้วนเป็นครั้งแรก
- Span in the transcript: ปี 1767 (value 1767).
- Main digit reading: ปีหนึ่งเจ็ดหกเจ็ด
- Main cardinal reading: ปีหนึ่งพันเจ็ดร้อยหกสิบเจ็ด
- Variants: none.
- Deciding scorer: **decoder** (leak p 0.974, at or above 0.5). Measure: summed span CE, nats, lower is better: digit 0.53, cardinal 3.91; ΔDEC = digit − cardinal = -3.38 (ε_dec = 0.5): **digit**.
- Other measures (not deciding): decoder mean CE per token digit 0.033, cardinal 0.156; decoder sentence CE digit 3.58, cardinal 7.25; CTC span score digit -0.570, cardinal -2.181 (Δ -1.612); CTC sentence loss digit 47.07, cardinal 185.49; silent lean -3.96.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 14. TVSpeech, NpKmGZ0nZWg_780384_806464 s2

- Why listed: the combined scorer picks digit and the silver label is cardinal (TVSpeech report §4 and §6.1 B).
- Dataset, clip, span: tvspeech, `NpKmGZ0nZWg_780384_806464`, s2 (format plain).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/raw/tvspeech/data/test-00000-of-00001.parquet`, row 274 (the clip is embedded in the parquet file).
- Playable copy of the whole clip: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/14_NpKmGZ0nZWg_780384_806464_s2_clip.wav`.
- Span time: **23.18 s to 23.96 s** from the start of the clip (W = frames [1159, 1198), 39 frames × 20 ms; clip length 26.08 s).
- Excerpt 22.18 s to 24.96 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/14_NpKmGZ0nZWg_780384_806464_s2_span.wav`.
- Transcript: ตอนเนี้ยจากทางด้านตอนบนเนี่ยเราในคลองรังสิตประยูรศักดิ์ ไปชนประตูน้ำจุฬาลงกรณ์ ไปถึงรังสิตประยูรศักดิ์ คลองเจ็ดนะครับ แนวพวกนี้จะมีความสูงอยู่ที่ระดับสามจุดเก้าห้าเมตร ม.รทก. นะครับ แล้วก็ต่อเนื่องจนถึงเขตของในกรุงเทพฯ ชั้นในของกรุงเทพมหานครทั้งฝั่งตะวันออกและฝั่งตะวันตกเนี่ย มีความยาวของแนว king dyke ยาวทั้งหมดเจ็ดสิบเจ็ดกิโลเมตร
- Span in the transcript: เจ็ดสิบเจ็ด (value 77).
- Silver label (the TVSpeech transcript's reading): **cardinal**.
- Main digit reading: เจ็ดเจ็ด
- Main cardinal reading: เจ็ดสิบเจ็ด
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.253, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.223, cardinal -0.255; Δ = cardinal − digit = -0.032 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 194.66, cardinal 194.45; decoder summed span CE digit 8.97, cardinal 0.00 (ΔDEC +8.97); decoder sentence CE digit 39.92, cardinal 30.95.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 15. TVSpeech, NDR985mXdBY_2189552_2219168 s3

- Why listed: the combined scorer picks digit and the silver label is cardinal (TVSpeech report §4 and §6.1 B).
- Dataset, clip, span: tvspeech, `NDR985mXdBY_2189552_2219168`, s3 (format plain).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/raw/tvspeech/data/test-00000-of-00001.parquet`, row 393 (the clip is embedded in the parquet file).
- Playable copy of the whole clip: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/15_NDR985mXdBY_2189552_2219168_s3_clip.wav`.
- Span time: **9.50 s to 11.74 s** from the start of the clip (W = frames [475, 587), 112 frames × 20 ms; clip length 29.62 s).
- Excerpt 8.50 s to 12.74 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/15_NDR985mXdBY_2189552_2219168_s3_span.wav`.
- Transcript: แล้วศาลจำนวนมากก็ไม่ได้ถาม พูดตรงตรงแล้วมันมีตัวเลขเจ็ดพันแปดร้อยคนได้ไง เจ็ดพันแปดร้อยคนนะครับ แล้วขอโทษนะ โทษที เจ็ดพันสองร้อยยี่สิบสี่คน แล้วผมถามจริงเถอะ เจ็ดพันสองร้อยยี่สิบสี่คนแปลว่ามีแค่ปีละเจ็ดพันคน สองร้อยคนใช่มั้ย ไม่ใช่ บางทีก็โดน สิบวัน ยี่สิบวัน เดือนนึง ก็แปลว่าเข้าออกเข้าออกเนี่ย หลายหมื่นคนนะครับ เราไม่ทราบตัวเลขที่แท้จริงด้วยซ้ำไป เพราะไม่มีตัวเลขจากกรมราชทัณฑ์ว่า ตัวเลขของคนที่แต่ละปีที่โดนขังแทนค่าปรับเนี่ยมีกี่หมื่นคน มหาศาลครับ เพราะเจ็ดพันสองร้อยคนคือ
- Span in the transcript: เจ็ดพันสองร้อยยี่สิบสี่ (value 7224). The number occurs twice in this clip. s3 is the **second** occurrence (…ยี่สิบสี่คนแปลว่ามีแค่ปีละ…). The first, s2, is at 6.56–7.82 s and is not on this list.
- Silver label (the TVSpeech transcript's reading): **cardinal**.
- Main digit reading: เจ็ดสองสองสี่
- Main cardinal reading: เจ็ดพันสองร้อยยี่สิบสี่
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.279, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.313, cardinal -0.377; Δ = cardinal − digit = -0.064 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 308.78, cardinal 318.46; decoder summed span CE digit 21.71, cardinal 0.12 (ΔDEC +21.59); decoder sentence CE digit 62.52, cardinal 39.28.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 16. TVSpeech, pE1Dza6ezMU_1010912_1033376 s1

- Why listed: the combined scorer picks digit and the silver label is cardinal (TVSpeech report §4 and §6.1 B).
- Dataset, clip, span: tvspeech, `pE1Dza6ezMU_1010912_1033376`, s1 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/raw/tvspeech/data/test-00000-of-00001.parquet`, row 461 (the clip is embedded in the parquet file).
- Playable copy of the whole clip: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/16_pE1Dza6ezMU_1010912_1033376_s1_clip.wav`.
- Span time: **4.44 s to 5.94 s** from the start of the clip (W = frames [222, 297), 75 frames × 20 ms; clip length 22.46 s).
- Excerpt 3.44 s to 6.94 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/16_pE1Dza6ezMU_1010912_1033376_s1_span.wav`.
- Transcript: ผมเองเนี่ยนะครับ เคย เคยพูดคำหนึ่งไว้เมื่อในปีสองพันห้าร้อยห้าสิบห้าว่า เราพลัดหลงเข้าไปดงละคร ทุกอย่างมันคือการแสดงทั้งสิ้นนะ นะครับ ไม่ว่าซีกนายกฯ ทักษิณ ซีกพลเอกประยุทธ์ ซีกสาม ป. ทุกอย่างก็เพื่อการละครทั้งสิ้น แต่เราไม่รู้เราพลัดหลงไป
- Span in the transcript: ปีสองพันห้าร้อยห้าสิบห้า (value 2555).
- Silver label (the TVSpeech transcript's reading): **cardinal**.
- Main digit reading: ปีสองห้าห้าห้า
- Main cardinal reading: ปีสองพันห้าร้อยห้าสิบห้า
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.404, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.400, cardinal -0.596; Δ = cardinal − digit = -0.197 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 42.49, cardinal 56.54; decoder summed span CE digit 11.75, cardinal 0.03 (ΔDEC +11.72); decoder sentence CE digit 29.25, cardinal 15.06.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 17. TVSpeech, pE1Dza6ezMU_1644640_1672256 s0

- Why listed: the combined scorer picks digit and the silver label is cardinal (TVSpeech report §4 and §6.1 B).
- Dataset, clip, span: tvspeech, `pE1Dza6ezMU_1644640_1672256`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/raw/tvspeech/data/test-00000-of-00001.parquet`, row 474 (the clip is embedded in the parquet file).
- Playable copy of the whole clip: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/17_pE1Dza6ezMU_1644640_1672256_s0_clip.wav`.
- Span time: **7.76 s to 10.62 s** from the start of the clip (W = frames [388, 531), 143 frames × 20 ms; clip length 27.62 s).
- Excerpt 6.76 s to 11.62 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/17_pE1Dza6ezMU_1644640_1672256_s0_span.wav`.
- Transcript: และก็นำพาไปสู่จุดเปลี่ยนแปลง หลังจากนั้นเนี่ยนะครับ หลังจากเหตุการณ์พฤษภาสองพันห้าร้อยสามสิบห้า ซึ่งเป็นความเป็นจุดเสี่ยงมาก เพราะว่าใครก็รู้ว่า โอกาสจะถูกปราบปรามเนี่ยเกินเก้าสิบเก้าเปอร์เซ็นต์ ไม่ถึงหนึ่งเปอร์เซ็นต์ที่จะไม่ถูกปราบ เพราะว่าเมื่อฆ่าที่ราชดำเนินได้
- Span in the transcript: พฤษภาสองพันห้าร้อยสามสิบห้า (value 2535).
- Silver label (the TVSpeech transcript's reading): **cardinal**.
- Main digit reading: พฤษภาสองห้าสามห้า
- Main cardinal reading: พฤษภาสองพันห้าร้อยสามสิบห้า
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.110, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.228, cardinal -0.280; Δ = cardinal − digit = -0.052 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 52.03, cardinal 58.80; decoder summed span CE digit 18.71, cardinal 2.55 (ΔDEC +16.16); decoder sentence CE digit 33.09, cardinal 16.99.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 18. TVSpeech, pE1Dza6ezMU_1786976_1814048 s0

- Why listed: the combined scorer picks digit and the silver label is cardinal (TVSpeech report §4 and §6.1 B).
- Dataset, clip, span: tvspeech, `pE1Dza6ezMU_1786976_1814048`, s0 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/raw/tvspeech/data/test-00000-of-00001.parquet`, row 476 (the clip is embedded in the parquet file).
- Playable copy of the whole clip: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/18_pE1Dza6ezMU_1786976_1814048_s0_clip.wav`.
- Span time: **18.32 s to 20.84 s** from the start of the clip (W = frames [916, 1042), 126 frames × 20 ms; clip length 27.07 s).
- Excerpt 17.32 s to 21.84 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/18_pE1Dza6ezMU_1786976_1814048_s0_span.wav`.
- Transcript: ที่เราคิดว่ายาก เช่น แก้ไขรัฐธรรมนูญที่มาของนายกรัฐมนตรี ประธานรัฐสภามาจากประธานสภาผู้แทนราษฎร ใช้เวลาไม่ถึงครึ่งวันอะ คือหลังจากพลเอกสุจินดาลาออก รัฐธรรมนูญก็แก้ภายในพริบตา จนกระทั่งปีสองพันห้าร้อยสามสิบเจ็ด ผม อุสมาน ลูกหยีเนี่ย ธีรวัฒน์ บุญอยู่ ไปทำงานเป็นพนักงานดอกหญ้า สำนักงานใหญ่กันแล้ว
- Span in the transcript: ปีสองพันห้าร้อยสามสิบเจ็ด (value 2537).
- Silver label (the TVSpeech transcript's reading): **cardinal**.
- Main digit reading: ปีสองห้าสามเจ็ด
- Main cardinal reading: ปีสองพันห้าร้อยสามสิบเจ็ด
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.284, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.257, cardinal -0.400; Δ = cardinal − digit = -0.143 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 97.99, cardinal 113.03; decoder summed span CE digit 21.99, cardinal 3.13 (ΔDEC +18.86); decoder sentence CE digit 44.89, cardinal 26.24.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

### 19. TVSpeech, pE1Dza6ezMU_1837744_1864160 s1

- Why listed: the combined scorer picks digit and the silver label is cardinal (TVSpeech report §4 and §6.1 B).
- Dataset, clip, span: tvspeech, `pE1Dza6ezMU_1837744_1864160`, s1 (format date).
- Audio: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/data/raw/tvspeech/data/test-00000-of-00001.parquet`, row 478 (the clip is embedded in the parquet file).
- Playable copy of the whole clip: `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/19_pE1Dza6ezMU_1837744_1864160_s1_clip.wav`.
- Span time: **9.32 s to 11.42 s** from the start of the clip (W = frames [466, 571), 105 frames × 20 ms; clip length 26.42 s).
- Excerpt 8.32 s to 12.42 s (W with 1.0 s each side): `/Users/thirawarit/Projects/ClaudeNewWorld/masked-asr-alignment/.claude/worktrees/agent-ab9c1cb4ebbafaa8f/data/results/listening-list/audio/19_pE1Dza6ezMU_1837744_1864160_s1_span.wav`.
- Transcript: แต่ว่ามันเป็นจุดสตาร์ตนะครับ มาสำเร็จเอาตอนรัฐธรรมนูญสี่ศูนย์ แต่โดยการจุดประกายอันเป็นผลพวงจากเหตุการณ์พฤษภาสองพันห้าร้อยสามสิบห้า แล้ววันนั้นชี้ให้เห็นว่าประชาชนนี่กำหนดทุกอย่างได้จริงจริง นะครับ ไม่ว่าจัดการกับเรื่องแม่ทัพนายกอง นะครับ หรือว่าจัดการจนกระทั่งได้รัฐธรรมนูญ อาจจะใช้ระยะเวลาก็ตาม
- Span in the transcript: พฤษภาสองพันห้าร้อยสามสิบห้า (value 2535).
- Silver label (the TVSpeech transcript's reading): **cardinal**.
- Main digit reading: พฤษภาสองห้าสามห้า
- Main cardinal reading: พฤษภาสองพันห้าร้อยสามสิบห้า
- Variants: none.
- Deciding scorer: **CTC** (leak p 0.210, below 0.5). Span score, mean log-prob per frame over W, higher is better: digit -0.356, cardinal -0.404; Δ = cardinal − digit = -0.049 (ε = 0.02): **digit**.
- Other measures (not deciding): CTC sentence loss digit 59.36, cardinal 63.26; decoder summed span CE digit 20.82, cardinal 2.31 (ΔDEC +18.51); decoder sentence CE digit 31.44, cardinal 12.88.

**Heard:** ______ (digit / cardinal / variant / unclear)

**Notes:** ______

## Limitations

- **The scores do not say which reading was spoken.** FLEURS results are reported without ground truth. The TVSpeech silver label is the transcript's reading, which favours the transcript (TVSpeech report §8), so a TVSpeech item may turn out to match the scorer rather than the label.
- **Small set.** 19 spans, picked because the method's output is surprising there. What is heard on them cannot be generalised to all spans.
- **Variant listening covers one span.** Only item 6 has a variant preferred by the deciding scorer. The two `latin_adjacent` 06.30 spans where the decoder span CE also prefers a variant (FLEURS report §7) are outside 0005 §1 and are not listed.
- **No speaker information.** FLEURS publishes no speaker id, so several FLEURS items from one sentence (2 and 3; 7 and 8; 11 and 12) may or may not be the same speaker (0004 §3).
- **Times come from the union window W**, not from each candidate's own alignment (see "How the times were derived").
- **The excerpt files and helper sit in a git-ignored worktree folder** and are lost if the worktree is removed (see "Audio files").

## Provenance

- FLEURS run
  - Run id: 20261126-fleurs-full-10b351a
  - Commit: 10b351abee7eee3e0fc2e2276fe7f3284a9bca56
  - Settings: eps 0.02, eps_dec 0.5, leak threshold 0.5, resamples 1000, seed 20261121 (from `run_manifest.json`; no resampling is used in this list)
  - `scores.jsonl` sha256 `6527f21b…f989`, the same as in the FLEURS report
  - Manifest `data/interim/manifests/fleurs_th_th.jsonl`, sha256 `bd40b837…b9d3`
- TVSpeech run
  - Run id: 20261126-tvspeech-full-10b351a
  - Commit: 10b351abee7eee3e0fc2e2276fe7f3284a9bca56
  - Settings: eps 0.02, eps_dec 0.5, leak threshold 0.5, resamples 1000, seed 20261121 (from `run_manifest.json`; no resampling is used in this list)
  - `scores.jsonl` sha256 `28412ff1…175b`, the same as in both reports
  - Manifest `data/interim/manifests/tvspeech.jsonl`, sha256 `49fedfd8…28cd`
- Models (from the run manifests): `typhoon-ai/typhoon-whisper-medium` @ `945a87c3…c2`, `typhoon-ai/typhoon-whisper-medium-ctc` @ `da0a5a69…6c`
- Code used by the helper, read-only: `eval.run_io`, `eval.metrics`, `data.tvspeech`, `constants`, at this branch's base 68dcbe4
- Spec: 0001 as amended by 0002–0005
- Prior check: gap 0.00 points, verdict no flag (TVSpeech run at 10b351a, as in the FLEURS report §5). This list does not re-run it.
- No audio was re-scored. No setting, constant or code was changed. Nothing under `data/runs/` was written. Nothing was downloaded.

## Dropped clips

The list uses only scored clips. The runs' dropped clips (0001 decision 4, > 30 s) are:
- FLEURS (13): test/15562179679913201884.wav, test/3780780496767811701.wav, test/6450064256384594724.wav, test/396815045725419819.wav, test/7978334306492306763.wav, test/9935708754390703183.wav, test/14585874738151142636.wav, test/7401286830660594704.wav, test/15703408259483600465.wav, test/15993691600439987424.wav, dev/6290422799207530169.wav, dev/11014863724103936460.wav, dev/7895131638469338603.wav.
- TVSpeech: none.

## Caveats

- TVSpeech and FLEURS results are never pooled.
- FLEURS results are reported without ground truth.
- Sentence-id grouping does not cover shared speakers or articles.
- Whether the model was trained on FLEURS is not stated.
- TVSpeech (typhoon-ai/TVSpeech) is licensed CC-BY; the licence version is not stated.
- Decoder-alone silver accuracy is an upper bound, because training overlap with TVSpeech cannot be ruled out.
- FLEURS (google/fleurs) is licensed CC-BY-4.0.
