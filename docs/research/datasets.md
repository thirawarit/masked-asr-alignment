# Dataset proposal: Thai speech with spoken numbers

- Version: v1
- Date: 2026-11-20
- Owner: data-curator (Phase 1, propose only; nothing downloaded, no code written)
- Status: proposal awaiting Gate 1 (user approval of datasets and download budget)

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
