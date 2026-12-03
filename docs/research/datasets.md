# Dataset proposal: Thai speech with spoken numbers

- Version: v2
- Date: 2026-11-20 (v1); 2026-11-26 (v2)
- Owner: data-curator (Phase 1, propose only; nothing downloaded, no code written)
- Status: v1 was decided at Gate 1 (`docs/decisions/0000-gate-1-model-and-data.md`). v2 adds §9, the Stage A plan for Porjai Central (0005 §2). The plan awaits a **separate** download approval from the user.
- Changes:
  - v2 (2026-11-26): new §9 "Stage A plan (0005 §2)". It corrects two points from the earlier scouting (`docs/research/datasets-numbers-coverage.md` v1): the viewer counts cover 11 of 16 shards, and the Porjai number prompts were produced by an automatic converter (§9.1). Sections 1–8 are unchanged except for a pointer in §3.3.

## 1. What the project needs from data

The method (see `user_files/requirements.md`) aligns each clip twice, once with a
digit-by-digit reading of a number span (e.g. "สองศูนย์") and once with a cardinal
reading (e.g. "ยี่สิบ"), and compares the masked, length-normalised loss over the span.
So the data must provide:

1. Clips that contain multi-digit numbers. Single digits ("4") read the same either
   way, so they cannot separate the readings.
2. A spread of formats: prices, times, phone numbers, dates/years, plain quantities.
3. For evaluation, a known reading for at least a subset of spans.

The way a corpus writes numbers decides how it can be used:

| Transcript style | Example | What it means for us |
|---|---|---|
| Arabic digits (`1940`) | FLEURS | Reading unknown. This is the real target case: build both candidates and let the method decide. Needs human labels to score. |
| Thai digits (`๑๙๔๐`) | none found among the candidates | Same as Arabic digits. |
| Thai words, verbatim (`สี่ศูนย์`, `สองพันห้าร้อยสิบหก`) | TVSpeech, LOTUSDIS, GigaSpeech2 dev/test, Porjai, Common Voice | Transcript already shows the spoken reading. It gives a free (silver) label: convert the words to a digit string, build the other reading as the competing candidate, and check the method picks the transcript's reading. |

Read-speech corpora with word prompts (Porjai, Common Voice) fix the reading through the
prompt. Spontaneous or verbatim corpora (TVSpeech, LOTUSDIS, GigaSpeech2 dev/test) show
how people choose readings naturally.

## 2. How the facts were checked

- Licenses, sizes and features come from the Hugging Face dataset cards, the HF API, the
  HF datasets-server `/size` endpoint, the GitHub READMEs and releases, and the Mozilla Data Collective listing.
- Number content was estimated by reading transcript text (no audio) through the HF
  dataset viewer API (`/rows`, `/filter`). Counts marked "sample" come from 40-100 rows
  and are rough. Counts marked "exact" come from a viewer `/filter` query over the whole split.
- Anything not confirmed from a primary page is marked `[UNVERIFIED]`.

## 3. Recommended datasets

### Tier 1 (recommend approving first)

#### 3.1 FLEURS Thai (`google/fleurs`, config `th_th`)

- URL: https://huggingface.co/datasets/google/fleurs
- License: CC-BY-4.0. Not gated. No NC or SA terms.
- Clips: 4,062 (train 2,602 / validation 439 / test 1,021).
- Size on disk (parquet, includes audio): 3.06 GB total. Train 1.95 GB, validation 0.33 GB,
  test 0.78 GB.
- Hours: about 10-12 h for Thai `[UNVERIFIED]` (FLEURS targets about 12 h per language).
- Audio: 16 kHz (card feature `sampling_rate: 16000`), mono `[UNVERIFIED]`.
- Transcript style: Arabic digits in both `raw_transcription` and `transcription` (the
  normalised field keeps digits). The spoken reading is not shown.
- Clips with Arabic digits (exact, viewer filter): train 624 / 2,602 (24 %), test
  220 / 1,021 (22 %), validation not obtained (viewer index was still loading).
  Each FLEURS sentence is read by one or more speakers, so the number of distinct number
  strings is lower than the clip count.
- Digit-run lengths in a 100-row test sample: 1 digit 13, 2 digits 57, 3 digits 15,
  4 digits 42, 5 or more 11. Also 7 with thousands commas and 12 with `.`/`:`.
- Format coverage (sample):
  - Dates and years: many (`15 สิงหาคม 1940`, `พ.ศ. 2533`, `ทศวรรษที่ 1920`). Four-digit years are
    truly ambiguous in Thai ("หนึ่งเก้าสี่ศูนย์" vs "หนึ่งพันเก้าร้อยสี่สิบ"), which suits this study.
  - Plain quantities and measures: many (`120 กม.`, `35 มม.`, `30,000 ตัว`).
  - Prices: few (`5 และ 100 ดอลลาร์แคนาดา`).
  - Times: rare. Phone numbers: none seen.
- Role: the main "ambiguous" set, where the reading is unknown. Needs a human-labelled
  subset to score (see section 6).

#### 3.2 TVSpeech (`typhoon-ai/TVSpeech`)

- URL: https://huggingface.co/datasets/typhoon-ai/TVSpeech
- License: the card says "Creative Commons Attribution (CC-BY)" with no version, and the
  repo metadata has no license tag `[UNVERIFIED version]`. Not gated.
- Clips: 570, test split only. Hours: 3.75. Size on disk: 0.43 GB (parquet).
- Audio: 16 kHz. Long clips (average 280 characters). From CC-BY YouTube media, covering
  finance, technology and vlogs.
- Transcript style: Thai words, manual verbatim transcription. The reading is shown.
  Both readings occur naturally, e.g. "รัฐธรรมนูญสี่ศูนย์" (digit-by-digit for 2540) vs
  "ปีสองพันห้าร้อยสิบหก" (cardinal year), "สามสิบเปอร์เซ็นต์", "หกแสนล้าน", "สิบสี่ตุลา".
- Clips with numbers: about 22 % in a 40-row sample (9/40 with clear number context) `[UNVERIFIED for full split]`.
- Format coverage: years and dates, percentages, money amounts, counts. Times and phone numbers
  not seen.
- Role: natural-speech evaluation with free labels for both readings.

#### 3.3 Porjai Thai voice dataset, Central (`CMKL/Porjai-Thai-voice-dataset-central`)

- URL: https://huggingface.co/datasets/CMKL/Porjai-Thai-voice-dataset-central
- License: **CC-BY-SA-4.0 (share-alike)**. Not gated. The Porjai *Pattani* subset is
  CC-BY-NC-SA-4.0 and is not proposed.
