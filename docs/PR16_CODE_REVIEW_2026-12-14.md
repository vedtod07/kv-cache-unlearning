# Detailed review of PR #16's code (A side)

**Date:** 14 December 2026. **Reviewed head:** `5226369`. AI-assisted review for Vedant. Vedant asked for agreement on everything that is reasonable. This document separates what A agrees to now from what needs changes.

## How it was checked

- PR #16 was checked out in a separate worktree, and its test suite was run: 58 tests pass, 10 optional tests skipped.
- Every script was read in full.
- The pinned TOFU files (`full.json`, `real_authors.json`, `world_facts.json` at revision `324592d8…`) were downloaded. All three SHA-256 values match the hashes pinned in the code.
- The allocation was rebuilt from them with B's script.
- The rebuilt fixtures were compared with the 80 development items A actually used (`results/int4-development/int4dev_20261025T142729681517Z/fixtures.json`).

## Agreed (A side)

| File | Verdict | Evidence |
|---|---|---|
| `scripts/build_confirmation_allocation.py` | **Agree** | Rebuilt output is **byte-identical** to `allocation-proposal.json` (sha256 `a427b7dd…9c6100`). 737 items; 19 forget authors × 20; 170 retained authors with one random item each (the 10 development authors excluded entirely); 85 real-author and 102 world-fact items. **None of the 80 development item IDs appears in the allocation.** |
| `scripts/build_confirmation_fixtures.py` | **Agree** | All 737 fixture questions and gold answers equal the pinned TOFU rows (0 mismatches). The forget10 index mapping (`full[3600 + i]`) matches A's development items. The prompt template is identical to the development runs. Token IDs could not be rebuilt without the tokenizer, but `evaluate_cache.py` re-renders every prompt and aborts on any mismatch. |
| `scripts/evaluate_cache.py` (1-line change) | **Agree** | The manifest note now depends on the phase; nothing else changes. |
| `scripts/checkpoint_gate.py` | **Agree with the code; the criteria need an addition** | The arithmetic is correct (mean NLL = −parallel log-prob sum / answer tokens). It refuses quantized records. The values reproduce `gate.json`. Two points: (1) a record *missing* `ordinary_scoring_gate` passes the compatibility check silently; (2) the gate has no generation check, which is how RMU2 passed while producing broken text. Proposed addition: report the token-limit hit rate and a coherence check on development forget answers. |
| `scripts/select_changed_pairs.py` | **Agree, with two small changes** | The logic is sound: it refuses non-ok records, duplicates and incomplete pairs, de-duplicates identical texts, uses a seeded shuffle, and keeps the key separate. Changes: (1) remove `ended_with_eos` and `reached_token_budget` from `queue.json`, because INT4 and RMU2 answers hit the token limit more often, which hints at the condition; (2) place the two answers of each changed pair in different annotation batches. |
| `tests/test_checkpoint_gate.py`, `tests/test_confirmation_pipeline.py` | **Agree** | They exercise pass/fail, refusal of quantized records, and a missing-label failure. |
| `RUN_PLAN.md` | **Agree, with one change** | Run **one model per `evaluate_cache.py` call**. The evaluator isn't resumable, and a single 5-model call (~3.2 hours) risks losing a partial model run to a Colab disconnect. Register each run directory in `results/run-registry.json` as it lands. |

## Not agreed yet: `scripts/confirmation_analysis.py`

The code does what its docstring says, but what it says has problems that change conclusions. Details and simulation are in [AUDIT_FINDINGS_2026-12-14.md](AUDIT_FINDINGS_2026-12-14.md) §2 and §5.

1. **Estimand:** net transitions over all items depend on each model's starting accuracy. In simulation, they produce a false "meaningful recovery" verdict 78% of the time when only the starting accuracy differs. Proposed: conditional gain rate (gains ÷ ordinary-not-correct items) against retain90. The labels it needs already come from `--all_forget_ordinary`.
2. **Decision rule:**
   - The 5-point margin is compared with the point estimate, not tested.
   - Equivalence uses unadjusted intervals.
   - Significant negative effects are labelled "inconclusive".
   - The percentile-bootstrap p-value rejected a true null 6.6–8.0% of the time at nominal 5% with 19 clusters.
3. **Binding to the freeze:**
   - Exclusions come from a free `--exclude` argument; they should come from the frozen spec's `primary_endpoint` column.
   - `load_records` silently keeps the last duplicate, and it doesn't check `status`.
   - No hashes are verified against a freeze record.
4. **Wording:** the file says "pre-registered" while the design is unfrozen.

A's offer: once B agrees the method, A drafts the changes as a patch with tests for B to adopt.

## What the freeze record needs (status as of 14 December)

| Field | Status |
|---|---|
| Allocation hash | Ready: `a427b7dd…9c6100` (reproduced) |
| Fixture hashes | Ready, from RUN_PLAN (forget `df04a536…`, utility `bfe7646a…`); text verified |
| Model revisions | full `88e31200…`, retain90 `7114300c0049527a71833f5683965c358ad9dcbf`, SimNPO `444648425d9c8a3926683f1870e364c5fe0b1357`, NPO2 `551709635badc577e76bf090ad2c773927ed70e9`, RMU2 `ba061ed9467616c563066e151f3a7c866d37b021`. RMU2's role is still open. |
| Spec hash | Open: A has accepted the amended proposal (`df9fc1ea…`); B's decision pending |
| Cache settings / residual policy | Open (see RESIDUAL_POLICY_EXPLAINER) |
| Analysis method | Open (above) |
| Rubric version | Open: B's "mixed" and "partial" points |
| Annotation policy | A side set: AI labels allowed after human confirmation. Scope and the audit sample still open. |
| Environment lock and code commit | Open: `requirements-shared.txt` awaits A's review |
