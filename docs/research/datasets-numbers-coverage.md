# Datasets for phone numbers, prices and times (scouting under 0003 decision 7)

- Version: v1
- Date: 2026-11-21
- Owner: data-curator (Phase 1, propose only). Nothing was downloaded, no model was run, and no inference API was called.
- Inputs: `docs/decisions/0000-gate-1-model-and-data.md`, `docs/decisions/0003-number-formats-and-coverage.md` (finding: phone 0 / 0, price 0 / 12, time 21 / 8 spans in FLEURS / TVSpeech).
- Background: `docs/research/datasets.md` v1 (branch `data-curator/dataset-proposal`). This document repeats only what is needed for the three thin formats.

## 1. Method

- Licences, gating, revisions and file sizes come from the HF API (`/api/datasets/<id>`, `/tree/main`), the dataset cards, and the BOTNOI GitHub repo.
- Counts come from **transcript text only**, using the HF dataset viewer (`datasets-server` `/filter` with `LIKE '%…%'`, `/rows`, `/size`). No audio and no full data files were fetched.
  - "exact" = a viewer `/filter` total over the whole split.
  - "dump" = the matching rows (text column only) were paged through the viewer and classified with a small regex in the scratchpad.
  - "extrapolated" = scaled from a dump or a subset and labelled `[ASSUMPTION]`.
- Patterns used:
  - price: a number word followed by บาท;
  - phone: เบอร์ followed by a digit-word run starting with ศูนย์ (Thai numbers start with 0);
  - time: a number word followed by โมง, ทุ่ม or นาฬิกา, or ตี followed by a number word.
  The regex counts are approximate. thai-number-builder's span rules (0003) decide the final counts.
- Model A's clip limit is 30 s (0000 decision 4). Project licence stance: non-commercial research, share-alike OK, skip gated or account data for now (0000 decision 3).

## 2. Headline

- **No open Thai corpus with natural (spontaneous) phone-number readings was found.**
  - The only open source of spoken phone numbers is the templated prompts in **Porjai Central**: 393 recordings of only **15 distinct numbers**.
  - The one real call-centre set, BOTNOI, removed third-party phone numbers, and none were found in its text.
  - A 2026 Thai telephony paper (arXiv 2608.24916) also states that no suitable public Thai telephony corpus exists.
- **Prices:** Porjai Central has tens of thousands of prompted cardinal prices (33,213 rows with "… บาท", exact).
- **Times:** Porjai Central has about 330 clock-time rows. LOTUSDIS, GigaSpeech2 test and BOTNOI add a few dozen natural ones each. All are mostly the colloquial โมง / ทุ่ม forms, not the นาฬิกา main pair in 0003 rule 2.

## 3. Ranked shortlist

| Rank | Dataset | Licence / access | Phone | Price | Time | Download |
|---|---|---|---|---|---|---|
| 1 | Porjai Central | CC-BY-SA-4.0, open | 393 rows, 15 distinct numbers (exact + dump) | 33,213 rows (exact) | ≈ 330 rows (dump, extrapolated) | 7.48 GB all, 0.47 GB per shard |
| 2 | BOTNOI voicebot telephony test | Non-commercial research (data card), open download | 0 numbers (redacted) | 4 rows (exact) | ≈ 20 rows (exact + read) | 0.05 GB |
| 3 | GigaSpeech2 Thai test | Apache-2.0 tag, but the card limits use to non-commercial research and says to "request permission" | 0 in the 1,000-row subset | 15 / 1,000 subset rows | ≈ 8 / 1,000 subset rows | 1.02 GB |
| 4 | LOTUSDIS test | CC-BY-SA-4.0, open | 0 (speaker codes only) | ≈ 1 distinct | ≈ 22 distinct utterances (96 rows over mics) | 1.54 GB |
| 5 | Porjai Korat | CC-BY-SA-4.0, open | not measured (viewer error) | not measured | 14 rows with โมง (exact) | 0.51 GB |

### 3.1 Porjai Thai voice dataset, Central (rank 1)

- Hub id: `CMKL/Porjai-Thai-voice-dataset-central` @ `b4fbcbb638b6942399afad9871297032e6c6eb89` (last modified 2024-09-03).
- Licence: **CC-BY-SA-4.0** (share-alike) for the data. No loading code is shipped (plain parquet), so there is no separate code licence.
  - Not gated, and no account is needed.
  - Commercial use is allowed by the licence. Share-alike applies to redistributed derivatives such as published manifests with transcripts.
- Size: 335,674 rows, single `train` split, 16 parquet shards of 0.464–0.469 GB each, **7.48 GB total** (viewer `/size` and repo tree).
  - Hours: the card says about 700 h of Central Thai `[UNVERIFIED for this HF release]`.
  - The card says some test data is held back for ML-SUPERB.