- Clips: 335,674 (train split only; the card says test sets are held back for ML-SUPERB).
- Hours: the card says about 700 h for Central Thai `[UNVERIFIED for the HF release]`.
- Size on disk: 7.48 GB download (16 parquet shards, about 0.47 GB each). Shards can be
  downloaded one at a time.
- Audio: the viewer serves MP3. Original encoding and sample rate are `[UNVERIFIED]`.
- Transcript style: Thai words, space-separated (`ห่อ ละ ยี่สิบ สี่ บาท`). Read speech
  from word prompts, so the reading is the one in the transcript.
- Clips with numbers: 15-20 % in a 100-row sample, mostly prices in an e-commerce
  pattern (`กระป๋อง ละ เก้า บาท`, `กิโล ละ หนึ่ง พัน สาม ร้อย บาท`,
  `ห่อ ละ หนึ่ง แสน หนึ่ง หมื่น บาท`). This suggests tens of thousands of price clips
  overall `[UNVERIFIED; extrapolated from one sample]`.
- Format coverage: prices strong. Phone numbers, times and dates `[UNVERIFIED]`.
- Role: large silver-labelled set, mostly cardinal prices. Expect class imbalance (almost
  all cardinal).
- See §9 (v2) for the Stage A plan, with exact files, measured span counts and corrections.

### Tier 2 (useful, needs extra approval or is heavier)

#### 3.4 LOTUSDIS (`nectec/LOTUSDIS`)

- URL: https://huggingface.co/datasets/nectec/LOTUSDIS ; paper arXiv:2509.18722
- License: **CC-BY-SA-4.0 (share-alike)**. Not gated.
- Clips: 160,915 segments (train 120,245 / validation 13,090 / test 27,580).
- Hours: 114 h of spontaneous meeting dialogue. Whether that counts unique speech or audio summed over the 9 recording devices is `[UNVERIFIED]`.
- Size on disk: 13.18 GB download (test split alone about 1.6 GB).
- Audio: 16 kHz. Far-field, 9 devices at 0.12-10 m, so the same speech appears on several
  microphones.
- Transcript style: Thai words, verbatim. Shows the reading.
- Clips with numbers: 8/100 in a test sample. These include real digit-by-digit readings
  (speaker codes "M ศูนย์สาม", "F ศูนย์แปด") and times ("หกโมงครึ่ง", "เจ็ดโมง").
- Role: spontaneous digit-by-digit and time examples. Suggest only the test split, or the
  close-talk microphone channel `[UNVERIFIED which mic id is close-talk]`.

#### 3.5 GigaSpeech2 Thai dev/test (`speechcolab/gigaspeech2`)

- URL: https://huggingface.co/datasets/speechcolab/gigaspeech2
- License: **gated**. The HF tag says Apache-2.0, but the gate terms say SpeechColab does
  not own the audio copyright and give access for **non-commercial research or education
  only**. Treat as NC. The user must accept the terms with their own HF account.
- Size and hours: dev 10.0 h (0.97 GB tar.gz), test 10.0 h (1.02 GB tar.gz). The train set
  (about 10,262 h refined) is out of scope.
- Audio: 16 kHz mono WAV.
- Transcript style: dev/test are transcribed by professional annotators. The
  `typhoon-ai/gigaspeech2-typhoon` subset (1,000 test transcripts, metadata only) shows
  verbatim Thai words that reveal the reading: "ลาดพร้าวหนึ่งร้อยหนึ่ง",
  "ค่าปรับห้าร้อยบาท", "หกโมงเย็น", "สี่ตุลาคม". For train, the README says Arabic numerals were
  machine-mapped to words, so train transcripts do **not** show the spoken reading.
- Clips with numbers: about 6 % with clear number context in a 100-row sample of the Typhoon subset.
- Format coverage: prices, times, dates, addresses (house/soi numbers). Phone numbers not seen.

#### 3.6 Common Voice Thai, Scripted Speech 24.0 (Mozilla Data Collective)

- URL: https://datacollective.mozillafoundation.org/datasets/cmj8u3pvx00r9nxxb1yo5z53z
  (HF `mozilla-foundation/common_voice_*` repos are empty stubs since Oct 2025).
- License: CC0-1.0. Access needs a Mozilla Data Collective account and acceptance of the platform terms
  (no re-hosting or re-sharing, no attempts to identify speakers). Not NC.
- Clips: 366,401. Hours: 426.79 total, 173.22 validated. 7,982 speakers.
- Size on disk: 8.35 GB (listed for v23.0; v24.0 size `[UNVERIFIED]`).
- Audio: MP3. Sample rate `[UNVERIFIED]` (CV MP3s are usually 48 kHz).
- Transcript style: Thai words only. Confirmed from the Common Voice Thai sentence
  validator (`server/src/core/sentences/validation/languages/th.ts`), which rejects any
  sentence matching `[0-9๐-๙]`. The reading is fixed by the prompt.
- Clips with numbers: `[UNVERIFIED]`, not measured.
- Format coverage: `[UNVERIFIED]`. Sentences are general text, so phone numbers are unlikely.

### Tier 3 (not recommended now)

| Dataset | License | Size | Why not now |
|---|---|---|---|
| Thai Elderly Speech (VISAI/Data Wow), GitHub release v1.0.0 | **CC-BY-SA-4.0** | 19,200 files, 17 h 11 m, about 5.07 GB (3-part zip) | Healthcare and smart-home sentences. Number content and number style `[UNVERIFIED]`. The SEACrowd HF loader needs `trust_remote_code`, which is not allowed, so it would need the GitHub zip. |
| Gowajee corpus v0.9.3 (`ekapolc/gowajee_corpus`) | Repo is MIT. A separate data license is `[UNVERIFIED]` | 20,308 utterances, 17 h 11 m, 16 kHz/16-bit mono, Google Drive | Smart-home commands may include times and temperatures `[UNVERIFIED]`. Number style `[UNVERIFIED]`. |
| Thai Dialect Isan (`typhoon-ai/thai-dialect-isan-dataset`) | Conflict: tag Apache-2.0, card text CC-BY-4.0 `[UNVERIFIED]` | 10,487 clips, 8.84 GB | Isan dialect (number words differ in pronunciation). Finance domain may have prices. Number style `[UNVERIFIED]`. |
| YODAS Thai `th000` (`espnet/yodas`) | CC-BY-3.0 | 497 h | Captions are user-uploaded and not necessarily human. The HF loader is a Python script (`yodas.py`), so `trust_remote_code` is not allowed. Raw shards would be needed. |
| Thai Food Ordering (`KittipatPaisanpudinun/Thai-Food-Ordering-Dataset`) | CC-BY-4.0 | 5,000 clips, about 13 h, 6.37 GB, 48 kHz stereo WAV | Arabic digits, but only single digits in a 100-row sample (141/141 digit runs had length 1). Cannot separate the readings. Could serve as a control set. |
| `wayu-ai/thai-aligner-bench` | Apache-2.0 | 1,572 TTS clips, 24 kHz FLAC | Synthetic speech. Useful later for checking aligner boundary accuracy (frame-exact ground truth), not for reading choice. Number content `[UNVERIFIED]`. |
| `mekpro/stt_thai_normalized` | CC-BY-4.0 | 495 FLEURS-test + 570 TVSpeech clips | References were re-checked against audio, and 55 FLEURS groups pair digits with the spoken words (`[1976,หนึ่งเก้าเจ็ดหก]`). That is useful as ready-made FLEURS labels. **Availability unstable:** the card loaded on 2026-11-20, but later API calls the same day returned 401. Use the source datasets instead, and treat this only as a cross-check if it comes back. |

