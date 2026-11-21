# 0003: Number formats, span rules and format coverage (clarifies 0001 §4)

- Status: **Accepted**
- Date: 2026-11-21
- Decided by: the user ("approve and merge"). Decisions 1–7 are accepted as recommended.
- Author: research-lead
- Based on: the thai-number-builder build and its dry run over both manifests (branch `thai-number-builder/numbers-build` @ 07a28f0). The dry run was read-only; no results were written.
- Points the user decided are marked **[DECIDE]**; each was accepted as recommended.

## Finding: format coverage is thin
The table below is the first dry run, before decisions 1, 5 and 6. After them (branch @ 862d973), the span counts per format (price / time / phone / date / plain) are:
- FLEURS: 6 / 21 / 0 / 112 / 316;
- TVSpeech: 12 / 8 / 0 / 73 / 640;
- TVSpeech silver labels, digit / cardinal, after exclusions: price 0 / 12, time 0 / 5, date 36 / 33, plain 23 / 354.

Use the newer counts at Gate 4.

| Format | FLEURS spans | TVSpeech spans | TVSpeech silver labels, digit / cardinal (after exclusions) |
|---|---|---|---|
| price | 0 | 12 | 0 / 12 |
| time | 21 | 8 | 0 / 5 |
| phone | **0** | **0** | — |
| date | 145 | 122 | 36 / 64 |
| plain | 289 | 625 | 23 / 323 |

Notes on the table:
- About half of the date spans are ages and durations ("N ปี"): 33 in FLEURS and 52 in TVSpeech. They are not calendar dates (see 1 below).
- **Phone numbers do not occur in either set. Prices occur only in TVSpeech, and every one is cardinal.** The requirements ask for results per format, so for phone numbers and prices the current data can only give "no data" or numbers too small to use.
- TVSpeech digit-read labels are mostly Buddhist-era years and law numbers. On TVSpeech the silver check can therefore test the method mainly on dates and plain numbers.

**Recommendation [DECIDE 7]:**
- Continue the build. The pipeline does not depend on which data it runs on.
- In parallel, send data-curator back to Phase 1, propose only: open Thai speech data rich in phone numbers, prices and times, with licences and sizes. No downloads.
- Gate 1 decision 5 ("no purpose-recorded set for now; revisit mainly for phone numbers and times") is brought back at Gate 4, with this table.

## Span rules [DECIDE 1–6]
1. **"N ปี" ages and durations.** Format is `plain` with ปี kept inside the span. `date` means calendar dates and years only: with พ.ศ., ค.ศ., ปี before the number, or a month name.
2. **Clock times.** Accept thai-number-builder's main pair:
   - cardinal: hour + นาฬิกา + minute + นาที, with the minute omitted at 00;
   - digit: every digit, with "." or ":" read as จุด, plus นาฬิกา when a unit is written.
   - โมง and the จุด form are variants.
3. **Arabic digits left in TVSpeech transcripts** (9 clips with word spans, e.g. พระราม 9). Keep them as transcribed, consistent with 0002 clarification 1. Digits are in the CTC vocabulary and the decoder can tokenize them. Flag the clip `tv_arabic_digits` and report the count.
4. **Pairs like "สามสี่" ("three or four").**
   - Two consecutive single-digit words are an approximation, not one number, only when no date cue (ปี, พ.ศ., วันที่, a month name) comes right before them.
   - Approximations are excluded and counted.
   - With a date cue, the pair is a digit-read number, so "ปีหกเจ็ด" = 67, read digit by digit.
5. **Bare 4-digit years.** The rule "1000–2999 with no comma is a date" applies only when no unit or classifier follows the number. So "1001 คน" is `plain`.
6. **Prices in other currencies.**
   - `price` also covers ดอลลาร์, ยูโร, เยน, ปอนด์, ฟรังก์ and หยวน.
   - เหรียญ counts only as "เหรียญสหรัฐ", because "3 เหรียญทอง" means medals.
   - The one FLEURS clip with ½ and ¾ stays skipped and logged under 0001 §3.6. It is not worth a rule for one clip.