- Audio: the viewer serves MP3. The original sample rate is `[UNVERIFIED]`, so it needs resampling to 16 kHz.
- Clip lengths: the viewer features show no duration column. The prompts are single sentences, so clips are assumed well under 30 s `[ASSUMPTION]`. Confirm from the manifest.
- Transcript style: **Thai words, space-separated, read from prompts**, e.g. `ห่อ ละ ยี่สิบ สาม บาท`. The written reading is the label (silver). The normalizer must strip the word spaces.
- Phone numbers (exact count 393 for `เบอร์ ศูนย์`; dump of all 393 rows):
  - Template: `<kin term> เบอร์ <10-digit number in words> ค่ะ|ครับ`, e.g. `เด็กหญิง เบอร์ ศูนย์ หก เจ็ด สาม สี่ สอง เก้า หนึ่ง ศูนย์ หก ครับ`.
  - Only **15 distinct numbers**, with prefixes 02, 06 and 08, five each. Each number is read by about 26 speakers.
  - 5 numbers (127 rows) are fully digit-by-digit.
  - 10 numbers (266 rows) contain one grouped pair inside the number, e.g. `… หก แปดสิบ เจ็ด`, `… ศูนย์ สิบ หก`. These are mixed readings: digit-by-digit with one cardinal pair. They are useful as a hard case, but 0003 has no `mixed` label class `[DECIDE needed by research-lead]`.
  - These are read prompts. Whether speakers followed the grouped wording or read digit by digit anyway is `[UNVERIFIED]` (needs listening).
- Prices (exact count 33,213 rows with ` บาท`): mostly e-commerce templates (`<product> <unit> ละ <N> บาท`), with amounts from single digits up to `หนึ่ง แสน หนึ่ง หมื่น บาท`. Almost all are cardinal.
  - Single-digit amounts (e.g. `เก้า บาท`) do not separate the readings (0003 `single_digit`), so the usable count is lower `[ASSUMPTION: majority still multi-digit]`.
  - Some template rows say `ศูนย์ บาท`, a prompt-generation artefact.
- Times:
  - Exact: 1,236 rows contain โมง, นาฬิกา, ทุ่ม or ตี.
  - Dump: of 1,000 of those rows, 267 have a clock time (69 distinct texts). By form: โมง 156, ทุ่ม 78, ตี 22, นาฬิกา 16.
  - Extrapolated `[ASSUMPTION]`: ≈ 330 clock-time rows and ≈ 85 distinct texts in total. Examples: `เก้า โมง ครึ่ง`, `สอง ทุ่ม`, `สิบ เจ็ด นาฬิกา`.
- Dates: 543 rows contain วันที่ (exact). There is no พ.ศ. abbreviation, because years are written in words.
- Shard spread (utterance-id proxy for row order, `[ASSUMPTION: ids follow shard order]`): the phone rows are spread evenly, 15–33 per shard. One shard therefore holds about 25 phone recordings (likely most of the 15 numbers), about 2,000 price rows and about 20 time rows `[ASSUMPTION]`.

### 3.2 BOTNOI voicebot telephony speech, test (rank 2)

- Hub id: `Botnoi/voicebot-telephony-speech` @ `991fb5723430eccb7d1d4e5ca9fa62b1e2f6f35a`. Code and card: https://github.com/OHM-Songpol/Botnoi_ASR_telephony; paper arXiv 2608.24916.
- Licence:
  - The repo code is Apache-2.0, but the repo LICENSE says it covers code only.
  - Data: "released for non-commercial research use. Commercial licensing is available on request" (`data/README.md`). There is no HF licence tag.
  - **Commercial use: not allowed.** Non-commercial research matches 0000 decision 3.
  - Not gated on HF. The names-and-addresses track test split is not public: "contact the maintainers", i.e. on request.
- Size: 1,059 clips, one parquet file of **0.05 GB** (51,246,592 bytes). This is the 10 % test portion of the 77 h general telephony track, so about 7.7 h `[ASSUMPTION: the 10 % share of hours holds]`.
- Audio:
  - Real voicebot calls, segmented by VAD: **8 kHz narrowband** with codec artefacts (data card).
  - Plus prompted messaging-app recordings put through mu-law and added noise.
  - Needs upsampling to 16 kHz. Telephone audio is out of domain for model A `[ASSUMPTION]`.
  - Clips are short VAD segments, assumed < 30 s `[ASSUMPTION]`.
- Transcript style: **mixed**. Some numbers are Arabic digits (`เป็นพรุ่งนี้ตอน 1400 น`, `5000บาทครับ`, `วันที่ 10 มิถุนายน`) and some are Thai words (`สองหมื่นสามพันสี่ร้อยห้าสิบสามบาท`, `สิบเจ็ดนาฬิกา`, `สิบโมงครึ่ง`).
  - Digit rows are an ambiguous target, like FLEURS. Word rows give silver labels.
  - 18 rows contain the digit 1, a rough upper bound on the digit-bearing rows (exact).