Excluded outright: `wayu-ai/thai-contextasr-bench` (**CC-BY-NC-4.0**, entity-focused, mostly TTS),
`SpeechDataAI/thai-conversational-speech` (commercial, audio not hosted),
`dubbing-ai/vaja-thai` (gated, license "other", TTS), and the Porjai Pattani subset (**NC-SA**).

Text-only resources for `thai-number-builder` (not audio, listed for hand-off only):
`narawongsa/thai-number-verbalization` (CC-BY-4.0, 14,001 numbers with Thai words and
BAHTTEXT) and `typhoon-ai/khammoon-data` (mixed **NC/SA** per row).

## 4. Format coverage summary

| Dataset | Prices | Times | Phone numbers | Dates/years | Plain numbers | Reading shown in transcript |
|---|---|---|---|---|---|---|
| FLEURS th | low | rare | none seen | high | high | no (Arabic digits) |
| TVSpeech | medium | none seen | none seen | medium | medium | yes (words) |
| Porjai Central | high | `[UNVERIFIED]` | `[UNVERIFIED]` | `[UNVERIFIED]` | medium | yes (words, prompted) |
| LOTUSDIS | `[UNVERIFIED]` | medium | codes only | `[UNVERIFIED]` | low | yes (words) |
| GigaSpeech2 dev/test | medium | medium | none seen | medium | medium | yes (words) |
| Common Voice th | `[UNVERIFIED]` | `[UNVERIFIED]` | unlikely | `[UNVERIFIED]` | `[UNVERIFIED]` | yes (words, prompted) |

**Gap: phone numbers.** None of the open corpora sampled has real phone-number
readings. That is the format where digit-by-digit should dominate, so it is the most
important control. It needs a purpose-built set (section 6c).

## 5. Proposed download budget (for Gate 1)

| Option | Contents | Approx. size |
|---|---|---|
| Minimal | FLEURS th test+validation, TVSpeech | 1.5 GB |
| Recommended | FLEURS th (all splits), TVSpeech, Porjai Central 2 of 16 shards (about 42k clips), LOTUSDIS test | 6 GB |
| Extended | Recommended, plus GigaSpeech2 th test (gated, NC), plus Common Voice th 24.0 (MDC account) | 15.5 GB |

The share-alike terms of Porjai and LOTUSDIS (CC-BY-SA-4.0) apply to any redistributed derived
data (e.g. published manifests with transcripts). They do not restrict internal research use.

## 6. Labelled evaluation subset: needed, and how to build it

Yes, a small labelled subset is needed. Without it, the win rate cannot be scored on the
Arabic-digit data, which is the real use case.

a. **Silver labels, free, from word transcripts** (TVSpeech, LOTUSDIS, GigaSpeech2 dev/test,
   Porjai, CV). The label is the reading written in the transcript. `thai-number-builder`
   maps the span to its digit string and builds the other reading. Spot-check about 10 %
   by listening. Read-speech prompts may differ from what was actually said.

b. **Gold labels for FLEURS** (Arabic digits). Sample 200-300 number spans stratified by
   format (year, date, quantity/measure, decimal, money, other). Two native-speaker
   annotators listen and label each span `digit_by_digit | cardinal | mixed | other`
   (e.g. "ปีสองห้าสามสาม" vs "สองพันห้าร้อยสามสิบสาม"), with character offsets of the span.
   Report Cohen's kappa and adjudicate disagreements. Store the labels as a separate JSONL
   keyed by clip id. If `mekpro/stt_thai_normalized` becomes available again, it can pre-fill
   about 55 FLEURS-test groups.

c. **Purpose-recorded set for phone numbers and times** (fills the gap in section 4). For
   example, 10 or more speakers × about 40 short carrier sentences covering phone numbers
   (`ศูนย์แปดหนึ่ง…`), times (`สิบสี่นาฬิกา` / `บ่ายสองโมง`), prices, dates and house
   numbers. Each number should be recorded in **both** readings in separate takes, with prompts written
   in Thai words so the prompt is the label. Use 16 kHz mono WAV, written speaker consent,
   and an explicit license (e.g. CC-BY-4.0). This also gives balanced classes, which the
   open corpora (almost all cardinal) do not.

## 7. Open questions for research-lead

1. Which download option (Minimal / Recommended / Extended) and size cap does the user
   approve? Is share-alike (Porjai, LOTUSDIS) acceptable?
2. Will the user accept the GigaSpeech2 gate (NC research terms) and create a Mozilla Data
   Collective account for Common Voice, or should both be skipped?
3. The user offered to prepare a test dataset. Can it follow section 6c (phone numbers and
   times, both readings, word prompts, consent and license)? Who records, and how many speakers?
4. Who annotates the FLEURS gold subset (section 6b), and is 200-300 spans enough?
5. Which model sample rate should resampling target? FLEURS, TVSpeech, LOTUSDIS and
   GigaSpeech2 are already 16 kHz. Porjai and CV are MP3 at unconfirmed rates.
   `[DEPENDS ON UNAPPROVED: model choice from asr-model-scout]`

## 8. Sources

- FLEURS card and size: https://huggingface.co/datasets/google/fleurs ,
  https://datasets-server.huggingface.co/size?dataset=google/fleurs&config=th_th
- TVSpeech: https://huggingface.co/datasets/typhoon-ai/TVSpeech ; arXiv:2601.13044
- Porjai Central: https://huggingface.co/datasets/CMKL/Porjai-Thai-voice-dataset-central ;
  Suwanbandit et al., Interspeech 2023
- LOTUSDIS: https://huggingface.co/datasets/nectec/LOTUSDIS ; https://arxiv.org/abs/2509.18722
- GigaSpeech2: https://huggingface.co/datasets/speechcolab/gigaspeech2 ;
  https://github.com/SpeechColab/GigaSpeech2 ;
  https://huggingface.co/datasets/typhoon-ai/gigaspeech2-typhoon
