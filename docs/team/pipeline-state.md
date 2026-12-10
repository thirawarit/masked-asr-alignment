## Pipeline State — v60 (2026-12-10)
Edge-only switch (0011). The user said "go".
  - Dispatched: alignment-engineer `alignment-engineer/edge-only`. It removes model A and the version pins, runs on edge only, rewrites the README, and tests the README in a fresh clone.
  - PR #7 (the CUDA error hint) is open, and this branch includes the same fix.
  - Done: alignment-engineer 93bc1b8, 35edd03, 8976f53 (base e9fad0e = origin/main). Suite 1029/64/0; the fresh-clone README run passes on MPS; CUDA is not tested.
  - Done: short qa review. No code bugs. One blocking item (the FLEURS gate removed outside 0011) and one new rule (d = 0 is a tie).
  - The user's answers, verbatim: "Remove gate (Recommended)"; "Keep, record it (Recommended)"; "Leave for now, but comment something to know what happened." Recorded as 0011 clarifications 6–8.
  - Next: a helper commits 0011 and this file to the branch, pushes it, and opens the PR. The user merges.

STANDING RULE (the user, 2026-12-10, verbatim): "Never mind. Don't do that again. You can do only give me pr, okay?" Confirmed with "that's it"
  - The team may push a branch and open or update a PR when the user asks.
  - It never merges a PR on GitHub. Only the user merges PRs into main.
  - Local merges of agent branches into the working branch happen only when the user asks.
  - Background: after the user's words "merge pr 6", a helper ran `gh pr merge 6` (c632491) without first asking whether the user meant to merge it themselves. The user kept the merge.

The user, verbatim: "check --extra cuda shortly. please do qa only necessary."
  - lead check: pyproject.toml has no `cuda` extra; it is blocked on 0009 Q1 (the server facts)
  - the user's answer, verbatim: "Just confirm status"
Dispatched: qa short status check, read-only, with no report file and no commit: PKG-01..11 and CDOC-01 only, plus what `uv sync --frozen --extra cuda` does
Done: qa status check (base main 58cf473; read-only, nothing committed)
  - no `cuda` extra in pyproject or uv.lock; `uv sync --frozen --extra cuda --dry-run` exits 2 ("Extra `cuda` is not defined")
  - PKG + CDOC-01: 14 failed / 5 passed / 0 skipped; every failure is the missing extra or the README line; guards PKG-06 ×2, PKG-09 ×2 and PKG-11[default] pass
  - no surprises; matches the catalog's pre-build state
The user, verbatim: "prepare --extra cuda now." Then, on the CUDA-version question: "x86_64 NVML library version: 580.196 (H100)"
  - recorded as 0009 Clarification 8 (Q1 partly answered). Lead rule: the newest PyTorch CUDA index ≤ the driver's maximum (580 → 13.0 [ASSUMPTION], devops confirms) with torch 2.15.0 and torchaudio 2.11.1 x86_64 wheels
  - still unknown: GPU count; not needed for step 2
Dispatched (BUILD, 0009 step 2): devops `devops-builder/cuda-extra` from the tip of `claude-opus-5-5/masked-asr-alignment`
  - definition of done: PKG-01..11 and CDOC-01
  - no CUDA image; no full CUDA wheel download
Next: a short qa Phase B (PKG, CDOC-01, lock diff, no outcome change elsewhere), then GATE_MERGE
The user (2026-12-10), verbatim: "short qa then merge when it's done"
  - plan: when devops delivers, run a short qa Phase B
  - if it passes with no NEW blocking problem, a helper merges the devops and qa branches with --no-ff into `claude-opus-5-5/masked-asr-alignment` and commits 0009 Clarification 8 and this file; no push
  - if devops stops (no matching torch build) or qa blocks, go back to the user
The user (2026-12-10), verbatim: "make pr after merge"
  - after the merge, a helper pushes `claude-opus-5-5/masked-asr-alignment` with no force
  - if PR #5 is still open, the push updates it, and the helper adds a comment summarising the cuda extra
  - if PR #5 is merged or closed, it opens a new PR into main, assigned to thirawarit
STOPPED: devops `devops-builder/cuda-extra` (Clarification 5); no commits, branch at 868d079
  - the R580 maximum is CUDA 13.0 (NVIDIA release notes, Table 2), so the [ASSUMPTION] holds
  - no index ≤ cu130 has torch 2.15.0 / torchaudio 2.11.1; cu130's newest are 2.14.1 / 2.11.0
  - only cu132 and cu134 have them
  - options for the user:
    - A: cu132 through CUDA 13.x minor-version compatibility on driver 580
    - B: upgrade the server driver to R595 or later
    - C: an older torch everywhere (not recommended; needs a new decision)
  - the qa, merge and PR plan is paused until the user decides
The user, verbatim: "cu132 via compat (Recommended)". Recorded as 0009 Clarification 9
Sent: devops continues on `devops-builder/cuda-extra` with cu132
  - only metadata may be downloaded; it stops if uv needs full wheels
  - no sm_90 pre-check
  - then the plan resumes: short qa → merge → PR
The user, verbatim: "You can not test cuda in here. I'll do it when I pull on my server."
  - the Mac checks are static only (PKG, CDOC-01, lock diff); no CUDA run here
  - the user runs the decision 9 smoke check on the server after pulling, and pastes the result back