- Content: hotel-booking voicebot.
  - Prices: 4 rows (exact).
  - Times: 2 time rows with นาฬิกา (`สิบสาม นาฬิกา`, `สิบเจ็ด นาฬิกา`) plus `1400 น`. 25 rows with โมง, of which roughly 15–20 are clock times (some are `กี่โมง`) `[ASSUMPTION from the visible rows]`.
  - Dates: 39 rows with วันที่.
  - Phone: 5 rows with เบอร์ but no numbers (`เบอร์นี้เลยครับ`). The data card says third-party phone numbers were redacted.
- Role: the only real Thai call-centre audio found. It is small but cheap, and a realistic target domain for times and prices.

### 3.3 GigaSpeech2 Thai test (rank 3, agreement-bound, so skipped for now under 0000)

- Hub id: `speechcolab/gigaspeech2-test` @ `7c5aba075443894d971173df55104b5012405b61`. Files: `th/test.tar.gz` 1.02 GB and `th/test.tsv` 1.5 MB.
- Access: the HF flag is `gated: false`, but the card says users "must request permission". Use is limited to non-commercial research and education, with indemnification. The main repo `speechcolab/gigaspeech2` is HF-gated.
  - This is treated as **agreement-bound** and skipped for now under 0000 decision 3, pending a user decision.
- Audio: 10 h, 16 kHz mono 16-bit WAV, YouTube speech. Professional transcripts in Thai words (see `datasets.md` v1 §3.5). The utterance count is `[UNVERIFIED]`.
- Evidence comes from the 1,000-row transcript subset `typhoon-ai/gigaspeech2-typhoon` @ `e442c6cdd300f8e9ebf127d146cc96517606d42a` (CC-BY-4.0, text only), using exact viewer counts:
  - บาท 15 rows (`ค่าปรับห้าร้อยบาท`, `หนึ่งหมื่นสองพันบาท`);
  - โมง 6 rows (5 clock times, e.g. `หกโมงเย็น`);
  - ทุ่ม 2 rows (`สี่ทุ่มห้าสิบแปดนาที`);
  - phone 0, although `หมายเลขเก้าแปดเก้าเก้าศูนย์สาม` (a lottery number, digit-by-digit) shows natural digit readings occur.
  - Scaled to the full test set: about 1.5 % prices and 0.7 % times `[ASSUMPTION; total unknown]`.

### 3.4 LOTUSDIS test (rank 4)

- Hub id: `nectec/LOTUSDIS` @ `45145d7ca2286498a31958b35628ab3c1969f808`. CC-BY-SA-4.0, not gated.
- Test split: 27,580 rows, 1.54 GB (viewer `/size`). 16 kHz. Each utterance is recorded on 4–5 microphones (`con123`, `lav123`, `bt3m`, `bt10m`, `jbl`), so distinct utterances number about a quarter of the rows. The longest clip seen in the dump was 3.9 s.
- Transcripts: Thai words, verbatim, spontaneous meeting speech.
- Dump of every test row matching time, price or phone words (300 rows):
  - 96 rows with a clock time = **22 distinct utterances** (`หกโมงครึ่ง`, `สองทุ่มยี่สิบ`, `ตีห้า`);
  - prices: 1 usable (`ยี่สิบบาท`);
  - phone: 0. `ศูนย์` appears only in speaker codes (`M ศูนย์สาม`). These are real digit-by-digit readings, but they are single 2-digit codes.
- Train split (10.17 GB) would scale this about 4.4 times `[ASSUMPTION]`. That is too large for what it adds.

### 3.5 Porjai Korat (rank 5)

- Hub id: `CMKL/Porjai-Thai-voice-dataset-korat` @ `f63e1a5f353c149416619d81dccfd3f651e23430`. CC-BY-SA-4.0, not gated. 40,704 rows, 0.51 GB.
- Korat dialect. Rows carry both a dialect `sentence` and a standard `thai_sentence`.
- 14 rows with ` โมง` (exact). Phone and price counts failed: the viewer index was still loading `[UNVERIFIED]`.
- The number words are dialectal (`สิ๊๊บเอ็ด`), so they need care with model A. Listed only because it is small and may share the Central templates `[ASSUMPTION]`.

## 4. Gated, account-bound or on-request (listed, not proposed now)