- Common Voice Thai: https://datacollective.mozillafoundation.org/datasets/cmj8u3pvx00r9nxxb1yo5z53z ;
  https://github.com/common-voice/common-voice/blob/main/server/src/core/sentences/validation/languages/th.ts
- Thai Elderly Speech: https://github.com/VISAI-DATAWOW/Thai-Elderly-Speech-dataset/releases/tag/v1.0.0
- Gowajee: https://github.com/ekapolc/gowajee_corpus
- Isan: https://huggingface.co/datasets/typhoon-ai/thai-dialect-isan-dataset
- YODAS: https://huggingface.co/datasets/espnet/yodas
- Thai Food Ordering: https://huggingface.co/datasets/KittipatPaisanpudinun/Thai-Food-Ordering-Dataset
- Thai Aligner Bench: https://huggingface.co/datasets/wayu-ai/thai-aligner-bench
- STT Thai Normalized: https://huggingface.co/datasets/mekpro/stt_thai_normalized
- Thai ContextASR Bench: https://huggingface.co/datasets/wayu-ai/thai-contextasr-bench

## 9. Stage A plan (0005 §2), 2026-11-26

- Scope: research only, under 0005 §2. **Nothing was downloaded.** No audio and no shard bytes were fetched. The sources were Hub API metadata (`/api/datasets/<id>`, `/tree/<rev>?expand=true`), the two dataset cards, a metadata-only `hf download --dry-run`, the BOTNOI GitHub README, the Porjai paper (Interspeech 2023), and the dataset viewer's text columns (`/filter`, `/rows`). Audio URLs in viewer responses were discarded unopened.
- Inputs: 0000 (decision 3: non-commercial research, share-alike acceptable, nothing gated or account-bound), 0003 (span rules), 0005 §2, and the earlier scouting in `docs/research/datasets-numbers-coverage.md` v1.
- The download needs a **separate** approval from the user (0005 §2). The ทุ่ม/ตี span rules are decided only if the data is approved, and would amend 0003.

### 9.1 Headline and corrections to the earlier scouting

- **Stage A = Porjai Central shards 00000–00003 plus the BOTNOI test file: 1,918,127,220 bytes (1.92 GB; 1.79 GiB).** Without BOTNOI it is 1,866,880,309 bytes (1.87 GB). Both dry runs match the Hub listing (§9.2).
- What Stage A gives, measured from the prompt text of the Stage A rows (§9.4):
  - **phone:** 131 recordings of only **16 distinct numbers**. 43 recordings (6 numbers) are written digit by digit, and 88 (10 numbers) contain a two-digit group written as a cardinal.
  - **price:** 12,241 rows with บาท. About **9,400 multi-digit cardinal amounts** separate the readings, but they cover only **71 distinct amounts**. All are cardinal.
  - **time:** 122 clock-time rows. Only about **16 spans** can separate the readings: hour ≥ 10 with โมง or นาฬิกา, or minutes ≥ 10. The other 106 are single-digit hours (2 โมง, 2 ทุ่ม, ตี 4), where the digit and cardinal readings are the same words.
- **Correction 1: the earlier "exact" counts cover 11 of 16 shards.** The viewer's search index is partial (`"partial": true`). It covers rows 0–230,778, which is 230,779 of 335,674 rows (68.75 %). That equals 11 shards of about 20,980 rows, and 12 shards would pass the viewer's 5 GB index limit. So "393 phone rows" and "33,213 price rows" in `datasets-numbers-coverage.md` describe shards 00000–00010 only. Scaled to all 16 shards: about 572 phone rows and about 48,900 price rows `[ASSUMPTION: even spread, as measured over shards 0–10]`. Whether shards 11–15 add new phone numbers is unknown, because they cannot be searched without downloading.
- **Correction 2: the number words in the prompts were produced by an automatic converter.** The paper says (§2.1.1): "numbers, special signs, and times were converted to text beforehand to ensure consistency". The prompt wording is therefore a converter's choice, not a speaker's. This explains the grouped phone numbers and some ill-formed numbers (§9.6, Q5).
- **Confirmed: the spread across shards is even.** It was an `[ASSUMPTION]` in the earlier scouting. Per-shard counts over shards 0–10 (estimated row ranges of 20,980 rows):

| Pattern (prompt text) | Shards 0–10 | Per shard (min–max) | Shards 0–3 |
|---|---|---|---|
| `เบอร์ ศูนย์` (phone after เบอร์) | 393 | 30–42 | 128 |
| `บาท` | 33,591 | 2,983–3,122 | 12,241 |
| a time word (`โมง`, `นาฬิกา`, `ทุ่ม`, `ตี `) | 2,269 | 186–222 | 846 |
| `วันที่` | 543 | 42–57 | 187 |
| `พุทธศักราช` or `ปี สอง พัน` | 238 | 15–30 | 79 |

- **Why shards 00000–00003:** any 4 shards give about the same yield. These 4 lie inside the viewer index, so their counts are measured rather than extrapolated.
- **Hours:** the paper gives the train split as 683.9 h, 335,674 utterances and 5,422 speakers. The utterance count equals the Hub row count, so the Hub release is the paper's train split. Stage A is therefore about 171 h and about 83,900 clips, with a mean clip length of 7.3 s `[ASSUMPTION: equal hours and rows per shard]`.

### 9.2 Files, sizes and pinned revisions

Hub listing at the pinned revisions (`/tree/<rev>?expand=true`). The sha256 is the Hub LFS oid. `masked_asr_alignment.data.provenance.verify_file` checks it after download.

**Porjai Central:** `CMKL/Porjai-Thai-voice-dataset-central` @ `b4fbcbb638b6942399afad9871297032e6c6eb89` (last modified 2024-09-03; unchanged since the earlier scouting).

| File | Bytes | sha256 (LFS oid) |
|---|---|---|
| `data/train-00000-of-00016.parquet` | 466,913,671 | `2c9ff464656e59110115e8dbc60bed249f21e16f4921424b5b02cd80642daefd` |
| `data/train-00001-of-00016.parquet` | 464,066,224 | `af99b3bff3731189d96571a2a7deadafab586c6d35bf897511e642afeff26555` |
| `data/train-00002-of-00016.parquet` | 468,667,092 | `52d0417d91fb114aa6035814f8e2492814f0fd274a519cc07fd1ca70d33f1cf8` |
| `data/train-00003-of-00016.parquet` | 467,231,153 | `fb3d2802beb1a37415cef4296c549d8d425097a5edba6bb6fc931a8b1f411b59` |
| `README.md` | 2,169 | (not LFS) |
| **Porjai subtotal** | **1,866,880,309** | |

**BOTNOI (optional, see §9.3 and §9.8):** `Botnoi/voicebot-telephony-speech` @ `991fb5723430eccb7d1d4e5ca9fa62b1e2f6f35a` (last modified 2026-05-11).

