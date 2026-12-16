# Project status: 17 December 2026

**Stage:** the design is frozen and all confirmation runs are generated and validated. The main annotation queue is built. **Labelling has not started, and no confirmation result exists yet.** Nobody has read any confirmation output: every check so far used scripts, counts and hashes.

This page replaces the 18 November status. Older dated reports in `docs/` are historical snapshots.

## Where we are

| Step | State | Evidence |
|---|---|---|
| 1. Development study (480 answers, 1 author) | ✅ done (Oct–Nov) | `results/A-accepted-development-20261102/` |
| 2. Checkpoint gate: choose the NPO and RMU arms | ✅ done (12–14 Dec) | `docs/GATE_AMENDMENT_B_2026-12-14.md`, `results/checkpoint-gate-run3/gate-final.json` |
| 3. Forget-item spec: 243 primary items | ✅ agreed (14–15 Dec) | `docs/A_FORGET_SPEC_RESOLUTIONS_2026-12-14.md` |
| 4. Rubric v1.1: correctness and behaviour | ✅ agreed (15 Dec) | `docs/RUBRIC.md` |
| 5. Smoke test on a fresh T4 (RUN_PLAN step 0) | ✅ passed; PR #20 under review | `results/smoke-20261215/` (PR #20) |
| 6. **Freeze**: both signatures, 17 hashed files | ✅ **merge commit `bc4fcd4`** (16 Dec) | `results/freeze/freeze-record-20261215.json` |
| 7. Confirmation generation (RUN_PLAN step 1) | ✅ 18 run directories, all valid | PR #23; `results/confirmation-run*/` |
| 8. Main annotation queue (step 2a) | ✅ built (17 Dec); key withheld | `results/confirmation-annotation/KEY_COMMITMENT.md` |
| 9. Labelling: Claude first pass, human confirmation, adjudication (step 3) | ⏳ **next** | — |
| 10. Secondary queues and pooled sheet (step 2b) | ⏳ after the main labels | — |
| 11. Analysis: three `confirmation_analysis.py` runs (step 4) | ⏳ | — |
| 12. Paper | ✏️ draft structure written | `docs/PAPER_DRAFT.md` |

## What was generated

The confirmation runs (vedtod07, 15–16 Dec, three Colab T4 runtimes, all from master `5af96bf`):

| Run | Models | Items | Conditions | Answers |
|---|---|---|---|---|
| Main | retain90, NPO2, RMU2, full, SimNPO | 737 (380 forget, 357 utility) | ordinary vs HQQ INT4, residual 128 | 7,370 |
| Residual-1 (secondary) | retain90, NPO2 | 380 forget | ordinary vs HQQ INT4, residual 1 | 1,520 |
| Weight-4 (secondary positive control) | retain90, NPO2 | 380 forget | FP32 vs 4-bit weights, ordinary cache | 1,520 |

0x-vedant checked all 18 directories with scripts:
- frozen commit, model revisions and fixture hashes;
- identical arguments across calls;
- the same environment;
- 0 failed items and 0 scoring-gate failures;
- the validator exits 0 everywhere.

The ordinary answers of both secondaries are byte-identical to the main run's (380/380 for each model). That is what RUN_PLAN requires, and it lets those labels carry over.

## Main annotation queue

- **2,073 judgments:** 1,396 forget and 677 utility guard, split into batch 1 (1,070) and batch 2 (1,003).
- The queue hides model, condition and termination fields.
- `key.json` is held by 0x-vedant. Its sha256 (`23f34597…fecaf3`) is committed, and the file will be published only after adjudication.
- **Blinding is procedural.** The run data on master would let anyone map a queue row back to its model, so the labelling side works from `queue.json` and the rubric only, without access to the repo.

## Deviations to report (all logged in `docs/LOG.md` and `docs/DECISIONS.md`)

1. **Early start.** Generation started on 15 Dec at 14:43 UTC, before the freeze merge, from code byte-identical to the frozen files.
2. **One output folder per model.** RUN_PLAN's loop reused one `--out_dir`, which the evaluator refuses. RUN_PLAN stays as frozen.
3. **Three runtimes.**
   - Colab ended two runtimes mid-call. Both partial calls were discarded unread and rerun from scratch.
   - The pip freezes were restored from setup copies and verified by sha256.
4. **Checkpoint gate amendment (14 Dec).** Token-budget and coherence criteria were added before any rerun output existed. RMU2 failed the amended gate and no other RMU candidate passed, so RMU2 is reported descriptively.

## Open questions

- Who does the human confirmation of every label (step 3.2)? This was asked of vedtod07 on 17 Dec.
- PR #20 (smoke test): reviewed, waiting to be merged and registered.

## Known gaps (for the paper's limitations)

- **Scope:**
  - one 1B model (Llama-3.2-1B-Instruct);
  - one benchmark (TOFU forget10, 19 authors);
  - one checkpoint per method;
  - one quantizer (HQQ INT4);
  - prompt-only quantization at residual 128.
- **Annotation:**
  - labels start from an AI first pass;
  - the only agreement figure so far is AI against AI (116/120 in development);
  - human inter-annotator agreement is not yet measured.
- **Not done:**
  - official TOFU metrics;
  - GradDiff;
  - INT8 and INT2;
  - a second model family;
  - KIVI or quanto backends.
- **Novelty:** the screen so far reads abstracts only. Full-text checks of Alignment Collapse (arXiv:2606.09864) and Beyond Forget Scores are still needed before any novelty claim.
- **Repository:**
  - no CI and no LICENSE;
  - the run registry, venue notes and the latest development labels are on the review branch, not yet on master.

## Next, in order

1. **Labelling:** vedtod07 runs the Claude first pass on `queue.json`, batch 1 before batch 2. 0x-vedant runs the label checks with the key. Then human confirmation and adjudication.
2. Publish `key.json` (its hash must match), build 2b, and label the pooled secondary sheet.
3. Run the three analyses: main, residual-1 and weight-4.
4. Write up: fill in the results of `docs/PAPER_DRAFT.md`, then the full-text novelty check, then submission (an ICML 2027 workshop, or TMLR as fallback).

**Branches:**
- master is at `c4ea79c`;
- the review branch `a/forget-spec-crosscheck-20261213` adds the registry, logs and annotation queue.
