# 0002: Whisper-decoder scorer for digit-leak spans (amends 0001 §7)

- Status: **Accepted**
- Date: 2026-11-21
- Decided by: the user ("approve"). Decisions A–D are accepted as recommended. Decision E (clarifications 7–11) accepted later the same day ("approve and commit"), decision F (clarifications 12–16) after that ("merge and approve"), and decision G (clarification 17) last ("merge, approve and commit").
- Dependencies added with the same approval: `pyarrow>=26.0.1` and the dev group `pytest>=9.2.0`.
- Author: research-lead
- Based on: the alignment-engineer decoder smoke test, branch `alignment-engineer/model-a-smoke-test` @ d1d9773, which 0001 decision 1 approved. The test uses 6 known-truth TTS clips and 3 FLEURS clips.
- Amends: 0001 §7. Everything else in 0001 stays as accepted.
- Points the user still has to decide are marked **[DECIDE]**, each with the lead's recommendation.

## Evidence (small, synthetic: a sanity check, not a result)
- On the 6 known-truth TTS clips, the decoder picks the right reading on 6 of 6. The CTC score from 0001 §5–6 picks right on 5 of 6. Its miss is the cardinal-spoken year, which the leak detector flags.
- The decoder never leaks digits. The written Arabic form costs 20–37 nats per span, and its own greedy output spells every number out.
- Where no span is flagged, CTC and the decoder agree on every clip.
- On all 9 clips, the decoder's span sum, span mean and full-sentence cross-entropy pick the same winner.
- `digit_leak` is not limited to years and dates. "20 นาที" is flagged too (0.98–1.0).
- **Risk: the language-model prior.**
  - With silent input, the decoder prefers the cardinal reading by 2.8–6.9 nats after ปี/วันที่.
  - On the digit-spoken year clip, the audio won by only 1.15 nats.
  - All 3 FLEURS clips came out cardinal. That fits the truth or the prior equally well.
- Cost: no download. The encoder runs once per clip for both scorers. The decoder adds about 0.06 s per candidate on MPS. Peak memory is about 5.1 GB.

## Changes to 0001
1. **Scorer per span [DECIDE A].**
   - The decoder scores **every** span as a second scorer.
   - The **winner** comes from CTC (0001 §6) for clean spans and from the decoder for `digit_leak` spans.
   - Each span record stores both scores and a `scorer` field.
   - The report gives the main win rate (combined), the win rate per scorer, and CTC–decoder agreement on clean spans.
   - This replaces 0001 decision 1(a), "flag and exclude". Flagged spans are now scored rather than dropped.
2. **Decoder measure [DECIDE B].**
   - Main: **summed span cross-entropy**. Span tokens are all BPE tokens whose character offsets overlap the span.
   - ΔDEC = CE(digit) − CE(cardinal). A positive value means cardinal wins.
   - Sensitivity checks: mean per token, full-sentence cross-entropy, and the prior-subtracted score (CE minus the CE with 1 s of silent input).
3. **Decoder input.**
   - Use the same normalized text as the CTC targets (0001 §3, no spaces). The prompt is `<|startoftranscript|><|th|><|transcribe|><|notimestamps|>`.
   - The checkpoint has no `proj_out` tensor, so it is tied to `model.decoder.embed_tokens.weight`.
4. **Tokens that cross a span boundary.**
   - These occurred in 5.3 % of the synthetic probe strings, e.g. ห้า|นาที.
   - Such a span is flagged `bpe_cross`. Its decoder decision uses the full-sentence cross-entropy, which does not depend on how tokens fall at the boundary.
   - The share of `bpe_cross` spans is reported.
5. **Decoder tie threshold [DECIDE C].**
   - |ΔDEC| < ε_dec is a tie. The starting value is ε_dec = 0.5 nats per span `[ASSUMPTION]`.
   - Like ε, it is fixed on the TTS and TVSpeech sets **before** any FLEURS run.
6. **Prior check on TVSpeech.**
   - Report the decoder's silver-label accuracy **separately for digit-spoken and cardinal-spoken spans**.
   - If digit-spoken accuracy is more than 10 points below cardinal-spoken accuracy, the lead stops and brings the prior-subtracted score back to the user before any FLEURS result is reported.

## Clarifications of 0001
These answer qa-reviewer's Phase A questions. Branch `qa-reviewer/phase-a-0001-tests` @ 8bfa7e3.

1. **Clips with several spans.**
   - Each span is scored on its own.
   - In both candidates, every **other** span is written in its cardinal reading. On TVSpeech it is kept exactly as transcribed.
   - The context is therefore identical for both candidates. Such clips are flagged `multi_span`.
   - "15 มกราคม 2567" is **two** spans: the day and the year.