| File | Bytes | sha256 (LFS oid) |
|---|---|---|
| `data/test-00000-of-00001.parquet` | 51,246,592 | `840f5b35ede2bf819219154ad1421af0d291a6a50aa8fd3f9ec4a31fa180a00f` |
| `README.md` | 319 | (not LFS) |
| **BOTNOI subtotal** | **51,246,911** | |

**Stage A total: 1,918,127,220 bytes (1.92 GB).** This matches the 1.92 GB estimate, so it is within the 10 % margin of 0000.

Dry runs (metadata only; they wrote only lock files into an empty scratch folder):
```
hf download CMKL/Porjai-Thai-voice-dataset-central --repo-type dataset \
  --revision b4fbcbb638b6942399afad9871297032e6c6eb89 \
  --include "data/train-00000-of-00016.parquet" --include "data/train-00001-of-00016.parquet" \
  --include "data/train-00002-of-00016.parquet" --include "data/train-00003-of-00016.parquet" \
  --include "README.md" --local-dir <empty dir> --dry-run
  -> Will download 5 files (out of 5) totalling 1.9G
hf download Botnoi/voicebot-telephony-speech --repo-type dataset \
  --revision 991fb5723430eccb7d1d4e5ca9fa62b1e2f6f35a \
  --include "data/test-00000-of-00001.parquet" --include "README.md" --local-dir <empty dir> --dry-run
  -> Will download 2 files (out of 2) totalling 51.2M
```
- Target folders, after approval: `data/raw/porjai_central/` and `data/raw/botnoi_telephony/` in the **main checkout** (0000).
- Stage B, unchanged and not proposed now: shards 00004–00015, +5.61 GB.
- No loading script exists in either repo (plain parquet), so `trust_remote_code` never arises. Both files are parquet, not pickle.

### 9.3 Licence, access and attribution

**Porjai Central**
- Licence: **CC-BY-SA-4.0.** The card's YAML says `license: cc-by-sa-4.0`, and the card text says "The Thai-dialect Corpus is licensed under CC-BY-SA 4.0." It is share-alike and has no NC term.
- Access: `gated: false`, `private: false`. No account or agreement is needed (Hub API).
  - The parent repo `CMKL/Porjai-Thai-voice-dataset` is auto-gated with an MIT tag. It is not used.
  - The Pattani and Khummuang subsets are NC-SA and are not used.
- Share-alike is acceptable (0000 decision 3).
  - Internal research use is not restricted.
  - If we ever share data derived from it (manifests with transcripts, cut or resampled audio), that data must be released under CC-BY-SA-4.0 with attribution.
  - Published figures and reports are not the dataset `[ASSUMPTION; not legal advice]`.
- Attribution text for reports and for the manifest meta:
  > Porjai Thai voice dataset, Central Thai subset (`CMKL/Porjai-Thai-voice-dataset-central` @ b4fbcbb), CMKL University and Chulalongkorn University, licensed CC-BY-SA-4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Collected through Wang Data Market. Subset (shards 00000–00003) used; audio resampled to 16 kHz.
  >
  > Cite: A. Suwanbandit, B. Naowarat, O. Sangpetch, E. Chuangsuwanich, "Thai Dialect Corpus and Transfer-based Curriculum Learning Investigation for Dialect Automatic Speech Recognition", Proc. Interspeech 2023, pp. 4069–4073, doi:10.21437/Interspeech.2023-1828.

**BOTNOI voicebot telephony speech, test**
- Licence: **no named licence.**
  - The data terms in the GitHub `data/README.md` say: "The dataset is released for non-commercial research use."
  - Commercial licensing is available on request.
  - The repo's Apache-2.0 LICENSE covers code only.
  - The HF card has no licence tag and no prose (319 bytes of YAML).
- **Non-commercial.** It fits 0000 decision 3 (non-commercial research), but it is the only NC item in Stage A.
- Access: `gated: false`, and the test split is a public HF download. The names-and-addresses test track is on request only and is not proposed.
- Attribution: the repo asks users to cite `@techreport{boonpramuk2026botnoi, …}` (arXiv 2608.24916; `CITATION.cff` in the repo).
- **Still listed, as an optional item; the recommendation is to drop it for now (§9.8, decision 2):**
  - It is the only real (unprompted) call-centre speech found.
  - It is **8 kHz narrowband** telephony audio (data card). The viewer serves it as WAV. It would be reported separately and never pooled.
  - Measured on all 1,059 transcripts (viewer `/rows`, text only):
    - 21 time rows, of which about 12 separate the readings: 8 written in words, all cardinal (`สิบเอ็ดโมง`, `สิบสามนาฬิกา`, `สิบเจ็ดนาฬิกา`), and 4 in Arabic digits with an unknown reading (`10 โมง`, `11 โมง` twice, `1400 น`);
    - 3 price rows (`5000บาท`, and 2 in words);
    - 39 `วันที่` rows;
    - **0 phone numbers** (the 5 `เบอร์` rows have no number; redacted per the card);
    - 48 rows with Arabic digits.

### 9.4 Expected spans in Stage A (phone, price, time)

Method:
- The counts come from the prompt text of the Stage A rows only (viewer `/filter`, `"__hf_index_id"` in [0, 83,919), dumped and classified with a small script).
- `[ASSUMPTION]` Shard boundaries are taken as equal rows per shard. The exact rows per shard are known only after download, from parquet metadata, so counts at the edge of shard 00003 may move by a few rows.
- A span "separates the readings" when its digit and cardinal readings are different words, i.e. not `single_digit` (0002 cl. 4).
- The final counts come from thai-number-builder's rules after the decisions in §9.6.

| Format | Rows with the pattern | Spans that separate the readings (estimate) | Distinct prompts | Silver label in the transcript |
|---|---|---|---|---|
| phone | 131 (128 after เบอร์ + 3 bare 10-digit runs) | 43 if only all-digit prompts count; 131 if the grouped prompts are kept (§9.6 Q2) | 16 numbers | 43 `digit`; 88 grouped (no current label class) |
| price | 12,241 rows with บาท | **9,401** multi-digit cardinal amounts. Left out: 1,931 single-digit amounts, 431 `ศูนย์ บาท`, 29 ill-formed (converter artefacts), 449 with no parseable number before บาท | 9,699 texts, but only **71 distinct amounts** | all cardinal |
| time | 846 rows with a time word; **122 clock times** (โมง 71, ทุ่ม 38, ตี 8, นาฬิกา 5) | **≈ 16**: hour ≥ 10 with โมง 9, with นาฬิกา 3; minutes ≥ 10: 4 | 54 clock-time texts (โมง 29, ทุ่ม 18, ตี 5, นาฬิกา 2) | all cardinal |

