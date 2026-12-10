# Phase B (short): `alignment-engineer/edge-core` @ 67baa53

- Date: 2026-12-10. Reviewer: qa-reviewer. Base: 262dde6. Builder worktree: `.claude/worktrees/agent-af976a90b9272005e`.
- Commits: 60ace65, d4362a7, 7fde945, d1e8d5e, 67baa53.
- Scope: short review, as the user asked ("do short qa review"). Covered: both suite runs and regressions against the base, the safety rules, model A, PCE-02, PIECE-E02 and the LOAD-E11 numbers. Not covered: a line-by-line review of the other items, and no re-run of the builder's LOAD-E11 diagnosis.
- Round: first Phase B of this branch. None of these failures appeared in an earlier report.

## Verdict: blocking failures (3 known items; nothing new)

No new blocking problem was found. The three items that fail are the ones the builder reported. Each needs a decision before this delivery can pass:
- LOAD-E11 questions the approved spec (decision 6 (a)'s pass mark).
- PCE-02 and PIECE-E02 are test faults. I propose corrections below, which need the user's approval because they change the definition of done.

## 1. Suite runs

`uv --directory <builder-worktree> run --frozen pytest -p no:cacheprovider`. The base was run in the qa worktree at 262dde6. Per-test outcomes were compared from JUnit XML.

| Run | Passed | Failed | Errors | Skipped |
|---|---|---|---|---|
| base 262dde6, gate off | 1138 | 113 | 34 | 90 |
| branch 67baa53, gate off | **1223** | **62** | **0** | **90** |
| base 262dde6, `MASKED_ASR_RUN_MODEL=1` | 1161 | 135 | 34 | 45 |
| branch 67baa53, `MASKED_ASR_RUN_MODEL=1` | **1266** | **64** | **0** | **45** |

- **The builder's counts are confirmed**: 1223 / 62 / 0 / 90 and 1266 / 64 / 0 / 45.
- **No regressions.** No test goes from pass to fail, in either run. The test ids are the same in base and branch.
  - Gate off: 85 fail→pass, 34 error→fail, 28 fail→fail.
  - Gate on: 105 fail→pass, 34 error→fail, 30 fail→fail.
- **The 62 failures with the gate off:**
  - 14 belong to 0009: PKG ×13 and CDOC-01. These are unchanged and owned by devops-builder.
  - 47 belong to evaluation-analyst: EM-E ×8, plus ERUN and GATE-E ×39. They fail because the driver interface is missing, which is outside this delivery.
  - 1 is PCE-02.
- **With the gate on**, two more fail: LOAD-E11 and PIECE-E02 (the ราคา case).
- **Builder changes to `tests/`:** `git diff 262dde6..alignment-engineer/edge-core -- tests/` is empty, so there is no violation.
- **Device:** the gate-on run used MPS, which is the default `device()` on this Mac.

## 2. Safety rules, models/, model A

All of the following pass with the gate on: SAFE-E01 … E21, CONV-01 … 17, CONE-01 … 12, LIM-03 and the project-limit items.

- **Only `align/edge_convert.py` unpickles.** It has one `torch.load(io.BytesIO(ckpt), map_location="cpu", weights_only=True)` (edge_convert.py:195). Any exception stops the command, and there is no second try.
  - `git grep` over `src/` finds no other `torch.load`, no pickle import and no `safe_globals`.
  - `tarfile` appears only in `data/fleurs.py` and `edge_convert.py`.
- **No NeMo** in the code, in `pyproject.toml` or in the lock.
- **The loader reads only safetensors.** `align/edge.py` `_load` hashes the three files (`check_edge_files`), checks the safetensors header's source fields and the tokenizer's download record, and only then calls `safetensors.torch.load_file`.
  - The `.nemo` is never opened.
  - Importing `align.edge` does not load `edge_convert` (SAFE-E21).
  - `pieces._load` checks the tokenizer's sha256 and download record before it parses the file.
- **Convert order (cl. 13–14), from the code:**
  1. the `.nemo` sha256, before `tarfile.open`;
  2. the listing, which refuses the whole archive for an unsafe member, and refuses a missing or duplicate wanted member;
  3. the tokenizer member is read and checked against `EDGE_TOKENIZER_SHA256`;
  4. only then are the config and checkpoint read;
  5. the checkpoint sha256 against `EDGE_CKPT_SHA256`;
  6. `torch.load(weights_only=True)`;
  7. `yaml.safe_load`;
  8. the files are written and their sha256 checked.

  This matches the contract.
- **models/ is unchanged.** Recomputed sha256 values:
  - `model.safetensors` b1d44889…7a30
  - `model_config.json` 37df1e8a…f1f9
  - `.nemo` 5a66e44b…aa3b9
  - `tokenizer.model` 583a8eff…f1f9

  CONE-09, SAFE-E17 and CONV-13 (which includes its mtime check) pass.
- **Model A is unchanged in behavior.** The only edits on model A's code paths are:
  - `ctc._check` raises `TooFewFrames`, a subclass of `ValueError`, and its message now says "labels";
  - `emissions.clip_log_probs` moves its MPS/CUDA sync into `_sync`, which is equivalent;
  - `window.frames_to_seconds` gains a `frame_seconds` argument whose default is 20 ms;
  - `span_score` adds imports.

  Every model A test, the `model` ones included, has the same outcome as on the base.
- **0009 for edge:** `load_edge` resolves `device()` first and calls `configure_fp32_numerics()` (TF32 off). `edge_log_probs` syncs on MPS and CUDA. SAFE-E15 and SAFE-E16 pass.

## 3. PCE-02 and PIECE-E02

### PCE-02, 4th assertion: the test is wrong

`tests/test_edge_pieces.py:199`:

```python
assert p.piece_cross([(0, 2), (2, 5), (5, 8)], "ab uvw cd", 3, 5) is True  # " uv" fine, "w c" holds 'c'
```

- The span (3, 5) is "uv". The piece (5, 8), "w c", starts at the span end, so under PCE-01's overlap rule (`s < span_end and e > span_start`, decision 9 (a): "overlaps the span's characters") it is **not** a span piece.
  - PCE-01 asserts this rule itself: `span_pieces(OFF_C, 3, 5) == (1, 2)` leaves out the touching piece (5, 7).
  - The only span piece is " uv", which reaches outside only by its space (cl. 8 (a)), so the correct answer is False.
- The comment describes span (3, 6), "uvw". The offsets also stop at 8 in a 9-character text.
- Checked on the branch:

  | Span | Offsets | `span_pieces` | `piece_cross` |
  |---|---|---|---|
  | (3, 5) | (5, 8) | (1, 2) | False |
  | (3, 6) | (5, 8) | — | True |
  | (3, 6) | (5, 9) | — | True |

- **The implementation is right.**
- **Proposed correction** (not applied; for the user):

  ```python
  assert p.piece_cross([(0, 2), (2, 5), (5, 9)], "ab uvw cd", 3, 6) is True  # " uv" fine; "w cd" holds 'c', 'd'
  ```

  This keeps what the assertion was meant to check: a span piece with a space in its middle still crosses through the non-space characters after that space. It also makes the offsets cover the text.

### PIECE-E02, case `ราคา สองศูนย์บาท ต่อชิ้น`: the test is over-strict

- With the real tokenizer, SentencePiece's own proto gives this as the first piece:

  `(id 1880, '▁', begin 0, end 0, surface '')`

  The pieces that follow are `ราคา` (0, 12 bytes), `▁สอง`, and so on. This is the dummy prefix as a standalone piece; "▁ราคา" is not in the vocabulary. The other three texts start with a merged piece such as `▁ห` or `▁ใน`.
- `decode` round-trips both with and without the id.
- The canonical encoding, which is what NeMo trains on and what decision 9 (a) asks for ("the canonical way"), contains this piece.
- `encode` passes SentencePiece's empty range through as (0, 0). Test line 377, `a[0] < a[1]`, requires every piece except the last to be non-empty.
- **The implementation is right.** It cannot meet the test without either:
  - claiming a character the piece does not cover; or
  - dropping an id from the canonical encoding.
- **Consequence, worth the lead confirming** (the builder's [ASSUMPTION] 3): an empty-range piece never overlaps a span, so it is always left context and never a span piece. A standalone `▁` for an inner space is already treated that way, since its range holds only the space. I accept this reading.
- **Proposed correction** (not applied; for the user). Replace line 377 with:

  ```python
  k = 1 if offs[0] == (0, 0) and ids[0] == 1880 else 0  # SentencePiece's dummy prefix ▁: no character
  assert all(a[1] == b[0] for a, b in zip(offs, offs[1:]))
  assert all(a < b for a, b in offs[k:])
  ```

  This still fails an empty range anywhere else, and an empty first range on any piece other than `▁`.

## 4. LOAD-E11: the numbers are confirmed

- **Method.** My numbers were computed independently from the gate-on run's own warning listing (both texts of every mismatch) and the published `eval/tvspeech.ctc_greedy.jsonl`. I used a character Levenshtein distance against the published text.
- **Result:**
  - 304 of 570 clips are identical, against a pass mark of ≥ 565. 266 mismatch.
  - Corpus CER is **0.728 %**: 1,119 edits in 153,744 published characters.
  - Edits per mismatching clip:

    | Edits | 1 | 2 | 3 | 4 | 5 | > 5 |
    |---|---|---|---|---|---|---|
    | Clips | 71 | 34 | 30 | 39 | 29 | 63 |

  - The largest is 28 edits in 297 characters (per-clip CER 9.8 %).
  - The builder's `docs/build/edge-loader-check-mismatches.jsonl` has the same 266 clip ids and the same edit count for every clip, with 0 disagreements.
- **The evidence is sound as far as I checked it.** The numbers reproduce exactly.
  - I did not re-run the MPS-vs-CPU, bf16, batching or margin experiments (the user asked for a short review).
  - Which device the published outputs were made on, and with what precision and batching, cannot be verified offline.
  - A CER this low rules out a wrong blank, a wrong layer or a wrong positional encoding. It does not by itself prove that the front-end constants are right; the builder's ablations (for example 22 of 80 without pre-emphasis) are what support those.
- **Testable alternative criteria, if the user chooses to change decision 6 (a).** These are observed values on this branch. Any bound chosen after seeing the data should leave margin, and should be fixed before it is applied again.

  | Criterion | Observed | Result |
  |---|---|---|
  | (A) corpus CER ≤ 1.0 % | 0.73 % | passes, 0.27 pt margin |
  | (B) ≥ 95 % of clips (≥ 542) within 10 character edits | 551 (96.7 %) | passes |
  | ≥ 99 % of clips (≥ 565) within 15 edits | exactly 565 | passes, no margin; not recommended |
  | every clip per-clip CER ≤ 10 % | max 9.76 % | passes, no margin; not recommended |
  | ≥ 95 % of clips with per-clip CER ≤ 3 % | 527 | fails |

  - Other observed counts, for setting a bound: 375 clips within 1 edit, 507 within 5, 551 within 10, 565 within 15. 410 clips have per-clip CER ≤ 1 %, 500 ≤ 2 %, 559 ≤ 5 %.
  - Before adopting (A) or (B), it should be shown that each wrong front-end constant from the builder's ablations fails the bound. The builder reported match counts for those, not CERs.
  - The alternative already in the spec is decision 6 (b): NeMo once in an isolated venv, comparing log-probs.

## Non-blocking notes

- **Builder [ASSUMPTION]s.** No objection to any of them:
  - 1, the FastConformer details: the 0.73 % CER supports them.
  - 2, `EDGE_STFT_PAD_MODE = "constant"`: a new named constant within cl. 1. Reflect padding gave the same 37 of 80 matches.
  - 3, the dummy prefix (0, 0): see PIECE-E02 above.
  - 4, the checkpoint sha256 check, the refusal of duplicate members, and reading members in memory: all stricter than required, and harmless because the `.nemo` sha256 already pins the checkpoint.
  - 5, `main` returns 1: allowed by cl. 14 (a).
- **README example** (README.md:161-163). It writes into `models/typhoon-asr-edge` itself. On a machine that already has the files, it rewrites them; the bytes are identical but the mtime changes. On a hash mismatch it would leave a mismatching file in place. That is allowed by cl. 13 (b), and the loader refuses such a file.
- **Notes recorded, not reviewed line by line:** `score_span_edge` aligns the mains before any variant, so a main `TooFewFrames` stops the span before any variant is aligned. The `edge_n_frames` math matches LOAD-E01. The digit-leak detector passes LEAK-E01 … E03.

## Open questions for research-lead

1. LOAD-E11: keep decision 6 (a) at ≥ 565 of 570, use 6 (b) (NeMo once), or replace the pass mark with a criterion such as (A) or (B) above? This is the user's decision.
2. PCE-02 and PIECE-E02: may qa apply the two corrections above? The user's approval is needed, because they change the definition of done.
3. Confirm the reading that SentencePiece's standalone dummy-prefix `▁` gets the range (0, 0) and is always left context, never a span piece.