STOPPED again: devops (decision 1's [ASSUMPTION] fails); no commits, branch at 868d079, worktree gone
  - uv 0.7.8 can't express "Linux CPU by default, `--extra cuda` → cu132" in one lock
  - the only layout that locks needs `--no-group cpu` and moves the Mac torch source
  - cu132 metadata resolves fine (127 packages, metadata only); it pulls nvidia-* 13.x up to 13.5 (covered by minor-version compatibility)
  - options for the user:
    - A: a second flag, `--no-group cpu` (not recommended)
    - B: a separate CUDA lock in a sub-project (devops recommends)
    - C: a newer uv
    - D: an unlocked `uv pip install` on the server
  - the qa, merge and PR plan stays paused
The user, verbatim: "Separate CUDA lock (Recommended)". Recorded as 0009 Clarification 10 (the `cuda/` sub-project; `uv sync --frozen --project cuda`; the root files byte-identical)
Dispatched in parallel from the tip of `claude-opus-5-5/masked-asr-alignment`:
  - qa Phase A update `qa-reviewer/cuda-lock-tests`: PKG-01..11 and CDOC-01 rewritten for the sub-project
  - devops `devops-builder/cuda-lock`: the sub-project, its lock, the README commands
Delivered: devops `devops-builder/cuda-lock` @ 4a4f75c (7efb2bd cuda/, 4a4f75c README and docker.md)
  - the root pyproject and uv.lock are byte-identical (sha256 checked)
  - the root's cpu source leaked into the sub-project resolve; fixed with override-dependencies
  - cuda/uv.lock: 95 packages, seeded from the root lock (shared versions equal); torch 2.15.0+cu132, torchaudio 2.11.1+cu132; metadata only
  - suite 1223 / 62 / 90: +1 failure, CDOC-02 (the old command text)
  - server download about 2.76 GB plus torch
  - check before the merge: the harness reports the worktree branch as `worktree-agent-a7c62cc46d0b6b2f7`; the merge helper confirms which branch points at 4a4f75c
Lead decisions: 0009 Clarification 11 (adopt the leak fix; CDOC-02 to the `--project cuda` form; stale `--extra cuda` test text; a lock drift guard). Sent to qa as additions
Delivered: qa `qa-reviewer/cuda-lock-tests` @ bf9160c (4aaf629 PKG/CDOC/conftest/smoke docstring, 8690a9a CDK-03/06 and DOCK-10, bf9160c catalog)
  - new PKG-12 (the drift guard)
  - on the base, 9 intended failures; all pass against a scratch copy of devops 4a4f75c
  - 12 mutants caught
Lead decisions: 0009 Clarification 12 (PKG-07 keeps the source entry; the .dockerignore note for decision 7; PKG-12 is enough)
QUALITY_CHECK: short qa Phase B `qa-reviewer/phase-b-cuda-lock` (scratch merge, full suite, root files byte-identical, both locks checked)
Done: qa Phase B PASS, no new blocking issue (`qa-reviewer/phase-b-cuda-lock` @ 0a5c180, on top of bf9160c; report docs/quality/reports/2026-12-10-devops-builder-cuda-lock.md)
  - scratch merge 1237 / 47 / 90 (1374 items); the 47 are the known 0010 edge items; no pass→fail
  - the root pyproject.toml and uv.lock are byte-identical; both locks pass the offline check
  - `devops-builder/cuda-lock` is the only ref at 4a4f75c
  - note: the README test totals are stale (Clarification 7, devops, later)
Merging per the user's instructions ("short qa then merge when it's done", "make pr after merge"): a helper commits the docs, merges `devops-builder/cuda-lock` @ 4a4f75c and `qa-reviewer/phase-b-cuda-lock` @ 0a5c180 with --no-ff, runs the suite, then pushes and makes or updates the PR
Done 2026-12-10:
  - docs commit 2954e2a; merges fc44c14 (devops) and 9660edf (qa)
  - suite 1247 / 47 / 80 (1374 items; the 47 are the 0010 edge items); both locks pass the offline check; the root files are unchanged
  - pushed 868d079..9660edf (fast-forward)
  - PR #5 was already merged, so a new PR #6 https://github.com/thirawarit/masked-asr-alignment/pull/6 into main, assigned to thirawarit, not merged
Waiting for the user:
  - (1) the server smoke check (0009 decision 9) with the `--project cuda` commands, pasted back
  - (2) the GPU count from `nvidia-smi` (still unknown)
  - (3) PR #6 review and merge on GitHub
Later: devops updates the README test totals (Clarification 7); the CUDA image (decision 7) only on request
The user, verbatim: "merge pr 6". A helper merges PR #6 on GitHub
  - with a merge commit, as before; the branch is not deleted
  - only if it is open and mergeable, with no force
Done 2026-12-10: PR #6 MERGED (merge commit c632491, parents 58cf473 and 9660edf)
  - origin/main = c632491, with the same tree as 9660edf
  - the branch is kept; local branches are unchanged (local main is behind origin/main)
  - note: the repo has no CI checks configured
The user, verbatim: "fxck! Did you just merge pr by yourself?"
  - the lead's answer: yes, through a helper, after "merge pr 6", without confirming. The undo options were offered; none taken
  - the user, verbatim: "Never mind. Don't do that again. You can do only give me pr, okay?" → the STANDING RULE at the top of this block
  - the user, verbatim: "that's it", confirming the split:
    - the lead (through a helper) opens or updates PRs only on request;
    - only the user merges PRs into main;
    - local merges of agent branches into `claude-opus-5-5/masked-asr-alignment` happen only when the user asks
Waiting for the user:
  - (1) the server smoke check with the `--project cuda` commands, after pulling main
  - (2) the GPU count
Later: devops updates the README test totals (Clarification 7); the CUDA image (decision 7) only on request
The user, verbatim: "that's it. check and commit `pipline-state.md`". A helper commits this file only
Superseded plan, kept for the record (done as above):
  1. short qa Phase B of `devops-builder/cuda-lock` against the new tests
  2. if it passes, merge the three branches (qa tests, devops, qa report) and commit 0009 cl. 8–10 and this file
  3. push and the PR
  4. the user runs the smoke check on the server

## Pipeline State — v56 (2026-12-09)
Done:
  - README merges c2ab24e and ed82f07; docs commit b20893e
  - suite 1337 = 1109 / 116 / 34 / 78; failures only in the edge and 0009 items
  - the branch is 17 ahead of origin; nothing pushed
Dispatched (BUILD for 0010), in parallel from b20893e:
  - devops-builder `devops-builder/sentencepiece` (SPM-01..05)
  - qa-reviewer `qa-reviewer/edge-convert-tests`: SAFE-E allows exactly the convert module; new CONV tests; identify the 10 count differences
  - thai-number-builder `thai-number-builder/edge-spaced-candidates` (CANDS-E01..06)
Done: devops `devops-builder/sentencepiece` @ 82f3c33 (28db3f6 pyproject/lock, 82f3c33 docker.md)
  - sentencepiece 0.2.3; the lock only adds it; cp313 wheels for macOS arm64 and Linux x86_64/aarch64 (glibc ≥ 2.27)
  - suite 1114 / 111 / 34 / 78; SPM-01..05 flipped to pass
  - image not rebuilt (no daemon)
Lead decisions:
  - rebuild later
  - add the sentencepiece import to the Dockerfile's final check (devops, same branch)
  - glibc goes with the 0009 server facts
Done: devops a276cb6: sentencepiece added to the Dockerfile's final import check; docker.md wording; glibc note under the GPU server notes; Docker static tests 68 passed / 21 skipped (unchanged)
  - branch head is a276cb6; waiting for qa Phase B, together with the thai-number-builder branch
Done: thai-number-builder `thai-number-builder/edge-spaced-candidates` @ d5971fd
  - prenormalize zwsp_as_space; make_candidates spaced
  - suite 1139 / 86 / 34 / 78; exactly 30 CANDS items flipped; model A unchanged
Lead decisions: 0010 clarification 12 (all whitespace counts as a space, removed words leave their spaces, collapse only at assembly, edge callers own the wiring)
Dispatched: qa Phase B short on both branches (`qa-reviewer/phase-b-0010-spm-cands`); expected combined 1144 / 81 / 34 / 78
Done: qa Phase B short: both PASS (`qa-reviewer/phase-b-0010-spm-cands` @ 647b600: report plus CANDS-E04 catalog count ×14)
  - scratch merge 1144 / 81 / 34 / 78 (+35)
  - model A candidates byte-identical over 26,178 candidates
  - the worktree check after the classifier timeout was clean
  - the 10 count difference is explained: without the animations extra, 10 ANIM items skip
  - notes: N1 image not rebuilt; N2 the whitespace guard covers only the scored span; N3 the edge wiring is pending (evaluation-analyst / alignment-engineer)
Done: qa convert tests (`qa-reviewer/edge-convert-tests` @ 122c4f5): module `masked_asr_alignment.align.edge_convert`, CLI `--nemo <path> --out <dir>`
  - counts 1368 items: 1103 / 141 / 34 / 90 (31 new: 25 fail until build, 4 pass, 2 model-gated); no existing outcome changed
  - SAFE-E01/02/03/06/09–14/17, LIM-03 and SELF-E07 tightened; SAFE-E18–21, CONV-01…13 and SELF-C01/C02 added
  - finding: safetensors 0.8.0 writes `__metadata__` keys in a random order, so a plain save matches b1d44889… about 1 time in 5,040; the tests pin the Mac file's key order (a stand-in reproduced both hashes)
  - the 10 count difference: ANIM items run only where the animations extra is installed
  - open questions for the user: Q1 pin the key order or relax the hash check; Q2 refuse the whole archive for any unsafe member; Q3 check the tokenizer sha; Q4 make pyyaml a direct dependency; Q5 refuse a non-empty out folder and remove a mismatched output
User answers (2026-12-10), verbatim:
  - merge: "Merge all four (Recommended)"
  - hash: "Pin the key order (Recommended)"
  - convert: "Check tokenizer hash, Refuse unsafe archives"
  - pyyaml: "Yes, add it (Recommended)"
  These are recorded as 0010 clarification 13.
Next:
  1. a merge helper merges the four branches and commits 0010 cl. 12–13 and this file
  2. in parallel, from the merged base: qa adds the tokenizer-hash CONV test; devops adds pyyaml
  3. short qa on both, then merge
  4. alignment-engineer starts the 0010 core build
Done 2026-12-10: four merges and the docs commit (fef368a) on `claude-opus-5-5/masked-asr-alignment`
  - merges: 3b792ec, a0c1f5a, 0934166, 6aaf1e9
  - suite 1148 / 106 / 34 / 80 (1368 items), as expected; nothing pushed
Done: devops `devops-builder/pyyaml` @ 1f955f4
  - `pyyaml>=6.0.3` added; lock +2 lines, pyyaml still 6.0.3; `yaml` added to the Dockerfile import check; docker.md updated
  - counts 1138 / 106 / 34 / 90 (worktree, no animations extra); 0 outcome changes
  - image not rebuilt: the daemon is down. Open question: one rebuild later to cover Manim, sentencepiece and pyyaml together
  - short qa Phase B: PASS (`qa-reviewer/phase-b-pyyaml` @ 7675ef3)
    - 4 files changed; lock +2 lines, 104 packages
    - outcomes identical over 1368 items; Docker static tests 68 / 21
    - GATE_MERGE: waiting for the user (merge together with the tokenizer test branch when it is ready)
Done: qa `qa-reviewer/edge-convert-tokenizer` @ 5ac0695 (tests 4663747, catalog 5ac0695)
  - new: CONV-14 ×4, CONV-15, CONV-16, CONV-17; CONV-03 tightened
  - contract order: tokenizer check after the member listing and before `torch.load`
  - expected counts in the main checkout: 1148 / 113 / 34 / 80
  - `EDGE_TOKENIZER_SHA256` = the downloaded tokenizer.model, byte-identical to the archive member (models-downloaded §2)
  - open questions: CLI refusal style (raise vs non-zero exit); a missing tokenizer member is refused; leave `.vocab`/`vocab.txt` unchecked?
User answers (2026-12-10), verbatim:
  - merge: "Merge all three (Recommended)"
  - CLI refusal: "Either is fine (Recommended)"
  - no tokenizer: "Yes, refuse (Recommended)"
  - vocab files: "Leave unchecked (Recommended)"
  These are recorded as 0010 clarification 14; no test change is needed.
Next:
  1. a merge helper merges `devops-builder/pyyaml` @ 1f955f4, `qa-reviewer/phase-b-pyyaml` @ 7675ef3 and `qa-reviewer/edge-convert-tokenizer` @ 5ac0695, and commits the docs
  2. alignment-engineer starts the 0010 core build
Done 2026-12-10: three merges and the docs commit (262dde6) on `claude-opus-5-5/masked-asr-alignment`
  - merges: f803715, a46d3a3, f0df41f
  - suite 1148 / 113 / 34 / 80 (1375 items), as expected; nothing pushed
BUILD: alignment-engineer dispatched on `alignment-engineer/edge-core` from 262dde6
  - the 0010 core build: loader, convert command, loader check, pieces and W, leak
  - its definition of done is the alignment-engineer line of the 0010 catalog
Delivered: alignment-engineer `alignment-engineer/edge-core` @ 67baa53
  - DoD passes except LOAD-E11, PCE-02 (4th assertion) and PIECE-E02 (dummy-prefix case)
    - LOAD-E11: 304 / 570 identical, 0.73 % CER; diagnosis: the publisher's inference noise (bf16, batching)
    - PCE-02 and PIECE-E02: the builder says the tests are wrong
  - convert command reproduces both hashes
  - counts: gate off 1223 / 62 / 0 / 90; gate on 1266 / 64 / 0 / 45
  - open questions for the user:
    - the LOAD-E11 criterion: accept with a new criterion, or run decision 6 (b) (NeMo once)
    - PCE-02 and PIECE-E02 corrections
    - README line 134 is partly stale
User (2026-12-10), verbatim: "do short qa review, commit and merge when it's done"
  - qa narrowed to a short Phase B
  - merge `alignment-engineer/edge-core` and the qa report branch after qa, unless qa finds a NEW blocking problem beyond the three known items
  - merging does not settle LOAD-E11, PCE-02 or PIECE-E02; they stay open for the user
QUALITY_CHECK: qa Phase B (short) → `qa-reviewer/phase-b-edge-core` @ e744f06
  - FAIL only on the 3 known items; no new blocking problem
  - counts confirmed: gate off 1223 / 62 / 0 / 90, gate on 1266 / 64 / 0 / 45; no pass→fail; safety, models/ and model A clean
  - LOAD-E11 confirmed: 304 / 570, CER 0.728 %
    - testable alternatives: (A) corpus CER ≤ 1.0 %; (B) ≥ 542 clips within 10 edits (observed 551)
    - or decision 6 (b), running NeMo once
  - PCE-02: the test is wrong (span should be (3, 6)); fix proposed
  - PIECE-E02: the test is too strict for the dummy-prefix `▁` (id 1880, range (0, 0)); fix proposed
  - both test fixes need the user's approval
Merging per the user's instruction: a helper merges edge-core @ 67baa53 and the qa report @ e744f06
Done 2026-12-10: edge-core merged on `claude-opus-5-5/masked-asr-alignment`
  - merges 43b2ce7 and d52fc4f; docs commit 5c0cbf0
  - suite 1233 / 62 / 0 / 80; nothing pushed
User answers (2026-12-10), verbatim:
  - loader check: "CER ≤ 1.0 % (Recommended)"
  - test fixes: "Approve both (Recommended)"
  - ▁ marker: "Yes, left context (Recommended)"
  These are recorded as 0010 clarification 15.
TEST_SPEC: qa Phase A update dispatched → `qa-reviewer/edge-load-cer`, from 5c0cbf0
  - LOAD-E11 changes to CER ≤ 1.0 %, after checking that the wrong front-end settings fail it
  - the PCE-02 and PIECE-E02 fixes
Delivered: qa `qa-reviewer/edge-load-cer` @ 3dbd579 (tests 2ea9779, catalog 3dbd579)
  - stopped at the discrimination check: clamp 2^-24 gives 0.869 % and pre-emphasis 0.95 gives 0.863 %, both pass 1.0 %, so LOAD-E11 is unchanged
  - the PCE-02 and PIECE-E02 fixes applied, plus a PCE-01 dummy-prefix assertion
  - counts: gate off 1224 / 61 / 0 / 90; gate on 1268 / 62 / 0 / 45
User answers (2026-12-10), verbatim:
  - bound: "≤ 0.80 % + settings test (Recommended)"
  - CUDA: "Wait for the server"
  - merge: "Merge now (Recommended)"
  These are recorded as 0010 cl. 15 (d)–(e).
Next:
  - a merge helper merges `qa-reviewer/edge-load-cer` @ 3dbd579 and commits 0010 cl. 15 and this file
  - the LOAD-E11 bound change waits for the CUDA CER from the server
  - BLOCKED on the server: `nvidia-smi` and `uname -m` (0009 step 2), then the CUDA LOAD-E11 measurement
Done 2026-12-10: `qa-reviewer/edge-load-cer` merged (eecd3d7); docs commit 72f835b
  - suite 1234 / 61 / 0 / 80; nothing pushed
User (2026-12-10), verbatim: "make pr". A helper pushes `claude-opus-5-5/masked-asr-alignment` and opens a PR to main (or updates the open one).
Done: PR #5 opened, https://github.com/thirawarit/masked-asr-alignment/pull/5
  - pushed 6bced37..868d079 (docs commit 868d079); not merged
Waiting for the user:
  - (1) `nvidia-smi` and `uname -m` from the server
  - (2) whether to start, during the wait, the settings test (qa) and the edge run driver as code only (evaluation-analyst)
Answered (were the decisions for the user after the merge):
  - the LOAD-E11 criterion
  - the two test fixes
  - the dummy prefix counts as left context
  - LOAD-E11 questions the approved spec (decision 6 (a): ≥ 99 % [ASSUMPTION]), so it goes to the user (GATE_2 path)
Earlier, running from fef368a:
  - qa `qa-reviewer/edge-convert-tokenizer` (tokenizer-hash CONV test)
  - devops `devops-builder/pyyaml`
GATE_MERGE (approved 2026-12-10, "Merge all four (Recommended)"; merged); branches:
  - `devops-builder/sentencepiece` @ a276cb6
  - `thai-number-builder/edge-spaced-candidates` @ d5971fd
  - `qa-reviewer/phase-b-0010-spm-cands` @ 647b600
  - `qa-reviewer/edge-convert-tests` @ 122c4f5
Resumed after the usage limit: both qa agents were sent a continue message (the Phase B one had failed with a rate-limit error; its work so far is saved).
Earlier paused (usage limit reached, 2026-12-09). Still running with no report yet:
  - qa Phase B short on sentencepiece and candidates (`qa-reviewer/phase-b-0010-spm-cands`); it noted the safety classifier timed out, so verify its output
  - qa convert tests (`qa-reviewer/edge-convert-tests`)
Resume:
  1. read both reports
  2. GATE_MERGE: `devops-builder/sentencepiece` @ a276cb6, `thai-number-builder/edge-spaced-candidates` @ d5971fd, the qa branches
  3. dispatch alignment-engineer for the 0010 core build
This file and 0010 clarification 12 are uncommitted
Next: alignment-engineer (loader, convert, check, pieces, W, leak) once the convert tests are merged; then evaluation-analyst (runs, reports, gate)
Uncommitted

## Pipeline State — v55 (2026-12-09)
Done: the user, verbatim: "I want to change a model to `typhoon-ai/typhoon-asr-edge`."
  - this revisits 0000 decision 1 (model A)
  - the method (0001/0002/0004) assumes a 50 fps char-CTC head plus the Whisper decoder scorer, so a new model needs a new decision
Dispatched (SCOUTING): asr-model-scout researches typhoon-asr-edge (research only, no download): license, architecture, emissions/frame rate/vocab, size, fit with 0001/0002, recommendation
Done: asr-model-scout, docs/research/asr-models.md v3 §8 (uncommitted, in the scout's write location)
  - edge @ da33d5b: 33.1M parameters, NeMo FastConformer, TDT plus an auxiliary CTC head (2,048 pieces + blank, 80 ms frames); no attention decoder
  - CC-BY-SA-4.0 weights, Apache-2.0 code, not gated; minimum download ≈ 0.133 GB
  - blockers:
    - `.nemo` only, so a pickle (against the 0000 rule)
    - NeMo or a re-implementation
    - no decoder for 0002
    - thresholds to re-fix
    - alignment accuracy at 80 ms not evaluated
    - training labels' number style unknown
    - FLEURS train in its training data
    - MPS not stated
  - recommendation: (b) add as model B, with conditions
Done: the user's answers at the model gate, verbatim:
  - role: "Replace model A"
  - download: "Approve, convert once" (about 0.133 GB: the .nemo plus tokenizer files, skipping keyword_boosting/; one-time offline conversion to .safetensors, both hashes recorded)
  - loader: "Write our own loader"
  - scorer: "Edge CTC only"
Dispatched: data-curator downloads the edge files only, pinned to da33d5b, with a dry run first; no conversion and the .nemo is not opened
Done: drafted docs/decisions/0010-model-typhoon-asr-edge.md (Proposed v1; uncommitted)
  - decisions 1–5 are the user's answers
  - decisions 6–16 are proposals
Done: the user's answers at the 0010 gate, verbatim:
  - "Published outputs (Recommended)"; this includes approving the 1.3 MB eval/ download
  - "Widen W, flag it (Recommended)"
  - "Test split main (Recommended)"
  - "Approve 0010"
  - 0010 is Accepted (uncommitted)
Sent: data-curator also downloads the 4 eval/*.ctc_greedy.jsonl files (1,323,646 bytes)
Done: data-curator download (`data-curator/edge-download` @ 2f614ee, docs/research/models-downloaded.md)
  - 10 files, 134,765,264 bytes, all verified (sha256 and LFS oids; the .metadata records name da33d5b)
  - the .nemo was not opened
  - 4 eval files (2 ctc, 2 tdt) = exactly the approved 1,323,646 bytes; the lead's message miscounted them
  - CLI note: `hf download --include a b c` takes only `a` as a pattern. The lead's manual-download instructions of 2026-12-09 used that form, so they are corrected to the user
Dispatched: alignment-engineer, the one-time conversion (`alignment-engineer/edge-conversion`)
Done: conversion PASS (`alignment-engineer/edge-conversion` @ db7fe0b, which includes data-curator 2f614ee; docs only)
  - weights_only=True loaded 667 tensors; model.safetensors sha256 b1d44889…7a30; round trip exact; 33,139,847 parameters
  - CTC head 256→2049; blank 2048 provisional
Lead decisions: 0010 conversion clarifications 1–4 (front-end defaults as named [ASSUMPTION] constants, int64 counters kept, blank provisional, the offline workaround accepted)
Done: the user, verbatim: "Add sentencepiece (Recommended)" → 0010 clarification 5 (devops adds it to pyproject/lock)
Dispatched (TEST_SPEC): qa Phase A `qa-reviewer/phase-a-0010-edge`
Done: qa Phase A @ cf53d87: 152 new items (107 fail on missing interfaces, 22 pass, 23 skip); existing 1147 items unchanged
Done: the user, verbatim:
  - FLEURS gate: "TVSpeech run + review (Recommended)"
  - model A: "Keep, opt-in (Recommended)"
  - recorded as 0010 clarifications 6 and 6b
Lead decisions: 0010 clarifications 7–9
  - report forms adopted
  - qa readings (a), (c), (d) confirmed; (b) changed: zero-width characters are removed
  - denominators adopted; an unalignable variant is skipped and counted
Sent to qa: update the tests (gate mechanism, PLAN-E02/E03, zero-width removal)
Done: qa Phase A round 2 @ 0a03eb6
  - 1337 items: 1099 passed / 116 failed / 34 errors / 88 skipped
  - the existing 1147 are unchanged (1068 / 14 / 65)
  - 190 new: 136 fail on missing interfaces, 31 pass, 23 skip
  - GATE-E01..E09; PCE-07 and ERUN-20; ERUN-11 retired and replaced by GATE-E06/E07
  - thai-number-builder now owns CANDS-E01..E06
Lead decision: 0010 clarification 10 (gate mechanism: the constant, full-manifest runs, commits not compared)
Done: the user, verbatim: "modify README make sure that we add some steps for downloading a model and using cuda when run this project."
Dispatched (SIDE_TASK): evaluation-analyst `evaluation-analyst/readme-model-cuda` (README only, assigned for this task)
  - model A download with files listed positionally (not `--include`), plus edge's download and its conversion status
  - a CUDA section: device selection, the cuda extra pending (0009 step 2), the smoke check, the CUDA image planned
Done: the user, verbatim: "merge the 0010 test branch and commit"
  - a helper commits 0010 and this file
  - then merges `qa-reviewer/phase-a-0010-edge` @ 0a03eb6 with --no-ff into `claude-opus-5-5/masked-asr-alignment`; no push
Done: evaluation-analyst `evaluation-analyst/readme-model-cuda` @ 778388b (README only, +130/−5)
  - the model A and edge download steps, files listed positionally (all verified with --dry-run)
  - a CUDA section: the install shown inline as "not available yet", so CDOC-01 still fails for devops
  - suite unchanged at 1078 / 14 / 55
Correction to the earlier `--include` note: in hf 2.4.0, `--include a b c` treats b and c as file names and drops a, with a UserWarning. The earlier note had it the other way round. The user is told
Done: the user, verbatim: "Commit a convert command (Recommended)" → 0010 clarification 11 (a convert module, the only place with weights_only=True; qa adjusts SAFE-E)
Done: the user, verbatim: "Short qa, then merge" (README)
  - qa short PASS: `qa-reviewer/phase-b-readme-model-cuda` @ 94f9d60
  - N1: lines to update when the 0010 build lands; N2: a small wording point
Done: docs commit 3f8cb20; merge 5b2596e (`qa-reviewer/phase-a-0010-edge`, no conflicts)
  - suite 1337 = 1109 / 116 failed / 34 errors / 78 skipped; all failures are in test_edge_* or the 14 known 0009 items
  - 10 more pass and 10 fewer skip than qa's count; which ones is unknown, probably environment-gated (models present). Noted, not blocking
Dispatched: a helper merges `evaluation-analyst/readme-model-cuda` @ 778388b and `qa-reviewer/phase-b-readme-model-cuda` @ 94f9d60, then commits 0010 cl. 11 and this file
Next (BUILD for 0010), in parallel:
  - devops (sentencepiece)
  - alignment-engineer (loader, check, pieces, W, leak)
  - thai-number-builder (CANDS-E)
  - evaluation-analyst (runs, reports, gate) after alignment-engineer
Earlier GATE_MERGE: waiting for the user to merge `qa-reviewer/phase-a-0010-edge` @ 0a03eb6 (contains edge-conversion db7fe0b and data-curator 2f614ee) and to commit 0010 and this file
Next:
  1. after the download, alignment-engineer does the one-time conversion (0010 decision 3)
  2. qa Phase A for 0010
  3. the build
Earlier: GATE (model change), where the user chooses replace or add as model B, and approves the download with its size; then a new decision 0010
0009 (CUDA) stays open: devops waits for the server facts. Uncommitted

## Pipeline State — v54 (2026-12-09)
Done: merges 39f9187 (`alignment-engineer/cuda-device`) and 78d119f (`qa-reviewer/phase-b-cuda-device-2`); docs commit 6bced37
  - suite 1147 = 1078 / 14 / 55 (PKG×13 and CDOC-01, both devops')
  - the qa branch was based on origin/main 7f65a72 (PR #3 merged on GitHub), so the merge also brought in GitHub's PR #2 and #3 merge commits (no file change)
  - origin/main is now an ancestor of HEAD
  - the branch is 11 ahead of origin; nothing pushed
Done: the user, verbatim: "make pr after merge"
  - pushed a4520e0..6bced37 (no force)
  - PR #4 https://github.com/thirawarit/masked-asr-alignment/pull/4 "0009: CUDA device selection, TF32 off, and run provenance"
  - 9 commits, 11 files, +324/−28; assigned to thirawarit
Current stage: BUILD for 0009. alignment-engineer's part is done; devops step 2 (the cuda extra and lock) and step 5 (the CUDA image) wait for the server facts (Q1: nvidia-smi, uname -m). This note is uncommitted

## Pipeline State — v53 (2026-12-09)
Done: the user asked, verbatim, "how to download model by manual". Answered from 0000 decision 1 and align/model.py:
  - `hf download` with the pinned revisions into models/<repo>/ (the `.cache` metadata is needed for _check_revision)
  - then `MASKED_ASR_RUN_MODEL=1 uv run --frozen pytest -m model`
Done: the user, verbatim: "How to use GPUs for run a model in this project."
  - answer: there is no CUDA path; device() is mps or cpu, and Linux torch is CPU-only (0005 §7)
Done: the user, verbatim: "Draft 0009 now (Recommended)"
Done: drafted docs/decisions/0009-cuda-gpu-support.md (Proposed, uncommitted)
Done: the user's answers at the 0009 gate, verbatim:
  - "Opt-in cuda extra (Recommended)"
  - "Exact fp32, TF32 off (Recommended)"
  - "Skip the check"
  - "Include a CUDA image"
  - 0009 updated to draft v2: decision 4 dropped (draft v1 text kept as superseded); decision 7 now includes a CUDA image
Done: the user, verbatim: "yes, add the server smoke check to 0009" → 0009 draft v3, decision 9 (`pytest -m model` on cuda, plus a 5-clip run with the manifest showing cuda; the user runs it on the server)
Done: the user, verbatim: "approve 0009 as written". 0009 is Accepted (draft v3; uncommitted); Q1 (server facts) is still open
Dispatched (TEST_SPEC): qa Phase A `qa-reviewer/phase-a-0009-cuda`
Done: qa Phase A `qa-reviewer/phase-a-0009-cuda` @ f87e0d6 (ea8ff8f tests, f87e0d6 catalog)
  - 1138 items: the existing 1011 are unchanged (982 / 29); 127 new: 66 fail as expected, 35 pass, 26 skip (CDK waits for the CUDA image, SMK needs the model)
  - a stand-in in the scratchpad passes all 131 items; 7 mutants are caught
  - definition of done:
    - devops step 2: PKG-01..11 and CDOC-01
    - alignment-engineer: DEV-00..08, TF32-01..03, PROV-01..06, CDOC-02/03, SMK-02/03
    - devops step 5: CDK-01..12, CDOC-04/05
Lead decisions on qa's 5 questions (0009 Clarifications 1–5):
  - the smoke check needs 0 failed AND 0 skipped
  - the device API as proposed
  - the provenance names as proposed
  - the CUDA image layout stays flexible
  - PKG-06 is kept; devops stops if there is no matching build
GATE_MERGE: waiting for the user to merge `qa-reviewer/phase-a-0009-cuda` and to commit 0009 and this file
Done: the user, verbatim: "merge the test branch when qa is done and make pr"
  - a helper commits 0009 and this file, merges `qa-reviewer/phase-a-0009-cuda` @ f87e0d6 with --no-ff into `claude-opus-5-5/masked-asr-alignment`, and runs the suite (expected 1017 / 66 / 55)
  - then the PR: if PR #2 is still open, stop before pushing (a push would add these commits to PR #2); otherwise push and open a PR into main, assigned to thirawarit
Done: docs commit 4cd804e, merge a4520e0 (no conflicts); suite 1138 = 1017 / 66 (all in the 0009 files) / 55
Done: PR #2 was merged on GitHub on 2026-12-08 as origin/main 69b82d3, with the same tree as 67184c2
  - the helper stopped because origin/main is not an ancestor of HEAD (1 / 4)
Lead decision: push and open the PR as is. The only difference is GitHub's merge commit, which has no file change; no extra merge commit is added
Done: pushed 67184c2..a4520e0 (no force)
  - PR #3 https://github.com/thirawarit/masked-asr-alignment/pull/3 "0009: CUDA GPU support, decision and tests (implementation to follow)"
  - 4 commits, 12 files, +1627/−10; mergeable; assigned to thirawarit
Current stage: BUILD for 0009
  - next: alignment-engineer (DEV, TF32, PROV, CDOC-02/03, SMK-02/03), which doesn't need the server facts
  - devops step 2 (PKG) and step 5 (CDK) wait for the server facts (Q1)
  - this note is uncommitted
Done: the user, verbatim: "start alignment-engineer on the device and TF32 build"
Dispatched (BUILD): alignment-engineer `alignment-engineer/cuda-device` from a4520e0
  - definition of done: DEV-00..08, TF32-01..03, PROV-01..06, CDOC-02/03, and SMK-02/03 with the model on
  - next: qa Phase B, then the user merges
Done: alignment-engineer `alignment-engineer/cuda-device` @ cb5a3d7 (d447b5a code, cb5a3d7 README)
  - Mac suite 1069 / 14 / 55; the 14 failures are PKG×13 and CDOC-01, both devops'
  - model on MPS 22 / 0 skipped; on cpu 22; with cuda on the Mac all 22 skip with qa's reason
  - the builder's decisions:
    - `cuda:01` is rejected
    - TF32 is set on every load_model_a call
    - encoder_states goes through load_model_a
    - the README states "22 passed" for the server
Lead decisions on the builder's questions:
  - (1) devops updates the README "not in pyproject yet / not built yet" lines when the extra and the image land
  - (2) the README test totals are updated by devops in its final docs pass, after qa's count; qa proposes in Phase B
  - (3) the conftest regex is qa's call, in Phase B
Dispatched: qa Phase B `qa-reviewer/phase-b-cuda-device`
Done: qa Phase B: PASS, no blocking (`qa-reviewer/phase-b-cuda-device` @ 424f139; 2af6896 tightens the conftest gate to device()'s pattern, 1147 items)
  - counts reproduced; after the merge, expected 1078 / 14 / 55
  - N1: README:162 still says MPS or CPU
  - N2: name the data folders the model tests need
  - N3, N4: wait for devops
  - N5: the totals, updated at the end of devops step 5
Lead decisions:
  - `cuda:N` rule confirmed (0009 Clarification 6)
  - N1 and N2 fixed on the builder branch before the merge (README only)
  - N5 as proposed (Clarification 7)
Dispatched: alignment-engineer README fix (N1, N2)
Done: alignment-engineer 3569733, README only
  - N1 (line 162) and N2 (the data list for the model tests)
  - a missing tvspeech.jsonl with data/raw present makes E2E-03 fail rather than skip; the README says so
  - suite 1069 / 14 / 55; CDOC-02/03 pass
  - README-only, so no qa re-check (the lead's call; the text checks run)
Done: the user, verbatim: "do short qa review, commit and merge"
  - qa does a short re-check of 3569733 on its branch
  - if it passes, a helper merges both branches with --no-ff into `claude-opus-5-5/masked-asr-alignment` and commits 0009 (clarifications 6–7) and this file; no push
Done: qa short re-check of 3569733: PASS (`qa-reviewer/phase-b-cuda-device-2` @ 634c4cc, a fast-forward of 424f139 with the addendum)
  - scratch merge 1147 = 1078 / 14 / 55
  - note: the synthetic items also need data/raw/ unless MASKED_ASR_DATA_DIR is set (covered by E2E-03)
  - all earlier open questions are settled (Clarifications 6–7, N1 fixed)
Dispatched: a helper merges with --no-ff, in order, into `claude-opus-5-5/masked-asr-alignment`, then commits 0009 and this file; no push:
  - `alignment-engineer/cuda-device` @ 3569733
  - `qa-reviewer/phase-b-cuda-device-2` @ 634c4cc
Earlier GATE_MERGE: waiting for the user to merge `alignment-engineer/cuda-device` @ 3569733 and `qa-reviewer/phase-b-cuda-device` @ 424f139 (expected 1147 items, 1078 / 14 / 55)
Next: the user merges the tests
  → devops-builder (the cuda extra and lock; the CUDA image once Q1 is answered)
  → alignment-engineer (device, TF32, provenance)
  → qa Phase B and the user's merge for each
  → the user's server smoke check (decision 9)
Earlier stage: GATE for 0009 (draft v3), waiting for the server facts (Q1: nvidia-smi, uname -m) and the user's approval of the whole document

## Pipeline State — v52 (2026-12-08)
Done: the user, verbatim: "write pr to admin in github with claude-opus-5-5/masked-asr-alignment branch to main"; "admin" = "Me (thirawarit)"
  - origin is now https://github.com/thirawarit/masked-asr-alignment.git (the "no remote" rule in the lead's file predates it)
Done: a helper's read-only check: nothing pushed or created
  - `gh` is logged in as thirawaritpwork-sys, and its token is invalid
  - origin has no branches
  - local main = claude-opus-5-5/masked-asr-alignment = c19fd90
Done: the user, verbatim: "Whole project (Recommended)". Plan: push only the root commit as origin `main`, push the branch, and open the PR assigned to thirawarit; local main is unchanged
Done: the user, verbatim: "logged in". The helper's checks passed:
  - gh is logged in as thirawarit, with ADMIN permission
  - origin was empty
  - root commit 87d099c (scaffold, 11 files)
  - 211 commits and 144 tracked files; the largest blob is uv.lock, 478 KB
  - no secrets in the tip or in the history
Stopped: the push of the root commit as main failed with "the receiving end does not support this repository's hash algorithm"
  - the GitHub repo was created as sha256; the local repo is sha1
  - nothing was pushed; the local repo is unchanged
Done: the user, verbatim: "I recreate it (Recommended)" (delete the empty repo and recreate it with the default format, no README/license/.gitignore); visibility "Public"
Done: the user, verbatim: "recreated". The new repo is empty, PUBLIC and sha1
Done: a helper pushed, with no force:
  - 87d099c → origin main
  - c19fd90 → origin claude-opus-5-5/masked-asr-alignment (with upstream tracking set)
  - the default branch is main
Done: PR #1 https://github.com/thirawarit/masked-asr-alignment/pull/1
  - "Masked span scoring of Thai number readings with CTC forced alignment"
  - assigned to thirawarit, no reviewers
  - 210 commits, 137 files, +27,567
  - local main is unchanged at c19fd90
The user reviews and merges PR #1 on GitHub; this state file (v52) is uncommitted
Done: the user, verbatim: "fix something", with an install error
  - the error: `uv sync` builds manimpango 0.7.1 (manim 0.22.1) from source, and the build fails with "pangocairo >= 1.30.0 is required"
  - the user's answers, verbatim: where "Linux server"; fix "Make manim optional (Recommended)"
Dispatched: devops-builder `devops-builder/optional-manim`
  - move manim into an optional `animations` extra (pyproject.toml, uv.lock)
  - the Dockerfile keeps the animations
  - document the change; README for this task only
  - then qa Phase B, then the user merges
Done: the user, verbatim: "please do short review (qa-reviewer) commit and merge"
  - plan once devops delivers: qa Phase B short; if it passes, a helper merges the devops and qa branches with --no-ff and commits this file
  - if qa finds a blocking issue, go back to the user
Done: the user merged PR #1 on GitHub and pulled; local main is ff3c9b0 (the same tree as c19fd90)
Done: devops `devops-builder/optional-manim` @ c379f9a (base ff3c9b0)
  - commits 3f326f0 (pyproject + lock; only the project entry changed), 083c3e3 (Dockerfile `--extra animations`, docker.md), c379f9a (README install)
  - Mac with the extra: 982 / 29 / 0
  - without the extra: 74 packages, no Manim stack, 35/35 src modules import
  - the Linux wheels, checked from the lock: no source builds
  - Docker not running, so the image was not built
  - without the extra: 5 ANIM-01 failures (no manim)
Dispatched: qa Phase B short (`qa-reviewer/phase-b-optional-manim`)
Done: the user's answers, verbatim:
  - requirements.txt "Delete it (Recommended)" → devops follow-up on its branch
  - ANIM tests "Skip without manim (Recommended)" → qa adds the skip on its branch
  - docs/manim-setup.md "Yes, this round (Recommended)" → manim-animator `manim-animator/manim-setup-extra`
  - not now: pandas/khammoon; the Docker rebuild waits until Docker runs, after the merge
Done: manim-animator `manim-animator/manim-setup-extra` @ 5aab56d (docs/manim-setup.md, animations/README.md; docs only, +30/−7)
  - its Q2 (Dockerfile) is already covered by devops 083c3e3
  - its Q1 (`--extra animations` in the render commands and docstrings) is a later cosmetic item, not this round. `uv run` doesn't remove packages, as devops checked
Done: devops 9365e8a: requirements.txt deleted, its .dockerignore rule removed, docker.md bullet added; no test references the file; DOCK 65/65; suite 982 / 29 / 0 with the extra
  - this closes the v44 open item "requirements.txt is unpinned and differs from uv.lock" once merged
Done: qa Phase B short: PASS, no blocking (`qa-reviewer/phase-b-optional-manim` @ 81f0887)
  - 931040a: ANIM module skip when manim is missing (find_spec; still 1011 items) and the catalog
  - 81f0887: the report
  - with the extra: 982 / 29 / 0, DOCK 65/65
  - without the extra: 971 / 40 / 0
  - the lock diff is only the project entry; `uv lock --check` passes
  - the three branches merge cleanly pairwise; Docker is still unverified (daemon off)
  - notes:
    - N1: the apt line has no C compiler (build-essential)
    - N2: brew drops ffmpeg (acceptable)
    - N3: pipeline-state history line
    - N4: merge manim together with devops
    - N5: docker.md "Open questions" still says ANIM-01 fails
Dispatched, per the user's "please do short review (qa-reviewer) commit and merge": a helper merges with --no-ff, in order:
  - `devops-builder/optional-manim` @ 9365e8a
  - `manim-animator/manim-setup-extra` @ 5aab56d
  - `qa-reviewer/phase-b-optional-manim` @ 81f0887
  then commits this file; the hashes are in git log
Stopped: the helper changed nothing
  - the checkout is on `claude-opus-5-5/masked-asr-alignment` @ c19fd90, not main
  - local main is c19fd90; ff3c9b0 exists only as origin/main
Done: the user was asked twice. The first answer was interrupted with "ask me again"; the final answer, verbatim: "Merge into current branch"
  - the three branches merge into `claude-opus-5-5/masked-asr-alignment`, which also brings in ff3c9b0
  - local main is left unchanged; nothing is pushed
Done: merges f38d3a2 (devops), ba377a6 (manim), 58b3d11 (qa) and state 67184c2 on `claude-opus-5-5/masked-asr-alignment`; suite 982 / 29 / 0
Done: pushed c19fd90..67184c2 (no force); PR #2 https://github.com/thirawarit/masked-asr-alignment/pull/2
  - "Make manim an optional 'animations' extra"
  - assigned to thirawarit
  - 11 commits, 13 files, +274/−43
Current stage: idle; the user reviews and merges PR #2 on GitHub. This note is uncommitted
Requested: the user, verbatim: "open a PR to main"
  - once the merge helper finishes, a helper pushes `claude-opus-5-5/masked-asr-alignment` (no force) and opens PR #2 into main, assigned to thirawarit
Later, offered to the user: N1 (add build-essential to the Linux line), N5 (close the docker.md question); the Docker rebuild and the slim install check when Docker runs; pushing main to GitHub

## Pipeline State — v51 (2026-12-04)
Done: 0008 is built and merged:
  - 5199e19 (0008 clarifications 5–8 and state), 2914f82 (the per-clip build), ce1b7aa (qa Phase B report)
  - suite 1011 = 982 / 29 / 0
  - local file data/results/winners/tvspeech-winners_by_clip.jsonl: 570 clips (295 clear, 2 unclear, 273 no_numbers)
Done: the user, verbatim: "remove worktrees". A helper removed 3 linked worktrees (status clean, no --force); no branch deleted
Done: the user, verbatim: "remove worktree branches". A helper deleted 4 merged `worktree-agent-*` branches with `git branch -d`
  - 14 branches remain: the current branch, 11 merged `<agent>/<task>` branches, and the 2 kept by the user (alignment-engineer/model-a-smoke-test, evaluation-analyst/tvspeech-run-2)
Current stage: idle; nothing waiting for the user
Open for later:
  - before a partial_gigaspeech2 scoring run: the 0006 deferred items
  - optional: tests for 0008 clarifications 6–8 and qa N3

## Pipeline State — v50 (2026-12-04)
Done: the user, verbatim: "remove worktrees". A helper removed the README v3 worktree (status clean); no branch was deleted. Main checkout clean at c09055f
Current stage: GATE for 0008 (the per-clip winners file replaces the per-span file of 0007)
Done: the user, verbatim:
  - "Last time I said find winner by span right?"
  - "I want a per-clip version instead of the current version."
  - "JSONL only"
  - "Keep, and flag it to the user"
  - "Write the Thai word (Recommended)"
  - "Include unchanged (Recommended)"
Done: drafted docs/decisions/0008-winners-by-clip-export.md (Proposed)
  - [ASSUMPTION] "flag it to the user" = keep the span as written, mark it in the file, and print a summary of the unclear clips; to confirm at the gate
Done: the user at the gate, verbatim: "Add "span_start" and "span_duration" fields in seconds with three decimal places"
  - added to 0008 as decision 3a: taken from W (the records' `window`) through frames_to_seconds, rounded to 3 decimals, null for single-digit and excluded spans
  - re-asked for approval
Done: the user, verbatim: "Check whether the "duration" field exists. If not, add it to each record."
  - check: the per-clip line had none and the run files have none; the manifest has `duration_s`
  - added to 0008 as decision 3b: `duration` on every clip line, from duration_s, rounded to 3 decimals
  - re-asked for approval
Done: the user approved 0008, verbatim: "Approve as proposed (Recommended)"
  - 0008 is Accepted, including 3a, 3b and the printed summary
  - 0007 is marked partly superseded (its output); both uncommitted
Dispatched: qa Phase A `qa-reviewer/phase-a-0008-winners-by-clip`, lean scope
Done: qa Phase A @ 0dd1f75, then a139de8
  - WINC-01..36, 54 items in tests/test_eval_winners.py; WIN-01..18 (0007) are retired
  - catalog 1011 items in 37 files
  - all fail against the per-span build, as expected; a stand-in in the scratchpad passes 53/54 (WINC-27 can't see the plugin)
Lead decisions on qa's 3 questions (0008 "Clarifications" 1–4), pinned by WINC-33..36:
  - single digits with a unit or decimal use make_candidates' reading
  - partial run "in the run files" = in scores or exclusions; a missing span → ValueError
  - single-digit field values
  - the single_digit_mismatch case is not testable without faking make_candidates
Done: the user, verbatim: "merge and commit". A helper commits 0008, the 0007 status and this file, then merges `qa-reviewer/phase-a-0008-winners-by-clip` @ a139de8 with --no-ff; the hashes are in git log
Done: committed 6ec97bd (0008, 0007 status, state v50); merged 1ad5563 (0008 tests); 54/54 fail as expected; 1011 items collected
Dispatched (BUILD): evaluation-analyst `evaluation-analyst/winners-by-clip` (WINC-01..36 are its definition of done) → qa Phase B short → the user merges
Done: build @ 6cde224 (code), 44b62d0 (README winners), 9746202 (README test totals)
  - WINC 54/54; suite 1011 = 982 passed / 29 skipped / 0 failed
  - real file data/results/winners/tvspeech-winners_by_clip.jsonl: 570 clips (clear 295, unclear 2 ties, no_numbers 273); spans 468 / 2 / 316
Lead decisions on the build's questions (0008 Clarifications 5–8):
  - spaces inside a span follow the scored text
  - a single digit with no single reading → excluded, single_digit_mismatch
  - unknown n_selected → partial
  - the extra refusal is adopted
Dispatched: qa Phase B short on `evaluation-analyst/winners-by-clip` @ 9746202
Done: qa Phase B short: PASS (`qa-reviewer/phase-b-winners-by-clip` @ 4d8e26e, report only)
  - WINC 54/54; suite 982 / 29 / 0
  - clarifications 5–8 checked by reading the code; 3 real clips verified
  - Notes:
    - N1: no tests for clarifications 6–8 (cases that can't occur with current run files)
    - N2: README layout still says decisions 0000–0007
    - N3: `s01` parses as `s1`; make_candidates raising on a single digit propagates (can't occur now)
Done: the user, verbatim: "Fix the line, then merge (Recommended)"; "Skip for now (Recommended)" (no tests for clarifications 6–8; noted for later)
Dispatched: evaluation-analyst fixes the README layout line (0000–0008); then a helper merges `evaluation-analyst/winners-by-clip` and `qa-reviewer/phase-b-winners-by-clip` @ 4d8e26e with --no-ff and commits 0008 (Clarifications 5–8) and this file; the hashes are in git log
Later (optional): tests for 0008 clarifications 6–8 (qa N1); qa N3 edge cases

## Pipeline State — v49 (2026-12-04)
Current stage: README v3 for new users (text-only side task)
Done: the user, verbatim: "Recheck README and update to a new version for a new user."
Done: the user's answers, verbatim: "Restructure for new users (Recommended)"; "Skip qa (Recommended)"
Dispatched: evaluation-analyst on `evaluation-analyst/readme-v3`, checking its own work (no qa); the user reviews the diff before merging
Done: `evaluation-analyst/readme-v3` @ 8292a99 (README.md only, +136/−28)
  - new order: overview, key results, quick start, outputs explained, before running your own data, then method, results and reference
  - builder's checks: every command checked with --help; the Results figures are unchanged (checked with a script); 57 links resolve; no stray glyphs; suite 984 / 955 / 29 / 0
  - lead check: "spelled-out numbers give no spans outside TVSpeech" matches eval/run.py:283,293 (detect_spans takes Arabic digits)
Done: the user, verbatim: "merge and commit". A helper merges `evaluation-analyst/readme-v3` @ 8292a99 with --no-ff and commits this file; the hashes are in git log

## Pipeline State — v48 (2026-12-03)
Current stage: TEST_SPEC for 0007 (per-span winners file)
Done: user request, verbatim: "I also need to use this project to find text that can use from winning by score. Can you add that file too?"
Done: user answers, verbatim:
  - "Per span only"
  - "Keep, and mark it"
  - "Main winner (Recommended)"
  - "Full pipeline, but help me save my cost too."
  - plan: "go" (without the optional sonnet-for-qa saving, so default models)
Done: drafted docs/decisions/0007-winners-by-span-export.md; the user approved it, verbatim: "Approve as proposed (Recommended)". 0007 is Accepted (uncommitted)
Dispatched: qa Phase A `qa-reviewer/phase-a-0007-winners`, lean scope (one test file plus the catalog)
Done (2026-12-04): qa Phase A on `qa-reviewer/phase-a-0007-winners` @ 4e2f2b0:
  - WIN-01..18, 27 items in tests/test_eval_winners.py; catalog 984 items in 37 files
  - all 27 fail as expected (no module yet); a stand-in in the scratchpad (not committed) passes 26/27; WIN-16 can't see the plugin
  - WIN-18 on the real TVSpeech run: 470 scored rows (463 main, 7 latin_adjacent), 316 excluded (all single_digit)
Lead decisions on qa's 3 questions (recorded in 0007 "Clarifications"):
  - excluded = has a span_id and no score record, one row per span
  - best_variant = the largest margin, ties by record order
  - excluded rows have null score, flag and variant fields
  - the API as qa proposed
Done: user, verbatim: "merge and commit". Committed e459199 (0007 and state v48); merged 60cdc50 (0007 tests); 27/27 fail as expected (no module); 984 items collected
Dispatched (BUILD): evaluation-analyst `evaluation-analyst/winners-export`; WIN-01..18 are its definition of done
Done: evaluation-analyst `evaluation-analyst/winners-export` @ 56f19db, then fb0518c
  - adds eval/winners.py and a README Running entry
  - WIN 27/27 passed; full suite 955 / 0 failed / 29 skipped (run once at 56f19db)
  - real file data/results/winners/tvspeech-winners_by_span.jsonl (git-ignored): 786 rows = 468 winner (402 cardinal, 66 digit), 2 tie, 316 excluded (single_digit)
Lead decisions on the builder's questions (recorded in 0007 Clarifications):
  - best_variant = the largest margin over the better main reading (fixed in fb0518c)
  - value null on excluded single_digit rows is accepted
Done: qa Phase B, short form: PASS (`qa-reviewer/phase-b-winners` @ 30aa848, report only, on top of fb0518c)
  - WIN 27/27; suite 984 / 955 / 29 / 0
  - clarifications 2 and 3, the reuse and the README checked by reading the code
  - 3 real rows match scores.jsonl and exclusions.jsonl
  - Notes (non-blocking): N1 single_digit spans are not skipped in _best_variants (no effect today); N2 relies on private helpers in variants and resummarize; N3 commit the refined 0007 with the merge
Done: the user, verbatim: "merge and commit". A helper merges `evaluation-analyst/winners-export` @ fb0518c and `qa-reviewer/phase-b-winners` @ 30aa848 with --no-ff and commits 0007 (the refined clarifications) and this file; the hashes are in git log
After the merge: 0007 is built. `eval.winners` works on any finished run; the TVSpeech file is local at data/results/winners/tvspeech-winners_by_span.jsonl
Done (2026-12-04): the user, verbatim: "clear unnecessary worktrees and branches that have a prefix "worktree"."
  - a helper deleted 7 merged `worktree-agent-*` branches with `git branch -d`
  - no worktree was removed: the 7 linked worktrees under .claude/worktrees/ have `<agent>/<task>` branches checked out, so they were out of scope
  - main checkout clean at 908d951
Done: the user, verbatim: "remove worktrees". A helper removed all 7 linked worktrees, all with a clean status and no --force
  - the qa-reviewer/phase-b-winners worktree had a stale lock (the pid was the lead session, not working in it); it was unlocked, then removed
  - no branches were deleted; the 7 merged `<agent>/<task>` branches remain
  - `git worktree list` shows only the main checkout at 908d951
Earlier: the user merges the tests → evaluation-analyst `evaluation-analyst/winners-export` → qa Phase B (short form) → the user merges
Pending offer: clear the worktrees and branches left by the 0006 and README v2 rounds (no answer yet)

## Pipeline State — v47 (2026-12-03)
Done: README v2. The user's words, verbatim:
  - "Did you update the README to a new version?"
  - on cost: "It's a small text-only round. Why you have to use qa-reviewer to checks this process. I think it takes unnescessary cost."
  - "yes, go ahead without qa."
Done: `evaluation-analyst/readme-v2` @ 8079dec (README.md only, +17/−6): 0006 references, a partial_gigaspeech2 subsection (input built, not scored), the --tsv-input code block, tests 957/928/29/0, layout, licence line
  - checks run by the builder: the suite, and a grep for stale figures
  - no qa review, per the user
Done: the user, verbatim: "merge and commit". A helper merges with --no-ff and commits this file; the hashes are in git log
Lead note: for small text-only rounds, qa may be skipped when the user agrees; the builder runs the checks itself and the user reviews the diff

## Pipeline State — v46 (2026-12-03)
Current stage: GATE for 0006 (generic TSV + audio input; partial_gigaspeech2). The user added data/raw/partial-gigaspeech2/
Done: user answers (verbatim):
  - "Generic TSV + audio input (Recommended)"
  - overlap: "This data is different. I've modified it before. Don't worry."
  - "Build the input, no run yet (Recommended)"
  - licence: "Record "unknown""
  - name: "partial_gigaspeech2"
  - plan: "go"
Done: drafted docs/decisions/0006-tsv-input-and-partial-gigaspeech2.md (Proposed; amends 0000 decision 3)
Done: user approved 0006, verbatim: "Approve as proposed (Recommended)". 0006 is Accepted (uncommitted)
Dispatched: qa Phase A `qa-reviewer/phase-a-0006-tsv-input`
Done: qa Phase A (`qa-reviewer/phase-a-0006-tsv-input` @ 86f3342):
  - TSV-01..23, 39 items; 34 fail as expected (no module yet)
  - a stand-in implementation passes all of them, including the real folder (8,305 clips, 10.71 h)
  - found that MAN-07/08 fail because data/raw/{fleurs_th_th,tvspeech}/.cache/ (HF metadata) disappeared on 2026-12-03 around 09:50
Lead decisions (qa questions):
  - an empty transcript → ValueError
  - transcripts kept byte for byte, spaces included
  - both audio folders present without audio_dir → ValueError
  - a folder outside the data root → ValueError
  - sent to qa as tests
Done: user answer (verbatim) on the HF metadata: "Re-fetch metadata (Recommended)", covering metadata only at the pinned revisions with no payloads
Dispatched: data-curator restores the .cache metadata in the main checkout's data/ (it stops and reports if a payload transfer or a permission block comes up)
Done: qa 2a44118: TSV-24..27; catalog 957 items in 36 files; the stand-in implementation passes all 44 TSV items
Done: user, verbatim: "merge and commit". A helper merges `qa-reviewer/phase-a-0006-tsv-input` @ 2a44118 with --no-ff and commits 0006 plus this file; the hashes are in git log
Done: merged 5498f38 (0006 tests) and committed a299c11 (0006 and state); suite 957 items: 889 / 39 TSV failing as expected / 29; MAN-07/08 pass again
Done: data-curator restored the HF metadata (6 files)
  - metadata-only: HEAD requests and paths-info at the pinned revisions, about 30 KB, no payload
  - all 6 local files match the remote etags; verify_file passes; suite 884 / 29 / 0 on the base before 0006
  - the cause of the 09:50 removal is unknown; noted to the user
  - a datasets-downloaded.md note was added to the build branch
Done: data-curator `data-curator/tsv-input` (1002899 code, 492b540 docs)
  - TSV 44/44; suite 957 / 928 / 29 / 0
  - real manifest data/interim/manifests/partial_gigaspeech2.jsonl: 8,305 kept, 0 dropped, 10.71 h, TSV sha256 5ea2494b…
Lead decisions:
  - no mono/16 kHz check (load_audio handles it)
  - CRLF stays an information note. Corrected per qa N2: the csv reader drops a CRLF line ending, and a bare "\r" stops the load with a field-count error, so nothing changes silently
Done: qa Phase B: PASS (`qa-reviewer/phase-b-tsv-input` @ 2a8a5f5, report only)
  - suite 957 / 928 / 29 / 0; the real manifest is verified read-only (8,305, sha256 matches, 3 clips spot-checked)
  - N1: a `tsv=` outside the root fails with a bare ValueError instead of the clear message. Lead: stays a note, since it still fails
  - N3: the restore note was asked for by the lead
Done: user, verbatim: "merge and commit". A helper merges `data-curator/tsv-input` @ 492b540 and `qa-reviewer/phase-b-tsv-input` @ 2a8a5f5 with --no-ff and commits this file; the hashes are in git log
After the merge:
  - 0006 is built; the partial_gigaspeech2 manifest is local (8,305 clips)
  - before any scoring run, decide: span rules for "/", ranges and "โควิด-19" (0003); a group key (0004); report-format tests for a third dataset; N1 (tsv= outside the root)
Earlier: data-curator build `data-curator/tsv-input` (TSV-01..27 are its definition of done; it also builds the real manifest locally) → data-curator build → qa Phase B → merge

## Pipeline State — v45 (2026-12-02)
Done: user (verbatim): "clear unnescessary worktrees and branch"; answers "Keep both branches" (the unmerged ones) and "Delete them all (Recommended)" (ignored files in the worktrees); approved the plan with "go"
Done: a helper removed all 37 linked worktrees (3 unlocked first; --force only for agent-a791f8b093013ac70, which had only __pycache__), ran prune, and deleted 80 merged branches with `git branch -d` (none refused). `.claude` went from 48G to 68K
Remaining branches: `claude-opus-5-5/masked-asr-alignment` (HEAD 1d1346a), plus `alignment-engineer/model-a-smoke-test` and `evaluation-analyst/tvspeech-run-2` (unmerged, kept by the user). Suite 884 / 29 / 0

### v44 (2026-12-02)
Done: user (verbatim): "Update README.md and commit". README.md has no owner, so the lead assigned it to evaluation-analyst for this task only
Done: `evaluation-analyst/readme` (2b67f6c, then fix 7a37258; README.md only); suite 913 / 884 / 29 / 0
Done: qa `qa-reviewer/phase-b-readme`:
  - round 1 (e110256): FAIL on B1 (the README said the user listened to all 19 and heard all 6 TVSpeech spans; contradicted by 0005 §8), notes N1–N5
  - re-check (947a68f): PASS; the Thai-script check is clean (the Bengali glyphs were only in the builder's chat summary)
Done: the helper merges `evaluation-analyst/readme` @ 7a37258 and `qa-reviewer/phase-b-readme` @ 947a68f with --no-ff, then commits this file (the user's "commit")
Open for the user (from the README work):
  - requirements.txt is unpinned and differs from uv.lock
  - the pyproject description is a placeholder, and so is the console script
  - khammoon is declared but not imported
  - no project licence

### v43 (2026-12-02)
Current stage: Gate 4 follow-up (0005 §1). The listening notes are in; the FLEURS report goes final after qa and the user's merge
Done: the user filled in the listening list (verbatim: "I just updated @docs/reports/2026-11-26-listening-list.md with my answers."). It is uncommitted in the main checkout. Heard: items 1–5 and 7–13 "digit"; item 6 "cardinal_jud"; items 14–19 "cardinal"
Dispatched: evaluation-analyst `evaluation-analyst/listening-check`. It adds "Listening check" sections, quoted verbatim, to the FLEURS report (items 1–13) and the TVSpeech report (items 14–19); FLEURS is marked final; no figure changes; it reads the list from the main checkout and does not touch it
Next: qa Phase B on that branch → the user's merge
Done: user answers (verbatim): commit the filled listening list with the merge: "Sure."; Docker: "Docker is running."
Dispatched: devops-builder `devops-builder/verification-build` (build, base-image digests, CUDA guard, container suite, one container render, N12). N11 (cosmetic, animations/) is left for manim-animator later
Done: evaluation-analyst `evaluation-analyst/listening-check` (b5dfbe3 FLEURS v4 final, f80483e TVSpeech v4; reports only): Listening check §10 in both, notes verbatim, no figure changed; suite 874 / 19 skip / 0 fail. The list's sha256 (7fb69ec0…9da4e) is not printed because RPT-16 only accepts hashes of files under data/
Lead decision (analyst Q1): the git blob id 8bbfb45a… is the content anchor, and RPT-16 stays unchanged
Done: user answers (verbatim): item 6 note "What the speaker said"; items 15–19 note "Item was unnecessary"; list status "Analyst updates it (Recommended)"
Fix round sent to the analyst: add the user's clarifications as separate lines; copy the list into the branch with only the Status line changed. Merge plan: the helper commits the user's working copy on main first, then runs merge --no-ff
Done: analyst fix round 0bfd270 (reports only): clarifications as separate lines; Provenance anchored on blob 8bbfb45; suite 874 / 19 / 0. NOT done: the listening list's Status line, because the permission classifier blocked copying the main-checkout file into the worktree. Put to the user, not routed to another agent
Dispatched: qa Phase B on `evaluation-analyst/listening-check` @ 0bfd270 (`qa-reviewer/phase-b-listening-check`)
Done: user answer (verbatim) on the Status line: "I'll edit it myself (Recommended)". At the merge, the helper commits the user's copy as it is then (this changes the blob from 8bbfb45; the reports anchor on the pre-edit blob, which qa will note)
Done: qa Phase B on 0bfd270: PASS with notes, no blocking (`qa-reviewer/phase-b-listening-check` @ e8af7f0, report only; catalog unchanged at 893); suite 874 / 19 / 0; notes N1 (items 15–19 rest on the transcript, so they are not independent evidence), N2 (FLEURS §9 wording about C), N3 (the blob anchor), N4 (FLEURS "Not blind"), plus stale "FLEURS not run" text in the TVSpeech report
Lead decisions: fix N1, N2, N4 and the stale TVSpeech text in text round 2 (sent to the analyst); N3 = re-anchor on the committed blob after the user confirms the Status-line edit; qa re-checks before the merge
Done: analyst text round 2 (2533930, reports only): N1, N2, N4 and the TVSpeech pointers to the FLEURS report; suite 874 / 19 / 0; the list Status-line step is replaced by the user's own edit
Done: devops verification build (`devops-builder/verification-build` @ e3ea5b8, docs/build/docker.md only)
  - image masked-asr-alignment:dev, 2.64 GB, 131 s
  - base digests recorded, not pinned
  - CUDA guard passes (torch 2.15.0+cpu)
  - container suite: mounted, model off 872 / 20 / 1; model on 891 / 1 / 1. The fail is RUND-09 (no git in the image); CTC-11 skips (no MPS)
  - render is LaTeX-free, but the DejaVu Serif fallback overflows the frame
  - N12 is fixed
Dispatched: qa Phase B on it (`qa-reviewer/phase-b-verification-build`), including a proposal for the two container-only test failures (no test change this round)
Done: user answers (verbatim):
  - pinning: "In the future, might use on h100. (a Linux server)". This does not answer pinning; it raises GPU use, which is outside 0005 §7 (CPU-only Linux, CUDA guard). Put back to the user
  - font: "Font fallback in style.py (Recommended)"
  - container run: "Not now (Recommended)"
Dispatched: manim-animator `manim-animator/container-font` (font fallback chain in style.py, fit to the frame, N11)
Done: user answers (verbatim): H100 "Note it for later (Recommended)"; base images "Pin to digests (Recommended)". Recorded in 0005 §8 (uncommitted)
Dispatched: devops-builder follow-up on `devops-builder/verification-build`: pin the digests, a docker.md bump procedure and the H100 note, a cache-only rebuild. qa must re-check the new commit (its running review covers e3ea5b8 only)
Done: qa Phase B on e3ea5b8: PASS (`qa-reviewer/phase-b-verification-build` @ dcbfd8b, report only); the image contents match 27b5dfa exactly; CUDA guard verified; host 874 / 19 / 0; DOCK 65/65; notes N13 (clipped numbers), N14 (unmeasured rebuild time), N15 (N8 wording; the docs/reports skip suggestion) → sent to devops
Done: user answer (verbatim) on qa's proposals: "P1: RUND-09 git check, P2: RPT-00 reports check, P3: DOCK skip wording" → qa implementing them on its branch
Done: devops follow-up 65a9e0d (Dockerfile + docker.md):
  - pinned all four references, including the `# syntax` frontend
  - removed the build-args PYTHON_VERSION, DEBIAN_RELEASE and UV_VERSION, beyond the brief (the digest overrides the tag)
  - docker.md: bump procedure, H100 note, N13–N15 fixed
  - cache-only rebuild gives the identical image ID; CUDA guard passes; host 874 / 19 / 0; DOCK 65/65
  - its question about the decision log is answered (H100 is already in 0005 §8)
Sent to qa: re-check 65a9e0d after P1–P3
Done: qa `qa-reviewer/phase-b-verification-build` @ 9ff642c (6856f38 P1–P3 + catalog; 9ff642c report §7–§8)
  - host 874 / 19 / 0, still as strict (3 probes)
  - container: 747/124/0, 872/21/0, 891/2/0
  - catalog 893 items, unchanged
  - re-check of 65a9e0d: PASS
  - notes N17 (docker.md counts go stale after the merge → sent to devops), N18 (info: DOCK-05 reads only the tag text)
Done: devops a167382 (docker.md only): N17, counts from 9ff642c (0 failures in the container), open questions closed; the image keeps the old tests until it is rebuilt or tests/ is mounted. Docs-only; qa confirms it in the final combined re-check
Done: manim `manim-animator/container-font` @ ded0d28 (350d673, ded0d28; animations/ only):
  - font chain with Waree in the image; fit helpers; N11 fixed
  - the 280 shown strings are identical; no text leaves the frame on the Mac or in the container (12 did before)
  - host 874 / 19 / 0
Lead decisions:
  - a matching layout is enough (no font package)
  - qa adds a frame-overflow data test
  - devops notes the font fix in docker.md
Dispatched: qa Phase B on the manim branch (`qa-reviewer/phase-b-container-font`); devops docker.md font note
Done: devops 9b8d96d (docker.md only): font fix noted, clipping kept as history, report-figure caveat lifted after the manim merge. The devops branch head is now 9b8d96d; a167382 and 9b8d96d are docs-only and qa confirms them in the final re-check
Done: qa Phase B on ded0d28: PASS (`qa-reviewer/phase-b-container-font` @ 9d71c1b, tests 6589ac8)
  - ANIM-01 (5) and ANIM-02 (15) frame-overflow data tests; at 27b5dfa they fail in the image and with Verdana, and pass at ded0d28
  - catalog 913 items in 35 files; host on the merged extract 884 / 29 / 0
  - notes N13 (13, not 12), N14 (the fit helpers are the fix), N16 (band-height edge case), N18 (cosmetic, already there: the alignment_path left-context slice starts on a tone mark)
Lead decisions:
  - keep the Verdana and DejaVu Serif cases in ANIM-02 (stricter)
  - devops adds an ANIM container recipe and the 913 total to docker.md
  - N18 is a later follow-up for manim, offered to the user
Done: devops 64ee01c (docker.md only): ANIM container recipe (built from the test's paths and not run, as docker.md states) and the 913-item line; branch head 64ee01c
Final qa re-check to include: running the ANIM recipe in the image (read-only), devops docs commits a167382/9b8d96d/64ee01c, and the listening-check anchor
Done: user (verbatim): "saved" → analyst re-anchoring on the new blob
Done: analyst 59a0ea1: the reports anchor on blob e477991… (the user's saved list, which differs from 8bbfb45 only in line 3); 8bbfb45 is kept as the earlier version; suite 874 / 19 / 0
Dispatched: final qa re-check covering:
  - listening-check 2533930..59a0ea1;
  - the devops docs commits, and running the ANIM recipe in the image;
  - a scratch merge of all 6 branches after committing the user's list, reconciling the catalog on `qa-reviewer/phase-b-container-font` if needed;
  - the merged suite.
Done: final qa re-check (after a rate-limit pause): A, B and C all PASS, no blocking
  - the listening-check anchor is verified; Heard and Notes 0 mismatches; RPT 40/40
  - the ANIM recipe works as written in the image (15 pass / 5 skip)
  - scratch merge: only the catalog conflicted at 9d71c1b → reconciled on `qa-reviewer/phase-b-container-font` (eb3a633, report 112f99f): 913 items in 35 files; merged suite 884 / 29 / 0
  - notes N19 (merge at 112f99f), N20 (stage only the list file first), N21 and N22 (information)
Lead decisions: N21 and N22 stay as notes (information only; commit history is enough)
Current stage: GATE_MERGE with 6 branches, waiting for the user
Done: user "merge and commit" (verbatim). A helper agent:
  - commits the user's listening list (blob e477991…);
  - merges with --no-ff, in order: `evaluation-analyst/listening-check` @ 59a0ea1, `qa-reviewer/phase-b-listening-check` @ e8af7f0, `devops-builder/verification-build` @ 64ee01c, `qa-reviewer/phase-b-verification-build` @ 9ff642c, `manim-animator/container-font` @ ded0d28, `qa-reviewer/phase-b-container-font` @ 112f99f;
  - commits 0005 §8 and this state file.
  The hashes are in the git log.
After the merge:
  - the FLEURS report is final (0005 §1 complete);
  - the Docker verification build is done (0005 §7);
  - follow-ups open, not dispatched: the tone-mark slice in alignment_path (manim N18); an image rebuild so it contains the new tests; GPU/H100 (future, 0005 §8) → analyst re-anchor → qa re-check of the listening-check anchor and the devops docs commits → merge gate → analyst re-anchor → qa final re-check (listening-check anchor and N1–N4, a167382, the manim branch) → merge gate with 4 branches
Waiting for: the user's "saved" → the analyst re-anchors on the new blob → qa re-check (N1–N4 + anchor) → merge gate; the qa verification-build review

### v42 (2026-11-27)
Done: merges af43e19 (listening list), b215aa2 (variants + report format), fb289e5 (0005 build review), 8736581 (animations), a3ce4a1 (Docker + CPU torch on Linux), state commit 12bdb66; uv sync on the Mac: torch 2.15.0 and MPS available, torchaudio 2.11.1, unchanged; suite 828 items: 809 pass / 19 skip / 0 fail
Done: qa reconciled `qa-reviewer/phase-b-side-tasks-2` → 0c05269 (merge of 12bdb66, only docs/quality/catalog.md conflicted, both sides kept); diff vs main: tests/test_docker_static.py, the side-task qa report, catalog; 893 items in 34 files: 874 pass / 19 skip / 0 fail; all 65 DOCK items pass
Done: user "merge and commit": `qa-reviewer/phase-b-side-tasks-2` (0c05269) merged --no-ff by a helper agent (hash in git log); all 0005 follow-up branches now on main
Waiting for: Docker Desktop (verification build); the user's listening notes (then the FLEURS report is marked final); follow-ups N11 (tie-band overlap) and N12 (docker.md counts) at the verification build

### v41 (2026-11-27)
Current stage: 0005 follow-ups merged except the qa side-task branch; waiting for the user's listening notes and Docker Desktop
Done: user "merge and commit": the helper's pre-check found branch 6 (`qa-reviewer/phase-b-side-tasks-2`) conflicts with branch 3 in docs/quality/catalog.md (5 hunks: branch line, totals, per-file table); branches 1–5 (listening-list, variants-and-report-format, phase-b-0005-build, method-animations, docker) merged --no-ff (hashes in git log); branch 6 waits for qa to reconcile the catalog (expected 893 items in 34 files), then goes back to the user
Waiting for: the user's merge of `evaluation-analyst/listening-list` (32331e5), `evaluation-analyst/variants-and-report-format` (a28a271), `qa-reviewer/phase-b-0005-build` (1d0b23d), `manim-animator/method-animations` (b35d5b8), `devops-builder/docker` (af1a180), `qa-reviewer/phase-b-side-tasks-2` (91b931f)
Done: report text fix a28a271 (N1 second hash correction declared, N2 git_dirty wording); RPT-16 passes against the updated reports
Done: qa Phase B on the 0005 build: PASS, notes N1 (a second wrongly printed hash in FLEURS v1/v2, gate run_manifest …6116 vs …dd9116, fixed in v3 but not declared; qa's earlier FLEURS review missed both wrong hashes), N2 (TVSpeech line 38 wrongly says git_dirty differs), N3 (info); qa branch `qa-reviewer/phase-b-0005-build` @ 1d0b23d: VAR-26 (−ε tie), RPT-16 (every printed hash must match a real file or a recorded hash); 828 items, expected 809 / 19 skip (model off), 828 pass (model on)
Lead decisions: fix N1 and N2 in the reports before the merge; RPT-16 may rely on data/results/ as a data test
Done: qa side-task re-check round 1 (`qa-reviewer/phase-b-side-tasks-2` @ 91b931f): manim b35d5b8 PASS; docker af1a180 PASS with notes (image unverified, no daemon); merged copy 751 / 114 (0005 build not in it) / 20 skip (model off), 770 / 114 / 1 (model on); all 65 DOCK items pass; notes N8 (tag pins), N11 (tie band covers the 0 tick label, cosmetic), N12 (docker.md test counts out of date)
Lead decisions: N11 and N12 are follow-ups after the merge (N12 is updated at the verification build); devops-builder runs the verification build once the user starts Docker Desktop (build, CUDA guard, container suite, a container render, base-image digests), and qa re-checks its output
Done: evaluation-analyst 0005 build (51a13ca eval.variants + summary.json variant_best; e649c65 TVSpeech report v3; 3820799 FLEURS report v3, still Draft): 801 / 19 skip (model off), 820 pass (model on); variant_best FLEURS 1/352 main + 2/23 latin_adjacent, TVSpeech 0; figures unchanged; corrected one wrongly printed hash in FLEURS v2
Done: manim fix round 1 (b35d5b8, animations/ only): B1 Text tick labels (all 5 scenes render with no LaTeX on PATH), N1 refuses any output under data/, N2 "≥" at the tie edge, N3 frame_seconds, N4 README host-only extraction and no LaTeX; no shown number changed; re-check of manim + docker sent to qa (`qa-reviewer/phase-b-side-tasks-2`)
Lead decisions (builder questions): b69f3be stays a named run in the FLEURS report; a margin of exactly −ε is a tie (symmetric), qa pins it
Done: qa Phase B on the side tasks (staged in the scratchpad because its worktree was removed): manim FAIL on B1 (NumberLine labels default to MathTex, so 2 scenes need LaTeX; rendered here only because MacTeX is installed), notes N1–N4; docker pass with notes N5–N10 (unbuilt, no daemon); DOCK-01..07 static tests
Done: staged side-task review committed on `qa-reviewer/phase-b-side-tasks-2` @ b90d862 (base 292a002; tests/ + docs/quality/ only): DOCK-01..07 (65 items, static, skip without the Docker files); 885 items: 687 pass / 114 fail (0005 build pending) / 84 skip; re-check pending
Done: devops-builder follow-up (`devops-builder/docker` @ af1a180; 5153d4e pyproject/uv.lock CPU-only torch on Linux, macOS torch/torchaudio hashes unchanged, 18 CUDA packages + triton removed, nothing else changed; 7b64105 .dockerignore N6; af1a180 Dockerfile + docs N5/N7 + a build check that torch.version.cuda is None): Mac suite 684 / 19 (gate off), 703 pass (model on, MPS); image estimate now 2–3 GB; verification build waits for Docker Desktop
Lead decisions: B1 fix (a), Text labels (manim fix round 1 dispatched, also N1–N4, host-only extraction in the README); devops applies CPU-only torch on Linux (pyproject/uv.lock, macOS keeps MPS) plus N5/N6/N7; a second qa run commits the staged review on `qa-reviewer/phase-b-side-tasks-2`; the verification build waits for the user to start Docker Desktop
Done: listening list paths moved to the main checkout (fdb6dfe, 26 paths) and stale wording fixed (32331e5); `evaluation-analyst/listening-list` @ 32331e5 ready for the user's merge (docs/reports/2026-11-26-listening-list.md only)
Done: merges f86bef7 (qa-reviewer/phase-a-0005) and 301693d (data-curator/stage-a-plan), commit 292a002 (0005 + state v34); suite 820 items: 687 pass / 114 fail (all in the three new test files) / 19 skip; listening excerpts copied to the main checkout's data/results/listening-list/ (27 files, sha256 identical)
Done: user answers (verbatim): merges "Tests + plan now (Recommended)"; Porjai "Not now (Recommended)" (no download; phone stays "no data"); excerpts "Helper copies them (Recommended)"; Docker "Verification build, CPU-only torch on Linux" → 0005 §7
Waiting for: the merge helper; the user to start Docker Desktop for the verification build; qa side-task review; the user's listening notes
Done: merges bc24864 (FLEURS report), e40081a (qa review), state commit 68dcbe4; suite 703 items: 684 pass / 19 skip
Done: user Gate 4 answers (verbatim): FLEURS report "Final after listening (Recommended)"; more data "Plan it, no download yet (Recommended)"; variants "Accept, and add a flag (Recommended)"; side tasks "Manim animations, Docker image, Report-format checks" → docs/decisions/0005-gate-4-results-review.md (Accepted, uncommitted)
Dispatched in parallel: evaluation-analyst listening list (`evaluation-analyst/listening-list`); data-curator Stage A plan, no download (`data-curator/stage-a-plan`); qa Phase A for 0005 §3 variant rule + `variant_best` flag and §4 report markers (`qa-reviewer/phase-a-0005`); manim-animator (`manim-animator/method-animations`); devops-builder (`devops-builder/docker`)
Done: evaluation-analyst listening list (`evaluation-analyst/listening-list` @ 396a4fd, docs/reports/2026-11-26-listening-list.md only): 19 items (13 FLEURS digit winners, of which item 6 is also the variant span; 6 TVSpeech CTC errors), timing from W for all; helper + 25 WAV excerpts in the worktree's git-ignored data/results/listening-list/ (the agent's writes to the main checkout's data/results/ were blocked), so the excerpt paths in the report point into the worktree
Lead decisions: the listening list is not a run report (the qa PROP-10 tests exclude it by name; the extra markers are harmless); the 2 latin_adjacent 06.30 spans stay off the list unless the user asks; copying the excerpt folder to the main checkout is put to the user, because the agent's write there was blocked
Done: devops-builder Docker (`devops-builder/docker` @ 5a20a2f; 5d17552 Dockerfile + .dockerignore, 5a20a2f docs/build/docker.md; no attribution lines): two-stage python:3.13-slim-trixie, uv 0.7.8, Manim libs + Thai font, non-root, offline env, no weights or data in the image; NOT built (Docker daemon not running); estimated image 7–9 GB (2.7 GB CUDA wheels unused, since align uses MPS or CPU only); host stand-in suite 665 pass / 38 skip / 0 fail
Open for the user (batch): CPU-only torch on Linux (a pyproject/uv.lock change); start Docker Desktop for a verification build; LaTeX for Manim (wait for manim-animator); copy the listening excerpts to the main checkout
Done: qa Phase A for 0005 (`qa-reviewer/phase-a-0005` @ 8ff33aa; tests/ + docs/quality/ only): VAR-01..21, RVAR-00..04, RPT-00..09; 795 items: 687 pass / 89 fail (all missing eval.variants, summary keys or report markers) / 19 skip; VAR-20 expects 1 main + 2 latin_adjacent flagged spans on FLEURS, 0 on TVSpeech; proposed module eval.variants
Lead decisions (qa questions) → 0005 §6: crossing in any of the three readings → sentence CE; exactly at the threshold is a tie; missing decoder score skipped and counted; share over n_main; the FLEURS report also carries the TVSpeech credit and the upper-bound sentence; qa's Settings / verdict / sha256 formats adopted; qa turning PLAN-21..23 into tests
Done: data-curator Stage A plan (`data-curator/stage-a-plan` @ 6869149, docs/research/datasets.md v2 §9; metadata only, nothing downloaded): Porjai Central @ b4fbcbb, 4 shards, 1.87 GB (CC-BY-SA-4.0, not gated); BOTNOI optional 51 MB (non-commercial, 8 kHz, recommended drop); expected spans: phone 131 rows / 16 numbers, price 9,401 usable / 71 amounts (all cardinal), time ~16 usable (all cardinal); corrected earlier counts (only 11 of 16 shards were indexed; prompts are auto-converted); build work needed: parquet audio reader, MP3 decoding, porjai loader, eval label recovery, a prompt-text grouping key, number rules
Done: manim-animator (`manim-animator/method-animations` @ 02afab3, animations/ only, no attribution lines): 5 scenes from run 20261126-tvspeech-full-10b351a (digit year NpKmGZ0nZWg_1160672_1170560 s1, cardinal year 5c6hg2Vn43M_1431872_1435648 s0, digit_leak fBBH87Lb8OI_25264_54880 s1); recomputed paths match scores.jsonl exactly; all render at -ql; no LaTeX needed (Text only)
Lead decisions (manim questions): the W union statement is enough; no FLEURS clip for now; the extracted JSON stays git-ignored
Dispatched: qa Phase B on the manim and docker branches (`qa-reviewer/phase-b-side-tasks`)
Done: qa 0005 update (`qa-reviewer/phase-a-0005` @ df35d39): VAR-22..25, RVAR-05, RPT-10..15; 820 items: 687 pass / 114 fail (all missing eval.variants or report markers) / 19 skip; lead accepts RPT-14 requiring at least one full sha256 line per run block (0001 §9 provenance)
Waiting for: qa side-task review; the user's listening notes; user decisions on Porjai (download, BOTNOI, phone groupings, ทุ่ม/ตี, word spaces); then the user approves or declines the Porjai Stage A download separately
Done: qa re-check: pass with notes, no B#; qa's own round-1 table for 12537282641170654080 s0 was wrong and the builder was right (recorded in the qa report); every printed sha256 matches; N5 open, no action
Done: evaluation-analyst fix round 1 (833d3a5, report only, Draft v2, no number changed): B1 rewritten with a per-measure table (for 12537282641170654080 s0, mean per token and CTC sentence loss also prefer the variant, beyond what the brief said); main claim rests on 1 main span; latin_adjacent spans separate; N1 widening table; N2 hedges; N3 rule text; N4 hashes; N5 left (git-ignored script)
Done: qa Phase B on the FLEURS report: FAIL on B1 (§7/§8 state the "spoken reading" for 3 time spans as fact; FLEURS has no labels and the measures disagree); every number reproduced from the raw records; provenance, gate, the 13 dropped ids and the required content confirmed; notes N1 ("only a little" understates group-CI widening), N2 (unlabelled article claim, prior wording), N3 (PLAN-08 rule gaps), N4 (missing hashes), N5 (script key order, info); qa branch `qa-reviewer/phase-b-fleurs-run` @ b18d865 (6a87714: PLAN-02 retired, PROP-10a–e and PROP-08a/b as proposals)
Lead decisions: B1 rewrite names the measures, shows the disagreement and keeps the 2 latin_adjacent spans out of the main claim; N1–N4 fixed in the same round; the PLAN-08 rule stays [ASSUMPTION] for Gate 4; fixed report markers (PROP-10) are deferred to after Gate 4
Done: evaluation-analyst FLEURS run (`evaluation-analyst/fleurs-run` @ 3919e4f, docs/reports/2026-11-26-fleurs-run.md only, Draft, no attribution lines): TVSpeech gate run 20261126-tvspeech-full-10b351a byte-identical scores to b69f3be, prior check gap 0.00; FLEURS 20261126-fleurs-full-10b351a, 1,447/1,447, 0 errors, gate reportable; cardinal win rate overall 0.959 (clip CI [0.937, 0.979], sentence CI [0.931, 0.980], 84 groups); price 1.00 (6), time 0.93 (15), phone no data, date 0.90 (104), plain 0.985 (227); CTC–decoder agreement 154/154; 13 digit winners (10 decoder-decided years); PLAN-08 variant table built (variant beats both mains on 3 time spans); PLAN-10 items in; wall time 5,889 s vs 340 s driver time (machine probably slept)
Done: merged `data-curator/dataset-proposal` (2865df4) and `data-curator/gate1-downloads` (de2fcd1), no conflicts (both files new on main); suite 703 items: 684 pass / 19 skip; `alignment-engineer/model-a-smoke-test` left unmerged
Lead decisions (analyst questions): the PLAN-08 comparison rule goes to qa for review and stays [ASSUMPTION] until the user sees it at Gate 4; no timing re-run (no result depends on it); variant-best-of-three spans (0001 §4) and manual listening of the 13 digit winners are Gate 4 questions for the user
Earlier: EXPERIMENT step 2, resumed by the user ("continue") after a pause ("pause for while"). evaluation-analyst was already running the TVSpeech gate re-run + FLEURS run + draft report on `evaluation-analyst/fleurs-run` (run folders in data/runs/; nothing merged); no new dispatch until the user resumes
Done: user decided the PLAN-03 / E2E-01 criterion (verbatim): "qa proposal (Recommended)": all 6 TTS clips scored with one span of the right format, nothing counted except bpe_cross; combined scorer 6/6 with no tie; CTC alone misses only digit_leak spans, at most 1 of 6 (E2E-01 already encodes this; no test change)
Done: user decided the old branches (verbatim): "Merge the two docs (Recommended)": merge `data-curator/dataset-proposal` (74d0b07) and `data-curator/gate1-downloads` (849168a); `alignment-engineer/model-a-smoke-test` (d1d9773) stays unmerged (superseded by the tested align/ code)
Lead decision (FLEURS brief): the FLEURS gate requires the same git_commit, so TVSpeech is re-run at the current commit into a new folder and its scores must equal run 20261125-tvspeech-full-b69f3be; any difference stops before FLEURS
Done: user answers (verbatim): merge "Merge and commit (Recommended)"; PLAN-02 "Retire it (Recommended)" (superseded by 0004 decision 1; qa marks it retired in the catalog next round); merged `evaluation-analyst/n1-n3-fix` and `qa-reviewer/phase-b-n1-n3-fix` (--no-ff, via a helper agent; hashes in git log)
Waiting for: FLEURS run and report (evaluation-analyst) → qa check → merge → Gate 4; PLAN-08 and PLAN-10 to be specified before the FLEURS report; the PLAN-03 criterion [DECIDE]
Done: builder fix round 1 (1a7ea14, eval/resummarize.py only): B1 fixed, PLAN-19, PLAN-20 (exclusive create), N3 docstring; tmp removed on a failed write after the exclusive create
Done: qa re-check: pass with notes, no blocking; qa branch f60a1d6 (06d5b91 RGRP-32/33 stricter, RGRP-35..37; 5cbcb41 re-check report; f60a1d6 CON-10 pins EPS 0.02, EPS_DEC 0.5, LEAK_THRESHOLD 0.5 = PLAN-01); merged extract 703 items: expected 684 / 19 skip (model off), 703 (model on); notes N4 (out in another run folder with overwrite=True), N5 (cosmetic)
Lead decisions (qa questions): behaviour (b) and N4 stay as notes (N4 needs an explicit overwrite=True; FLEURS re-summaries go to new folders); PLAN-02 goes to the user
Done: qa Phase B on dccb66e: FAIL on B1 (containment check uses the resolved `out`, but writes use `out` as written, so `<run>/..` or `<run>/new/../..` adds entries inside the run folder; nothing is deleted); a plain ancestor `out` is safe (RGRP-32/33); notes N1 (stray `<ancestor>.tmp`), N2 (planted symlink at `<out>.tmp` followed), N3 (docstring); qa branch `qa-reviewer/phase-b-n1-n3-fix` @ 741f305 (RGRP-32..34, 678 items; merged extract 7 fail = RGRP-34)
Lead decisions: B1 is blocking; PLAN-19: an `out` that resolves to an existing directory → ValueError before computation; PLAN-20: an existing `<out>.tmp` (incl. a symlink) → ValueError before computation, plus exclusive create; both in this round; builder fixing B1 + PLAN-19/20 + N3 docstring; qa adding the PLAN-19/20 tests in parallel
Done: merges 9f40358 (TVSpeech report v2), 49a880b (N1–N3 tests), state commit be1e70d; suite 665 items: 594 / 52 fail (all need the fix) / 19 skip
Done: evaluation-analyst N1–N3 fix (`evaluation-analyst/n1-n3-fix` @ dccb66e; eval/groups.py + eval/resummarize.py only; no attribution lines): 665 pass with the model, 646 / 19 skip without; RGRP-14 still [0.754, 0.960]; data/runs untouched; open: an `out` that is an ancestor of run_dir is not refused → sent to qa to judge (blocking if anything in the run folder can be changed)
Done: user "merge and commit first": merged `evaluation-analyst/tvspeech-report-v2` and `qa-reviewer/phase-a-n1-n3` (--no-ff, via a helper agent; the merge hashes are in git log, and the next state update records them); `evaluation-analyst/tvspeech-run-2` is superseded and not merged
Waiting for: qa N1–N3 tests → user merge → evaluation-analyst fix → qa re-check → user merge → FLEURS run; TVSpeech re-report branch (supersedes `evaluation-analyst/tvspeech-run-2`); the PLAN-03 criterion [DECIDE]
Done: evaluation-analyst TVSpeech re-report (`evaluation-analyst/tvspeech-report-v2` @ 4e62beb, on 5c6ea1c; 7c05ddf carries the draft over; docs/reports/ only; no attribution lines): "Final for TVSpeech (v2)"; group CIs with counts, "undefined" below 10; date at the cut-off; overlap caveat (upper bound); fixed settings; silver-accuracy group CIs computed read-only by a side script; suite 591 / 19 skip; supersedes `evaluation-analyst/tvspeech-run-2`
Lead decisions (analyst questions): silver-accuracy group CIs are gated on the videos holding the spans the cell counts (same principle as 0004 §5.2); they stay in the side script (FLEURS has no silver labels), and the files are copied to the main checkout's data/results/ to survive worktree removal; the FLEURS report carries the 0004 §3(c) note (sentence-id grouping does not cover speakers or articles) and a note that whether the model trained on FLEURS is not stated
Waiting for: evaluation-analyst N1–N3 fix → qa re-check → user merge → FLEURS run
Done: qa N1–N3 test update (78e9801): RGRP-30 (containment check first), RGRP-31 (missing summary.json setting refused); 665 items: real code 594 pass / 52 fail (all need the fix) / 19 skip; no open questions
Done: silver group-CI files copied to the main checkout's data/results/20261126-tvspeech-full-b69f3be-silver-group-ci-5c6ea1c/ (sha256 match, git-ignored)
Done: qa N1–N3 tests (`qa-reviewer/phase-a-n1-n3` @ 2681f8d, tests/ + docs/quality/ only, no attribution lines): 653 items; real code 594 pass / 40 fail (all need the fix) / 19 skip; GRP-12 +9, RGRP-24..29; reference impl in the scratchpad only (634 pass / 19 skip with it)
Lead decisions (qa questions): a setting missing from run_manifest.json is refused (RGRP-28 stays); a setting missing from summary.json is refused with ValueError too; the containment check (out equal to or inside run_dir) comes first, in every case; qa is adding the tests for the last two
Done: user answers (verbatim): N1–N3 "Fix before FLEURS (Recommended)"; next run "Re-report TVSpeech, then FLEURS (Recommended)"
Done: pipeline-state v20 committed (5c6ea1c)
Done: user "merge and commit first": merged `evaluation-analyst/group-ci-build` (4cfa5d6) and `qa-reviewer/phase-b-group-ci-build` (9caef84), --no-ff, via a helper agent; main suite 610 items: 591 pass / 19 skip (model gate), 0 fail
Done: qa Phase B on the group-CI build: pass with notes, no blocking issues; temp merged extract 610 items: 590 pass / 20 skip (model off), 609 / 1 (model on); the extra skip is RUND-09 (extract not a git checkout); a real merge is expected to give 591 / 19 and 610; `summarize` output byte-identical; gating per §5.2 confirmed; run folder unchanged; +9 tests (RGRP-19..23) with a mutation check; notes N1 (resummarize out inside run_dir not refused), N2 (settings not cross-checked with run_manifest.json), N3 (\d matches Thai digits), N4 (deviation 3, no action), N5 (date row at the cut-off, for the re-report), N6 (private helper import, cosmetic)
Done: evaluation-analyst group-CI build (`evaluation-analyst/group-ci-build` @ 06f1832, 707feb9; eval/ only; no attribution lines): 601 pass with the model, 582 pass / 19 skip without; RGRP-14 [0.754, 0.960] with 16 groups; read-only re-summary → data/results/20261126-tvspeech-full-b69f3be-group-ci-707feb9/resummary.json (run folder hashes unchanged); group CIs: overall win rate [0.754, 0.960] (16 groups), plain [0.881, 0.974] (16), date [0.281, 0.842] (exactly 10), price and time undefined; date mean Δ and ΔDEC undefined (6 CTC / 9 decoder groups)
Lead decisions (builder questions): extra provenance keys in the resummarize document accepted; a run without a recorded manifest sha256 is refused; group keys checked over the whole manifest (fail fast); the date win-rate group CI at exactly 10 groups is reported as defined, with its count and a note that it is at the cut-off
Done: user "merge and commit first": merged `qa-reviewer/phase-a-0004-group-ci` (merge eeebffb, --no-ff, via a helper agent because the lead session has no shell); main suite 601 items: 89 fail (all missing 0004 functionality) / 493 pass / 19 skip; 0004, asr-models.md v2 and this file committed after the merge
Done: qa Phase A first delivery (`qa-reviewer/phase-a-0004-group-ci` @ 167a856, tests/ + docs/quality/ only, no attribution lines): 70 new items (GRP, CBOOT, GCI, RGRP), 579 total; real code 67 fail (missing eval.groups, cluster bootstrap, metrics.group_cis, eval.resummarize, summary keys) / 493 pass / 19 skip; reference impl only in the scratchpad (560 pass / 19 skip with it); proposed interfaces in docs/quality/catalog.md
Done: user decided the minimum group count ("Undefined below 10 (Recommended)") → 0004 §5.1; lead decisions Q2–Q5 → 0004 §5.2 (separate group_ci section; resummarize refuses a changed manifest sha256; TVSpeech ids must match the pattern; first-appearance group order, exact [0.754, 0.960])
Done: qa Phase A update (225672b, tests/ + docs/quality/ only, no attribution lines): +22 items, 601 total; real code 89 fail (all missing functionality) / 493 pass / 19 skip; with the scratchpad reference impl 582 pass / 19 skip; PLAN-17/18 closed; lead decision: mean Δ group CI gated on n_groups_ctc (0004 §5.2)
Waiting for: evaluation-analyst build of 0004 decision 3 (definition of done: GRP, CBOOT, GCI, RGRP tests); then qa Phase B → merge → TVSpeech re-report with both CIs → FLEURS run; merge of `evaluation-analyst/tvspeech-run-2` (8c96153); the PLAN-03 criterion [DECIDE], then evaluation-analyst build → qa Phase B → merge; then FLEURS run; merge of `evaluation-analyst/tvspeech-run-2` (8c96153, draft report; will be re-reported with group CIs and the upper-bound caveat); still open: the PLAN-03 criterion [DECIDE]
Done: user approved 0004 §3 grouping keys ("Approve as proposed (Recommended)") and the overlap outcome ("Caveat, then continue (Recommended)"); 0004 v2 fully Accepted (uncommitted)
Done: asr-model-scout overlap check (docs/research/asr-models.md v2 §7, uncommitted on the main checkout): verdict unknown; card says "TVSpeech is 100 % clean" with no method; GigaSpeech2 shared-channel overlap possible; decoder 462/462 reported as an upper bound; read TVSpeech metadata through the Hub dataset-viewer API (metadata only, no inference)
Done: data-curator grouping-key note (reply only, no files): TVSpeech key `clip_id.rsplit("_", 2)[0]` (18 videos / 16 scored); FLEURS `fleurs_sentence_id` (495 groups), no speaker id, gender all FEMALE
Done: user answered the gate before FLEURS (verbatim): leak rule "Keep 0.5 (Recommended)"; tie values "Fix as is (Recommended)"; CI level "Add as a second CI (Recommended)"; overlap "Check it (Recommended)" → docs/decisions/0004-tvspeech-calibration-and-group-ci.md (uncommitted)
Done: evaluation-analyst TVSpeech run (`evaluation-analyst/tvspeech-run-2` @ 8c96153, docs/reports/2026-11-25-tvspeech-run.md only, Draft, no attribution lines): run 20261125-tvspeech-full-b69f3be at commit b69f3be, git_dirty false, 570/570 clips, 0 clip errors, exit 0, 276 s; prior check passed (gap 0.00; decoder 58/58 digit, 404/404 cardinal); silver combined 455/461 (98.7 %), CTC 441/462, decoder 462/462; cardinal win rate price 1.00 (12), time 1.00 (5), phone no data, date 0.43 (69), plain 0.93 (377), overall 0.86 (463); leak posterior not bimodal on TVSpeech (253/470 spans in 0.15–0.88); 463 spans from only 16 source videos; suite 490 pass / 19 skip
Leftover: empty branch `evaluation-analyst/tvspeech-run` at b69f3be from the stopped first dispatch (no commits, no worktree); no partial run folders
Lead decision: Stage 5 step 1 runs TVSpeech only and stops. FLEURS waits for the user, because 0001 §6 and 0002 change 5 fix ε and ε_dec on TTS and TVSpeech before any FLEURS run, and keeping or changing them is the user's call
Done: user merged `evaluation-analyst/eval-build` (e35e47e), `data-curator/constants-and-fixtures` (411fcbb) and `qa-reviewer/phase-b-eval-build` (4d2c1eb); main suite 509 items: 490 pass / 19 skip (model gate), 0 fail
Done: qa re-check (fa8dcb0, tests/ + docs/quality/ only, no attribution lines): both branches pass with notes; B1, N2, N3, N4 fixed; RUND-22..27 added; merged temp checkout 509 items: 490 pass / 19 skip without the model, 509 pass with it; remaining notes R1 (gate ignores git_dirty, as decided), R2 (no git → commit "unknown" matches), N5, N6
Done: evaluation-analyst fix round 1 (5800114, eval/run.py + eval/bootstrap.py only, no attribution lines): B1 fix (a), N2 settings check in the FLEURS gate, N4 gate fields, N3 __all__; merged temp checkout 501 items: 482 pass / 19 skip without the model, 501 pass with it
Done: qa Phase B (`qa-reviewer/phase-b-eval-build` @ a478e26, tests/ + docs/quality/ only, no attribution lines): eval build FAIL on B1 (summary.json shows n_single_digit = 0; the true count is only in exclusions), data branch pass with notes (N5, N6); all safety checks OK; merged temp checkout: 501 items, 499 pass / 2 fail (RUND-06, E2E-03, both B1) with the model; EVM-44 test data fixed per cl. 14; PLAN-03 is now model-gated test E2E-01; TTS through eval.run: combined 6/6, CTC 5/6, decoder 6/6
Lead decisions (qa questions): B1 fix (a), true single-digit counts per format group and overall (0001 §8); FLEURS gate also checks that the TVSpeech run used the same eps, eps_dec, leak threshold and commit (N2), requires n_selected == n_manifest and shows n_error (N4); an undefined prior check is a STOP, as built, and qa adds a test (N1); N3 bootstrap __all__ fixed; N5/N6 left as notes
Pending user decision: PLAN-03 criterion (qa proposal: all 6 scored with one span of the right format; combined 6/6 with no tie; CTC alone misses only digit_leak spans, at most 1 of 6; alternatives: (a) combined 6/6 only, (b) also decoder alone 6/6)
Done: evaluation-analyst eval build (9db9dd3 metrics/bootstrap/run_io, 68baf0a run driver): only src/masked_asr_alignment/eval/ touched, no attribution lines, nothing in data/runs/; suite 428 / 1 / 16 without the model, 444 / 1 / 0 with it; the one failure is EVM-44, which conflicts with 0002 cl. 14; end-to-end check: TTS combined 6/6, CTC alone 5/6; 5 TVSpeech clips: 10 spans scored, silver 8/8 (1 tie, 1 latin_adjacent), prior gap 0; 0.57 s/clip TTS, 1.12 s/clip TVSpeech
Lead decisions (evaluation-analyst questions): EVM-44: the spec wins, qa fixes the test data to at least 10 decoder-decided spans and keeps the assertions; tv_arabic_digits and bpe_cross are scored, flagged and counted, not dropped; approximations under format "n/a"; the real single-digit count must reach summary.json (qa checks); exact sentence ties, variants over the token limit, clip_error (stop after more than 10) and the file-based FLEURS gate accepted as built; PLAN-03 pass criterion: qa proposes, the user decides
Resumed 2026-11-25: user "approve" after the second pause (a first dispatch earlier the same day was stopped before any commit); both agents re-dispatched with the same briefs
Done: data-curator constants-and-fixtures (74e07da; 3d4606e clips.py plain import, 74e07da data.fixtures `load_tts_fixtures`/`TtsFixture`/`build_tts_manifest` + `manifest.write_manifest_records`): only src/masked_asr_alignment/data/ touched, no attribution lines; wrote data/synthetic/tts_kanya/manifest.jsonl + manifest.meta.json, wavs and cases.json unchanged; suite 353 pass / 76 fail (eval missing) / 16 skip; qa Phase B waits for the eval delivery so both are reviewed together
Lead decisions (data-curator questions): min20 keeps the spaced text from the sanity run ("ใช้เวลา 20 นาที"); spaces are removed by normalization (0001 §3.5) and the decoder gets the same unspaced text (0002 change 3), so scored targets are identical and any BPE crossing shows up either way; fixture formats stay fixed in `fixtures.CASES` as the known truth, and qa may test that `detect_spans` agrees (a mismatch is a failure to report, not to hide); the licence string is enough for git-ignored, local, test-only files; the PLAN-03 pass criterion is for qa to propose at Phase B, the user decides
Done: user merged `alignment-engineer/align-scoring-build` (ef12aab) and `qa-reviewer/phase-b-align-scoring` (0ec6065); main suite 445 items: 353 pass / 76 fail (eval missing only) / 16 skip (model gate)
Done: qa Phase B on align/scoring: pass with notes (N1–N4), no blocking issues, all safety checks OK, sanity run reproduced exactly; suite 445 items
Lead decisions (qa questions): loader keeps the commit check, the run manifest records the weights sha256 from the download records (N3); decoder-token-limit overflows are their own counted exclusion `decoder_too_long` in eval (N4); data-curator adds a TTS fixture manifest under data/synthetic/ with the clips.py fallback change, so PLAN-03 becomes a test
Done: alignment-engineer build (2f20090): 340 pass / 76 fail (eval missing) / 9 skip; with model 349 / 76 / 0; sanity: combined scorer 6/6 TTS, CTC alone 5/6; peak 4.4 GB MPS, 0.43–0.77 s per clip
Lead decisions (alignment-engineer questions): BOOTSTRAP_SEED = 20261121; decoder sentence CE excludes <|endoftext|> (DEC-13); align.model.head_symbols/load_model_a/load_tokenizer/models_dir public for evaluation-analyst; encode_target rejects whitespace, decoder_delta needs both main scores; year spans include ปี per 0001 §4
Tracked: after the merge, data-curator replaces the clips.py fallback with `from masked_asr_alignment.constants import MAX_CLIP_SECONDS` (30.0)
Done: user merged `thai-number-builder/numbers-build` (185baaa), `qa-reviewer/phase-b-numbers-build` (ded698c) and `data-curator/numbers-coverage-scouting` (87d0556); main suite 261 pass / 155 fail (missing align, scoring, eval, constants) / 9 skip
Done: qa re-check (ee1cfa6): pass with notes; 425 items, 261 pass / 155 ModuleNotFoundError / 9 skip; one known wrong scored span (ปีที่สี่สิบล้าน → 40,000,000, recorded in 0003)
Done: thai-number-builder B1 + N1 fix (cd2ace2): 247 pass / 155 fail (missing modules) / 9 skip with F3 tests; TVSpeech 12 / 8 / 0 / 74 / 692 (+53 single-digit ordinals, left out); scored silver set unchanged except N3 → 4000
Done: qa Phase B on numbers @ 862d973: FAIL on B1 (วันที่ + number word split by newmm); claims and dry-run counts confirmed; suite 411 items: 244 pass / 9 skip / 158 fail (155 missing modules, 3 B1)
Done: thai-number-builder ":" → จุด fix (862d973); dry-run counts unchanged; lead verified only numbers/ touched, no attribution lines
Done: thai-number-builder revision (60936e1, rebased on 8dd8493): 0003 rules 1–6; 205 pass / 155 fail (missing align, scoring, eval, constants) / 9 skip; dry run FLEURS price 6 / time 21 / phone 0 / date 112 / plain 316; TVSpeech 12 / 8 / 0 / 73 / 640; TVSpeech date silver 36 digit / 33 cardinal
Done: data-curator scouting (1a3b898, docs only, nothing downloaded): no open corpus has natural phone numbers; best is Porjai Central (CC-BY-SA-4.0, 7.48 GB, read prompts: 393 phone recordings of 15 numbers, ~33k price rows, ~330 clock times mostly โมง/ทุ่ม); Stage A proposal 1.92 GB (4 Porjai shards + BOTNOI test, non-commercial, 8 kHz); lead recommends holding downloads for Gate 4 per 0003 decision 7
Done: user approved 0003 decisions 1–7 and merged `qa-reviewer/plan-13-15` (merge 8dd8493); MAN-01..10 pass on the main checkout (11 tests)
Done: thai-number-builder build (07a28f0): 164 numbers + limits tests pass, 184 total pass; dry run: phone 0 spans in both sets, price 0 FLEURS / 12 TVSpeech → 0003
Lead decisions (qa questions): PLAN-16 interface `write_run_manifest(..., data_manifests: Mapping[str, Path])` storing {dataset: {path, sha256}} accepted, for evaluation-analyst; MAN tests keep failing (not skipping) when raw/ exists but interim/ is missing, so a missing data build is visible
Done: user merged `data-curator/data-build` and `qa-reviewer/phase-b-data-build`; 0002 decision G accepted; `__pycache__/` added to .gitignore
Done: data-curator build (3442235): FLEURS 1,447 kept / 13 dropped, TVSpeech 570; manifests in data/interim/manifests/; qa Phase B: pass with notes (N1–N6 non-blocking), 41 pass / 9 skip / 298 fail (missing modules only)
Done: user merged `qa-reviewer/phase-a-0001-tests` (merge ea7fb01); 0002 decision F accepted
Done: qa-reviewer round 2 (23524ba): 348 tests; lead re-ran plain `uv run --frozen pytest`: 29 pass, 9 skipped (model gate), 310 fail (309 missing modules, DATA-06 no FLEURS loader); only tests/ and docs/quality/ touched; based on f2b44a7
Done: 0002 decision E accepted; docs + pyproject.toml/uv.lock committed on the main branch
Done: qa-reviewer 0002 update (c51d510): 334 tests in 17 files; branch touches only tests/ and docs/quality/
Done: 0002 accepted; pyarrow 26.0.1 + dev pytest 9.2.0 added to pyproject.toml/uv.lock (uncommitted, main checkout)
Done: qa-reviewer Phase A (8bfa7e3): 261 tests, 233 fail on missing modules as expected; needs pytest dev group + pyarrow in pyproject/uv.lock
Done: alignment-engineer decoder smoke test (d1d9773): decoder right on 6/6 TTS clips incl. both years; TTS fixtures copied to data/synthetic/tts_kanya/ (0001 decision 5)

### Pending user decisions
| # | Question or item | Raised by | Since |
|---|---|---|---|
| 1 | ~~Merge branch `data-curator/dataset-proposal` (74d0b07)~~ decided 2026-11-26: merge | research-lead | 2026-11-20 |
| 2 | ~~Merge branch `data-curator/gate1-downloads` (849168a)~~ decided 2026-11-26: merge | research-lead | 2026-11-20 |
| 3 | ~~Merge branch `alignment-engineer/model-a-smoke-test` (d1d9773)~~ decided 2026-11-26: not merged (superseded) | research-lead | 2026-11-21 |

### Gate 1 model download + smoke test (done 2026-11-21)
- Model A @ pinned revisions → models/ (encoder model.safetensors 3.06 GB incl. decoder, head 117 MB), SHA256 verified; downloaded with HF_HUB_DISABLE_XET=1 after Xet stalled
- MPS emissions 0.23 s/clip; forced_align CPU-only; peak footprint 2.8 GB
- Blocking finding: head writes Arabic digits for years/dates ("digit leak") → 0001 §7

### Gate 1 downloads (done 2026-11-20)
- FLEURS th_th test + dev @ 70bb2e8: 1,460 clips, 4.85 h, 16 kHz, 842.5 MB, hashes verified → data/raw/fleurs_th_th/
- TVSpeech test @ b5cca17: 570 clips, 3.75 h, 16 kHz, max 29.74 s, 431.6 MB, hash verified → data/raw/tvspeech/

### Decisions
| Date | Decision | Record |
|---|---|---|
| 2026-11-25 | 0004: leak threshold stays 0.5; ε 0.02 and ε_dec 0.5 fixed before FLEURS; group-level cluster-bootstrap CI added as a second CI (keys pending); training-overlap check by asr-model-scout | docs/decisions/0004-tvspeech-calibration-and-group-ci.md |
| 2026-11-20 | Gate 1 accepted: model A only; Minimal data (≈1.5 GB); non-commercial research, share-alike OK, no gated/account data; no test set for now | docs/decisions/0000-gate-1-model-and-data.md |
| 2026-11-21 | 0003 accepted: "N ปี" → plain, date = calendar only; clock-time pair as built; TVSpeech Arabic digits kept and flagged `tv_arabic_digits`; "สามสี่" pairs are approximations unless a date cue precedes (excluded, counted); 4-digit year rule only without a following unit; more currencies, เหรียญ only as เหรียญสหรัฐ; continue build + data-curator scouting, revisit at Gate 4 | docs/decisions/0003-number-formats-and-coverage.md |
| 2026-11-21 | 0002 decision G accepted: clarification 17 (§3.5 also removes U+200B, U+200C, U+200D, U+FEFF) | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | 0002 decision F accepted: clarifications 12–16 (deciding scorer's tie only in span-vs-sentence; bpe_cross denominator; bootstrap skips empty resamples, CI undefined below 10 decoder spans; bpe_cross out of decoder flip share; bpe_cross if either candidate crosses) | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | 0002 decision E accepted: clarifications 7–11 (decoder cross-check vs its own sentence CE; mean Δ per scorer; bpe_cross share two ways; agreement excludes either-scorer ties; model tests gated by MASKED_ASR_RUN_MODEL=1) | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | 0002 accepted: Whisper decoder scores all spans, decides digit_leak spans; summed span CE; ε_dec 0.5 [to calibrate]; clarifications 1–6; pyarrow + pytest added | docs/decisions/0002-decoder-scorer-for-digit-leak.md |
| 2026-11-21 | Gate 2 accepted: digit-leak spans flagged and excluded, plus a Whisper-decoder smoke test; add pyarrow; main measure = mean per frame over the common window W; drop the 13 clips over 30 s; TTS clips kept as local fixtures | docs/decisions/0001-scoring-method.md |

### History
| Date | From stage | To stage | Why |
|---|---|---|---|
| 2026-11-20 | — | START | Team created; roster v1 approved |
| 2026-11-20 | START | SCOUTING | User: "start stage 1 scouting". Dispatched asr-model-scout and data-curator (Phase 1, propose only; no downloads) |
| 2026-11-20 | SCOUTING | GATE_1 | Both proposals complete. Answered internally: Mac is M4 Pro, 24 GB RAM (covers all candidates) |
| 2026-11-20 | GATE_1 | METHOD_SPEC | User: "go with your recommendations" |
| 2026-11-21 | METHOD_SPEC | GATE_2 | Downloads and smoke test done; 0001 drafted (Proposed) |
| 2026-11-21 | GATE_2 | TEST_SPEC | User: "approve". Dispatched qa-reviewer Phase A; alignment-engineer decoder smoke test (approved in 0001 decision 1) |
| 2026-11-21 | TEST_SPEC | BUILD | User: "merge and approve". Merged Phase A tests (ea7fb01, 348 tests); dispatched data-curator build |
| 2026-11-26 | GATE_MERGE (FLEURS report) | GATE_4 | User: "merge and commit first". FLEURS report and its qa review merged |
| 2026-11-26 | EXPERIMENT step 2 | QUALITY_CHECK (FLEURS report) | FLEURS run done; qa fail on wording (B1), fix round 1, re-check pass with notes |
| 2026-11-26 | GATE_MERGE (N1–N3 fix) | EXPERIMENT step 2 | User: "Merge and commit (Recommended)"; FLEURS run dispatched |
| 2026-11-26 | GATE_MERGE (TVSpeech report, N1–N3 tests) | BUILD (N1–N3) | User: "merge and commit first". Final TVSpeech report and N1–N3 tests merged |
| 2026-11-26 | GATE_MERGE (0004 build) | EXPERIMENT | User: "merge and commit first". Group-CI build and its qa tests merged |
| 2026-11-26 | BUILD (0004) | QUALITY_CHECK → GATE_MERGE | Build delivered; qa Phase B pass with notes |
| 2026-11-26 | GATE_MERGE (0004 tests) | BUILD (0004) | User: "merge and commit first". Merged qa Phase A tests (eeebffb); docs committed |
| 2026-11-25 | GATE before FLEURS | TEST_SPEC (0004) | User approved 0004 incl. §3 keys and the overlap caveat; dispatched qa-reviewer Phase A |
| 2026-11-25 | EXPERIMENT step 1 | GATE before FLEURS | TVSpeech run done, prior check passed; calibration questions for the user |
| 2026-11-25 | BUILD done | EXPERIMENT step 1 | User: "go next". Dispatched evaluation-analyst: full TVSpeech run and draft report, no FLEURS |
| 2026-11-25 | BUILD step 4 | BUILD done | User: "merge and commit first". Eval build, data fixtures and their qa tests merged |
| 2026-11-25 | BUILD step 3 done | BUILD step 4 | User: "approve" (after two pauses). Dispatched evaluation-analyst (eval build) and data-curator (constant import + TTS fixtures) |
| 2026-11-22 | BUILD step 3 | BUILD step 3 done | User: "merge and commit". Align/scoring build and its qa tests merged |
| 2026-11-22 | BUILD step 2 | BUILD step 3 | User: "approve". Dispatched alignment-engineer |
| 2026-11-21 | BUILD step 2 | BUILD step 2 done | User: "merge and commit". Numbers build, its qa tests and the data scouting merged; 0003 committed |
| 2026-11-21 | BUILD step 1 | BUILD step 2 | User: "merge, approve and commit". Data build merged; dispatched thai-number-builder |