Notes:
- **Phone.** All 15 numbers from the earlier scouting occur in shards 0–3, plus a 16th (`ศูนย์ แปด หก หนึ่ง สอง สาม เจ็ด สี่ ห้า เก้า`, 3 rows, no เบอร์). Template: `<person word> เบอร์ <number> ครับ|ค่ะ`, with 3–13 recordings of each number in Stage A. The `โทร` rows (542) are โทรศัพท์/โทรทัศน์ words with no phone numbers. The other `เบอร์` rows are mostly `เบอร์รี่` (berry).
  - **The effective sample is 16 numbers, not 131 clips.** Each number is read by many speakers.
- **Price.**
  - The e-commerce template `<product> <unit> ละ <amount> บาท` dominates.
  - Amount lengths among the 9,401: 2 digits 4,542; 3 digits 685; 4 digits 1,282; 5 digits 1,340; 6 digits 1,267; 7 digits 241; 8 or more digits 44.
  - The most frequent amounts appear about 220–250 times each (e.g. 30, 24, 20000, 110000, 1000000). The mean is about 130 per amount, so the effective sample is about 71 numbers.
  - A few news sentences have converter artefacts (`สอง หนึ่งร้อย บาท`, `สาม หกร้อย บาท`). These are among the 29 ill-formed rows.
- **Time.**
  - The prompts are mostly short templates (`จะ พบ กับ ท่าน เวลา สอง ทุ่ม`, `ฉัน คิด ว่า สิบเอ็ด โมง`) plus a few book sentences (`เวลา สิบ เจ็ด นาฬิกา`, `หก โมง ห้า สิบห้า นาที`).
  - The ทุ่ม and ตี hours are all 1–5. 2 of the 38 ทุ่ม rows were not cleanly parsed by the script and are counted as single-digit.
  - `นาฬิกา` mostly means "watch/clock" (`นาฬิกาข้อมือ`), so only 5 rows are clock times.
- **Dates (for context, not asked):** 187 `วันที่` rows and 79 year rows (`ปี สอง พัน ห้า ร้อย สี่ สิบ เก้า`). All are cardinal. No digit-read year was seen.
- **All 16 shards (Stage A plus Stage B), extrapolated `[ASSUMPTION]`:** about 4× the Stage A counts. Phone would reach about 572 rows, but the number of distinct numbers is unknown beyond the 16.

### 9.5 Manifests: how the read prompts map, and the data-module changes needed

Mapping to `Clip` (`src/masked_asr_alignment/data/clips.py`). The manifest stays at `interim/manifests/<dataset>.jsonl` plus `.meta.json`, one record per kept clip, and clips over 30 s are dropped (0001 decision 4).