| Resource | Access | Relevance |
|---|---|---|
| `CMKL/Porjai-Thai-voice-dataset` @ `f229ca0b…` | HF auto-gated. Tag MIT. Files: `train.csv` 84 MB and `dev_audio00.zip` 0.57 GB | Probably the original Porjai release (dev audio). Content not checked because it is gated. |
| `speechcolab/gigaspeech2` (dev/test/train) | HF-gated, non-commercial research terms | See §3.3. The dev split (≈ 10 h) would be similar. |
| Common Voice Thai (Mozilla Data Collective) | Account plus platform terms. CC0 data | Prompts reject digits, so readings are in the prompt. Phone and price content not measured. An ungated HF re-host (`fsicoli/common_voice_17_0`, CC0) exists, but it sidesteps the account rule, so it is not proposed. |
| BOTNOI names-and-addresses test track | On request from the maintainers | Addresses may hold house numbers. Phone numbers were redacted per the card. |
| NECTEC Thai Telephone Conversational Speech Corpus (Thatphithakkul et al., O-COCOSDA 2023) | No public download or licence found `[UNVERIFIED]` | Telephone dialogue. Possibly the best natural source of times and prices. Would need contact with NECTEC. |
| `bsmu/MLC-SLM-Eval` | CC-BY-SA-4.0, but labels only (6.55 MB). The audio went to challenge participants | Includes Thai conversational speech. Audio not obtainable openly. |

## 5. Excluded

- `Appenlimited/ThaiTel-800TC`: a commercial Appen sample. It has 9 topic folders, one called "Digital time", as WAV + TextGrid, 0.18 GB, with no licence. The full corpus is paid.
- Nexdata Thai telephone and mobile samples, ELRA-S0471 and LDC2019S15: paid or commercial.
- `Paam1/ThaiScamCall` (and the copy `Aarish173/ThaiScamCall`): CC-BY-4.0, but it is **TTS audio with only scam / not-scam labels and no transcripts**, so it cannot be aligned.
- `wayu-ai/thai-contextasr-bench` (NC, TTS) and the Porjai Pattani and Khummuang subsets (NC-SA): as in `datasets.md` v1.

## 6. Comparison point: a purpose-recorded set (0000 decision 5)

A small purpose-recorded set (for example, 10 speakers × 40 prompts, covering phone numbers, times in นาฬิกา / โมง / ทุ่ม, and prices, each in both readings) would be about 0.2–0.4 GB at 16 kHz mono `[ASSUMPTION]`. It is the only route to **balanced** digit-versus-cardinal classes and to more than 15 distinct phone numbers. Its cost is recording effort and consent, not download size.

## 7. Recommendation

**Porjai Central, staged, plus the BOTNOI test set.**

- **Stage A, about 1.92 GB:**
  - Porjai Central shards 00000–00003: 4 × ≈ 0.467 GB = **1.87 GB**. Expected about 100 phone recordings (likely all 15 numbers), about 8,000 price rows and about 80 clock-time rows `[ASSUMPTION: even spread]`.
  - `Botnoi/voicebot-telephony-speech` test: **0.05 GB**, giving real call-centre times and prices, digit and word transcripts, at 8 kHz.
- **Stage B**, only if Stage A results justify it: the remaining 12 Porjai shards (+5.61 GB, **7.53 GB** total with BOTNOI). This raises time rows to about 330 and phone recordings to 393. It adds speakers, not new phone numbers.
- Not recommended now:
  - LOTUSDIS test: 1.54 GB for 22 distinct times.
  - GigaSpeech2 test: agreement-bound.
  - Porjai Korat: dialect.
- Even with Porjai, per-format phone results rest on 15 prompted numbers. The purpose-recorded option (§6) remains the main fix for phone numbers at Gate 4.

## 8. Sources

- Porjai Central: https://huggingface.co/datasets/CMKL/Porjai-Thai-voice-dataset-central ; Suwanbandit et al., Interspeech 2023, doi:10.21437/Interspeech.2023-1828
- Porjai Korat: https://huggingface.co/datasets/CMKL/Porjai-Thai-voice-dataset-korat
- BOTNOI: https://huggingface.co/datasets/Botnoi/voicebot-telephony-speech ; https://github.com/OHM-Songpol/Botnoi_ASR_telephony (README, LICENSE, data/README.md) ; https://arxiv.org/abs/2608.24916
- GigaSpeech2 test: https://huggingface.co/datasets/speechcolab/gigaspeech2-test ; subset https://huggingface.co/datasets/typhoon-ai/gigaspeech2-typhoon
- LOTUSDIS: https://huggingface.co/datasets/nectec/LOTUSDIS ; https://arxiv.org/abs/2509.18722
- NECTEC telephone corpus: https://dblp.org/rec/conf/ococosda/ThatphithakkulT23.html
- MLC-SLM-Eval: https://huggingface.co/datasets/bsmu/MLC-SLM-Eval
- Appen sample: https://huggingface.co/datasets/Appenlimited/ThaiTel-800TC
- ThaiScamCall: https://huggingface.co/datasets/Paam1/ThaiScamCall
- Viewer API: https://datasets-server.huggingface.co (`/size`, `/rows`, `/filter`)