2. **Which spans count where.**
   - `latin_adjacent` spans are left out of the main win rate and reported separately. Under change 1 above, `digit_leak` spans are no longer left out.
   - Ties and left-out spans are excluded from agreement, per-character flip share and silver accuracy. Ties are counted and reported on their own.
   - The per-character check compares only which reading wins, with no ε. A flip means the winner changed.
3. **Latin words.**
   - Latin words are **removed** from the alignment target. The clip is **not** skipped; the §3.6 vocabulary check runs after the removal.
   - A span is `latin_adjacent` when the word right next to it, on either side, is Latin.
4. **Rules missing from 0001** `[ASSUMPTION]`:
   - ฌ maps to ช.
   - ฯ is expanded from a small table, e.g. กรุงเทพฯ → กรุงเทพมหานคร. Anything not in the table is dropped.
   - **Phone cardinal reading:** each dash or space group is read as a cardinal, and each leading 0 is read as ศูนย์. For example, 081 → ศูนย์แปดสิบเอ็ด.
   - **Single-digit spans:** both readings are the same word, so these spans are left out and counted.
5. **Edges of W.**
   - W never includes the 30 s padding. With no right context, W ends at the clip's last real frame.
   - Variants are scored on the main pair's W.
6. **Interfaces.**
   - qa-reviewer's proposal in `docs/quality/catalog.md` is accepted, including `align.emissions.clip_log_probs(audio, sr)`.
   - If change 1 is approved, add a decoder scorer with the same `CandidateScore` record plus the decoder fields. The tests for `win_rates` currently leave out `digit_leak`, so they must change to the change 1 rule.

## Clarifications, round 2 (Accepted, decision E)
These answer qa-reviewer's second set of questions (branch @ c51d510).

7. **Cross-check for spans the decoder decides.** The span winner is compared with the decoder's own sentence cross-entropy, so each scorer is checked against itself. The CTC sentence-loss winner is reported as information.
8. **Mean Δ.** Mean CTC Δ is computed over CTC-decided spans and mean ΔDEC over decoder-decided spans. Each gets its own bootstrap CI, and the two are never added together, because their units differ.
9. **Share of `bpe_cross` spans.** Report it two ways: over all scored spans (the decoder scores every span) and over decoder-decided spans.
10. **Exclusions.** Agreement leaves out spans where either scorer ties. The decoder's mean-per-token check gets its own flip share, computed like the CTC per-character one.
11. **Model tests.** They are skipped unless `MASKED_ASR_RUN_MODEL=1` is set, even when `models/` is present, because they load about 3 GB and peak at about 5 GB. Loaders find the models folder with `MASKED_ASR_MODELS_DIR` (default `<repo>/models`).

## Clarifications, round 3 (Accepted, decision F)
These answer qa-reviewer's third set of questions (branch @ 23524ba). None is covered by a test yet. They are needed before the evaluation build, not before the data build.

12. **Ties in span-vs-sentence agreement.** Each span is checked only by the scorer that decided it, so only that scorer's tie excludes it. The "either scorer ties" rule in clarification 10 applies only to CTC–decoder agreement.
13. **`bpe_cross` share denominator.** "All scored spans" means every span the decoder scores: `latin_adjacent` spans count, and single-digit spans do not, because they are never scored.
14. **Bootstrap with few decoder-decided spans.** Resamples with no decoder-decided span are skipped, and the number skipped is reported. With fewer than 10 decoder-decided spans in a format, its mean ΔDEC CI is reported as undefined.
15. **`bpe_cross` spans in the decoder flip share.** They are left out and counted, because their decision is not span-based and the mean-per-token check has nothing to flip against.
16. **`bpe_cross` trigger.** Confirmed: a span is `bpe_cross` when either main candidate has a token crossing the span edge, so both candidates are always judged with the same measure.

## Clarifications, round 4 (Accepted, decision G)
This answers qa-reviewer's Phase B review of the data build (`qa-reviewer/phase-b-data-build` @ 2779b22).

17. **Zero-width characters.** 0001 §3.5 ("remove spaces") also removes U+200B (zero-width space), and with it U+200C, U+200D and U+FEFF. Nine kept FLEURS transcripts contain U+200B. Without this rule, the §3.6 vocabulary check would skip those clips.

## Decisions needed
| # | Question | Recommendation |
|---|---|---|
| A | Which spans the decoder scores | All spans as a second scorer. It decides only `digit_leak` spans; CTC decides clean spans. |
| B | Main decoder measure | Summed span cross-entropy. Mean per token, sentence level and prior-subtracted as checks. |
| C | Decoder tie threshold | ε_dec = 0.5 nats per span, fixed on TTS and TVSpeech before FLEURS |
| D | Clarifications 1–6 above | Accept as written |
| E | Clarifications 7–11 above (round 2) | Accept as written (accepted) |
| F | Clarifications 12–16 above (round 3) | Accept as written (accepted) |
| G | Clarification 17 above (round 4) | Accept as written (accepted) |