| `Clip` field | Porjai Central (`porjai_central`) | BOTNOI (`botnoi_telephony`) |
|---|---|---|
| `clip_id` | `utterance` (e.g. `thai-central_001784`). Uniqueness is `[UNVERIFIED]`; the build fails on a duplicate, as for TVSpeech | no id column. `audio.path` if present `[UNVERIFIED]`, else `botnoi_test_<row:05d>` |
| `dataset`, `split` | `porjai_central`, `train` (the Hub split; the paper's train split) | `botnoi_telephony`, `test` |
| `transcript` | `sentence` **unchanged, with its word spaces** | `sentence` unchanged (mixed Arabic digits and Thai words) |
| `duration_s`, `sample_rate`, `n_samples` | from decoding the embedded audio. The viewer serves MP3, and the original codec and rate are `[UNVERIFIED]`. The viewer serves BOTNOI as WAV, so Porjai's source is probably not WAV `[ASSUMPTION]` | from the embedded WAV header. The card says 8 kHz |
| `audio_path`, `audio_row` | shard parquet path relative to the data root, and the row index in that shard (as for TVSpeech) | parquet path and row index |
| `license` | `CC-BY-SA-4.0` | `non-commercial research (BOTNOI data/README.md); no named licence` |
| `source_revision` | `b4fbcbb638b6942399afad9871297032e6c6eb89` | `991fb5723430eccb7d1d4e5ca9fa62b1e2f6f35a` |
| `source_name` | `audio.path` from the parquet struct, if present `[UNVERIFIED]` | same |
| speaker | **not available.** The Hub release has only `audio`, `sentence` and `utterance`, although the paper's metadata had speaker ids | not available |

How the read prompts map:
- The prompt **is** the transcript. The silver label is the reading the prompt wrote, as for TVSpeech (0003). It is a *prompt* label, not a verbatim one (risk R3).
- The grouping key for CIs is the prompt text. 335,674 clips share 56,702 unique transcripts (paper, Table 2), so clips reading the same prompt are not independent. This is the Porjai counterpart of FLEURS's sentence-id grouping.

Data-module changes needed (list only; no code written in Phase 1). All are in `src/masked_asr_alignment/data/` unless marked:
1. **A shared parquet-audio reader.** Today `audio.load_audio` sends every clip with an `audio_row` to `read_tvspeech_audio`, which requires TVSpeech's columns (`audio_id`, `path`, `audio`, `sentence`). It would reject Porjai (`audio`, `sentence`, `utterance`) and BOTNOI (`sentence`, `audio`). It needs a dataset-neutral row reader (row-group lookup plus decoding of the `audio.bytes`), with a per-dataset id column.
2. **New loaders `porjai.py` and `botnoi.py`.** Each holds `HUB_ID`, `REVISION`, `LICENSE`, the shard list with the sha256 values from §9.2, and the column check. Add both to `build.BUILDERS`, and run `verify_file(..., lfs=True)` per shard.
3. **MP3 (or other compressed) decoding.**
   - `soundfile` decodes MP3 only with libsndfile ≥ 1.1. The installed build must be checked, with `av` (already in the lock) as the fallback.
   - `n_samples` must come from a full decode with the **same** decoder that `load_audio` uses. Encoder delay and padding differ between decoders, and `load_audio` raises on any sample-count mismatch.
   - The meta records the decoder and its version.
4. **Meta additions:**
   - rows per shard (from the parquet footer after download, which replaces the equal-rows assumption);
   - a sample-rate histogram and a codec count;
   - the count of clips below 16 kHz (upsampled);
   - the attribution text from §9.3;
   - `transcript_spaces: "word-tokenizer spaces, not pauses"` for Porjai (§9.6 Q4).
5. **An optional `Clip` field for the grouping key** (e.g. `prompt_key`: the transcript with spaces removed). `read_manifest` rejects unknown fields, so this is a schema change, and qa-reviewer's tests would need to cover it. The alternative is to compute the key in `eval/groups.py` from `transcript`, with no schema change. **Recommended: the alternative**, so `Clip` does not change.
6. **No WAV cache for Porjai.** Stage A is about 171 h. A 16 kHz/16-bit WAV copy would be about 20 GB, so decode on the fly from the parquet, as for TVSpeech. If speed matters, cache only the clips that have a candidate span.
7. Outside the data module, listed for the owners only:
   - `eval/run.py` decides silver recovery with `clip.dataset == TVSPEECH`. It must also cover `porjai_central`, and the BOTNOI rows written in words.
   - `eval/groups.py` needs a grouping rule for Porjai (prompt text) and BOTNOI (row; no call id is available).
   - thai-number-builder needs the space rule (§9.6 Q4) and the phone and ทุ่ม/ตี decisions.

### 9.6 Number-reading questions for the user (each with a recommendation)

**Q1. ทุ่ม and ตี clock times (spans and candidates).**
- Facts:
  - Stage A has 46 such rows (ทุ่ม 38, ตี 8; 23 distinct texts). Every hour is 1–5 with no minutes (`สอง ทุ่ม` = 20:00, `ตี สี่` = 04:00).
  - 0003 rule 2 knows only นาฬิกา and โมง, so today these are not time spans.
  - The number is a single digit, so its digit and cardinal readings are the same word. They cannot test digit against cardinal.
- Options:
  - (a) not spans: count them and leave them out, like `single_digit`;
  - (b) a time span with a 24-hour value. The candidates would be the 0003 main pair (`ยี่สิบนาฬิกา` / `สองศูนย์นาฬิกา`) plus the transcript as a new `colloquial` reading. That amends 0003 and adds a label class;
  - (c) as (a), but also score them as a **positive control**. The transcript's ทุ่ม/ตี reading should beat the generated นาฬิกา cardinal by a wide margin. That checks the scorer on readings that are known to differ, separately from the main table.
- **Recommendation: (a), with (c) as an optional extra.** The same applies to single-digit `N โมง` (58 rows).

**Q2. Phone groupings.**
- Facts:
  - 10 of the 16 numbers have one two-digit group written as a cardinal. On the only reading that gives 10 digits, like the all-digit prompts, the groups are:
    - 16 (`สิบ หก`, twice) and 18 (`สิบ แปด`, twice);
    - 12 (`สิบสอง`) and 40 (`สี่ สิบ`);
    - 50 (`ห้าสิบ` then `หก`);
    - 70 (`เจ็ดสิบ` then `หนึ่ง`, and `เจ็ดสิบ` then `หก`);
    - 80 (`แปดสิบ` then `เจ็ด`).
  - The converter thus wrote teens and round tens as cardinals. The words do not mark where a group ends: `สิบ หก` is 16, but `แปดสิบ เจ็ด` is "80" then "7", not 87. A parser that strips the spaces reads `แปดสิบเจ็ด` as 87 and `เจ็ดสิบหนึ่ง` as 71, and gets 9-digit numbers.
  - So the digit string **cannot be parsed reliably from the words**.
  - 0002 cl. 4 builds the phone cardinal from "-"/space groups, which a word transcript does not have.
- Options:
  - (a) label the 6 all-digit numbers (43 rows) `digit`, and keep the 10 grouped numbers (88 rows) out of the main win rate, reported separately as a variant-style comparison of the written mixed reading against the all-digit reading;
  - (b) drop the grouped prompts;
  - (c) label them `cardinal`.
- **Recommendation: (a).**
  - Fix the 16 digit strings in a hand-checked table, not by parsing.
  - For the all-digit prompts, build the competing cardinal with the usual 3-3-4 grouping and each leading 0 read ศูนย์, as in 0002 cl. 4 `[ASSUMPTION: 3-3-4 for all 16, since even the 02 numbers have 10 digits here]`.
  - Put every grouped-prompt clip on the listening list, because speakers may have read them digit by digit anyway.

**Q3. ศูนย์ vs โอ.**
- Facts: the prompts always write ศูนย์. In Stage A, none of the 235 rows with a separate `โอ` uses it as zero; all are syllables of foreign names (`โอ เว่น`, `โอ ซา ก้า`).
- Speakers who read ศูนย์ will mostly say ศูนย์. Any who said โอ would not show in the transcript.
- **Recommendation:** no new rule. Keep the existing `digit_o` and `cardinal_o` phone variants (0001 §4), keep the label as written (ศูนย์), and send every phone span flagged `variant_best` (0005 §3) to listening.

**Q4. Word spaces in the Porjai transcripts (found here).**
- Facts:
  - The transcripts are split by a word tokenizer (PyThaiNLP maximal matching; paper §2.1.4), not at pauses. It splits numbers inconsistently: `ยี่สิบ สี่` (24), `ห้า สิบห้า` (55), `สี่ สิบ` (40), `ยี่ สิบเอ็ด` (21).
  - 0003's lead clarification treats a space as a break between two numbers (`ปีที่สี่ สิบล้าน`). On Porjai that would split 24 into 20 and 4.
- **Recommendation:** for Porjai, remove spaces between number words before span recovery, and keep the original transcript in the manifest. The space rule of 0003 stays for TVSpeech. This amends 0003 for one dataset.

**Q5. Converter artefacts and one-class labels (found here).**
- Converter artefacts: some prompts are ill-formed numbers, e.g. `ศูนย์ บาท` (431 rows), `สิบ เก้า ห้า ร้อย ล้าน`, `สาม หกร้อย บาท`. Speakers may have "corrected" them while reading.
  - **Recommendation:** leave out, and count, any span that is neither a valid cardinal nor a pure digit run, and any amount of 0.
- One-class labels: per format, the labels are nearly one class (prices and times all cardinal; phones digit or grouped). A per-format win rate is then accuracy on one class, and cannot tell skill from a prior that always prefers one reading.
  - **Recommendation:** report a prior check per format, as for TVSpeech. The purpose-recorded set (0000 decision 5) remains the fix for balanced classes.

### 9.7 Risks

- **R1. Sample rate: 8 kHz vs 16 kHz.**
  - BOTNOI is 8 kHz narrowband telephony (data card), with codec artefacts and some mu-law plus added noise. `load_audio` would upsample it to 16 kHz (soxr_hq), but nothing above 4 kHz can be recovered.
  - Model A's encoder was trained mostly on 16 kHz YouTube speech (over 95 % GigaSpeech2-th), so BOTNOI is out of domain `[ASSUMPTION]`.
  - BOTNOI results would be reported separately, never pooled, with the count of upsampled clips.
  - Porjai's native rate is `[UNVERIFIED]`. The viewer serves MP3, and the recordings are crowd-sourced on phones "in the wild with minimal environmental control" (paper §2.1.2). The build records a rate histogram. Any Porjai clips below 16 kHz should be counted and reported, or left out (lead's choice).