## Lead clarifications after acceptance (within the accepted text)
Raised by thai-number-builder in its revision (branch @ 60936e1).
- **":" in clock times (decision 2).** The record says "." or ":" is read as จุด in the digit reading. The build read only "." and dropped ":" (08:30 → ศูนย์แปดสามศูนย์นาฬิกา). The code follows the accepted text: 08:30 → ศูนย์แปดจุดสามศูนย์นาฬิกา.
- **วันที่ N (decision 1).** A day of the month after วันที่ is a calendar date, so it stays `date`.

Raised by qa-reviewer in its Phase B review (`qa-reviewer/phase-b-numbers-build` @ 66cb8ab).
- **"Two consecutive single-digit words" (decision 4)** means consecutive ascending values (n, n+1), as built, e.g. สามสี่, ห้าหก. Treating any two adjacent digit words as an approximation would remove the digit-by-digit readings (สองศูนย์) that the project measures.
- **ที่ glued to a number word (fixes qa B1 and N3).** The word splitter returns pieces like ที่สาม. Split ที่ off, for every ที่ (วันที่, ปีที่, ครั้งที่, อยู่ที่ …). The number word then joins the following run of number words unless a space separates them:
  - วันที่สามสิบเอ็ดธันวาคม → day 31, `date`;
  - วันที่สองสาม → one digit-read `date` = 23 (decision 4, cue วันที่);
  - วันที่หนึ่งมีนาคม → day 1, a single-digit span, left out and counted;
  - ราคาอยู่ที่สี่พันเหรียญ → 4000;
  - ปีที่สี่ สิบล้าน → 4 and 10,000,000, separate, because of the space.
- **Ordinals after ปีที่ and ครั้งที่** are `plain`, not `date`. "ปี before the number" in decision 1 means ปี + number, not ปีที่ + number.
- **Known limit of the space rule.** The real clip `4OjNzVsrxBI_749664_778912` is written without a space ("พอปีที่สี่สิบล้านชุดแรก"), so the rule gives 40,000,000 where the speaker means "year four, ten million". The text alone cannot tell the two apart. The rule stays as is, and this one scored span is a known error. Its silver label (cardinal) is still right, because the transcript is the cardinal candidate either way.
- **A lone multiplier word after ที่** (ที่แสนหวาน → 100000) is left as built. All 50 such spans in the current data are real numbers. Revisit only if new data is added at Gate 4.

## Rules thai-number-builder chose that are recorded here, not changed
- **Abbreviation table:** พ.ศ., ค.ศ., กม., ชม., มม., ซม., ตร.กม., ตร.ม., กก., ดร. After a number, it also covers น.→นาฬิกา, ม.→เมตร and month abbreviations.
- **ฯ table:** กรุงเทพฯ, ฯลฯ, ทูลเกล้าฯ and โปรดเกล้าฯ. Any other ฯ is dropped.
- **`single_digit`:** also applies to readings that are identical after leading zeros (00, 05) and to decimals with a one-digit integer part.
- **Readings:** short month names count as months. Spoken elision follows speech (สองแสนแปด = 280000). โอ variants are generated only for phone numbers.

## Decisions needed
| # | Question | Recommendation |
|---|---|---|
| 1 | "N ปี" ages and durations | `plain`, with ปี in the span; `date` = calendar only |
| 2 | Clock-time main pair | As built (above) |
| 3 | Arabic digits left in TVSpeech | Keep as transcribed, flag and count |
| 4 | "สามสี่" pairs | Approximation unless a date cue precedes; excluded and counted |
| 5 | Bare 4-digit years | Only without a following unit or classifier |
| 6 | Other currencies; the ½ ¾ clip | Price includes the listed currencies; the clip stays skipped |
| 7 | Thin coverage of phone, price and time | Continue the build; data-curator scouts for more data (propose only); revisit at Gate 4 |

All seven accepted as recommended (2026-11-21).