- **R2. Speaker and prompt overlap.**
  - The Hub release has no speaker id. Stage A's about 83,900 clips come from up to 5,422 speakers (about 62 clips per speaker on average), and many clips read the same prompt.
  - CIs must group by prompt text (§9.5). Like FLEURS, that does **not** cover shared speakers, so the FLEURS caveat applies here too.
  - For phones the effective n is 16 numbers.
  - The paper keeps speakers disjoint between train, dev and test, but only the train split is on the Hub.
- **R2b. Training overlap with model A.**
  - Model A's card names only GigaSpeech2-th (over 95 %) plus unnamed "Internal Curated Media". Whether Porjai was used is not stated `[UNVERIFIED]`.
  - Porjai is a widely used open Thai corpus, so overlap cannot be ruled out. Decoder-alone results on Porjai would carry the same upper-bound caveat as TVSpeech.
- **R3. Read prompts.**
  - The transcript is the prompt, not what was said. Crowd validators checked the recordings (paper §2.1.2), but small deviations (โอ for ศูนย์, digit-by-digit for a grouped phone, or `เจ็ดสิบ หนึ่ง` merged into `เจ็ดสิบเอ็ด`) would not show.
  - Read, templated speech is slower and clearer than natural speech, so a win rate on Porjai may overstate real-world accuracy.
  - **Mitigation:** listen to all phone spans and a sample of about 10 % of the price and time spans, then report agreement.
- **R4. Size and compute.** Stage A is about 171 h. Only about 9,600 clips have a phone, price or time span that separates the readings (dates and plain numbers were not counted here). Build the full manifest, but score only the clips with spans. Decoding MP3 for about 84k clips at build time takes minutes to tens of minutes `[ASSUMPTION]`.
- **R5. Measurement limits of this plan.**
  - Shard boundaries are estimated.
  - The regex counts are approximate.
  - The viewer cannot search shards 11–15.
  - All three are checked after download: rows per shard come from the parquet footer, and the counts are rerun with thai-number-builder's rules.

### 9.8 Decisions the user must make before any download (most important first)

1. **Approve the Stage A download:** Porjai Central shards 00000–00003 @ b4fbcbb (1,866,880,309 bytes) plus BOTNOI test @ 991fb57 (51,246,911 bytes), 1.92 GB in total, into `data/raw/` of the main checkout. *Recommended: approve Porjai (1.87 GB); BOTNOI per decision 2.* What it buys:
   - phone: 16 numbers;
   - price: about 9,400 cardinal spans over 71 amounts;
   - time: about 16 separating spans;
   - all labels from read prompts.

   The purpose-recorded set (0000 decision 5) is still the only route to balanced classes and to more than 16 phone numbers.
2. **BOTNOI: include or drop.**
   - It is non-commercial, 8 kHz, and small: about 12 separating time spans, 3 prices, 0 phone numbers.
   - It is the only unprompted call-centre speech, but it has no phone numbers.
   - *Recommended: drop for now.* It adds almost nothing for phone, price or time, and it brings a second confounder (8 kHz telephony). Stage A then becomes Porjai only, 1,866,880,309 bytes (1.87 GB). Revisit if a telephony check is wanted.
3. **Phone groupings (Q2):** the all-digit prompts labelled `digit`, the grouped prompts reported separately, and the digit strings fixed by a hand-checked table. *Recommended: yes.*
4. **ทุ่ม/ตี and single-digit โมง (Q1):** not spans, counted, with an optional positive-control check. *Recommended: yes; no new label class.*
5. **Word spaces (Q4):** remove the spaces between Porjai number words before span recovery (amends 0003 for Porjai only). *Recommended: yes.*

ศูนย์/โอ (Q3) needs no new decision: the existing variants and the `variant_best` flag cover it.

### 9.9 Sources for §9

- Porjai Central: Hub API https://huggingface.co/api/datasets/CMKL/Porjai-Thai-voice-dataset-central ; tree `…/tree/b4fbcbb638b6942399afad9871297032e6c6eb89/data?expand=true` ; card `README.md` @ b4fbcbb ; viewer https://datasets-server.huggingface.co (`/parquet`, `/info`, `/filter`, `/rows`).
- Porjai paper: https://www.isca-archive.org/interspeech_2023/suwanbandit23_interspeech.pdf (§2.1.1 text prompts, §2.1.2 recording, §2.1.4 tokenization, Table 2).
- BOTNOI: Hub API https://huggingface.co/api/datasets/Botnoi/voicebot-telephony-speech ; tree @ 991fb57 ; https://github.com/OHM-Songpol/Botnoi_ASR_telephony (README, `data/README.md`) ; arXiv 2608.24916.
- Model A training data: https://huggingface.co/typhoon-ai/typhoon-whisper-medium (card) ; `docs/research/asr-models.md`.

## 10. Generic TSV + audio input and `partial_gigaspeech2` (0006), 2026-12-03

- **Input format** (0006 dec. 2): a folder with one TSV of `id<TAB>transcript` (no header, exactly 2 fields, unique non-empty ids, non-empty transcripts) and `<id>.wav` in `audio/` or `matched_audio/`, matched 1:1. Code: `src/masked_asr_alignment/data/tsv_input.py`, `data/build.py --tsv-input FOLDER --name NAME [--license --split --tsv --audio-dir]`. Transcripts are kept byte for byte; no new `Clip` fields; `source_revision` is the TSV sha256 and the meta lists a sha256 per WAV. Names are `[a-z0-9_]+`, not `tvspeech`, not `fleurs*`.
- **`partial_gigaspeech2`**: user-provided in `data/raw/partial-gigaspeech2/` (no README, licence or Hub metadata). Licence recorded as **"unknown (user-provided)"**; nothing was downloaded. Reported on its own, never pooled; no training-overlap caveat (user, 0006 dec. 3).
  - TSV `result-sample-part100.sorted.with_digits.tsv`, sha256 `5ea2494b468bcc4716a2e7acbc8d3e418de0fb7c0930569f536af5ebff3a8d73`.
  - 8,305 clips, 8,305 kept, 0 dropped; 10.71 h; PCM_16, 16 kHz mono, max 29.98 s; split `test`; 912 `100-<video>` id prefixes.
  - Numbers are ASCII digits (written-digit path, `detect_spans`), like FLEURS.
  - Manifest: `data/interim/manifests/partial_gigaspeech2.jsonl` and `.meta.json` (git-ignored).
- **Deferred before any scoring run** (0006): span rules for "/" (house numbers such as 5/2), digit ranges ("4-5", "955-2589") and "โควิด-19" (would amend 0003); a source-group key `100-<video>` (912 groups) for the group CI (would amend 0004 §3); `tests/test_report_format.py` knows only the TVSpeech and FLEURS names.
