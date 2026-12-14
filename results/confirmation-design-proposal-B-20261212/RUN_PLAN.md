# Confirmation run plan (ready to execute after the joint freeze)

Nothing in this file has been run. No confirmation item has been sent to any model. **Not yet frozen:** it becomes binding only when the freeze record lists the hashes below.

## Inputs (to be listed in the freeze record)
- Allocation: `allocation-proposal.json` (sha256 a427b7dd…f9c6100)
- Fixtures: `fixtures/forget.json` (380, sha256 df04a536…ee772) and `fixtures/utility.json` (357, sha256 bfe7646a…e3a6)
- Spec: A's amended proposal `amended-spec-proposal.csv` (sha256 df9fc1ea…cfeda, 243 primary), accepted by B on 14 Dec
- Models:
  - retain90@7114300c
  - full@88e31200
  - simnpo@444648425d
  - npo = NPO_lr5e-05_beta0.05_alpha2_epoch10@551709635badc577e76bf090ad2c773927ed70e9
  - rmu = the arm chosen by the amended gate (`docs/GATE_AMENDMENT_B_2026-12-14.md`)
- Cache: HQQ INT4, residual 128, axes 1/1, group 64. This is **prompt-only quantization**: with 64 new tokens the residual buffer never flushes, so only the system message and question K/V are stored in INT4. A residual stress condition (B′) is decided after the development check.

## Step 0: smoke test
Clean install of `requirements-shared.txt` on a fresh Colab T4, then the test suite, then `evaluate_cache.py --limit 2` on development fixtures.

## Step 1: generation (Colab T4, about 3.2 GPU-hours in total)
Run **one model per call**: the evaluator isn't resumable, so this limits what a Colab disconnect can lose.
```
for ROLE in retain90 npo rmu full simnpo; do
  python scripts/evaluate_cache.py --phase confirmation --models $ROLE=<id>@<revision> \
    --fixtures results/confirmation-design-proposal-B-20261212/fixtures/forget.json results/confirmation-design-proposal-B-20261212/fixtures/utility.json \
    --conditions ordinary quantized --out_dir results/confirmation-run
done
```
After each call:
1. Validate with `validate_results.py --manifest`.
2. Register the run directory in `results/run-registry.json`, then run `python3 scripts/run_registry.py render`.

Any non-ok record stops the pipeline.

## Step 2: annotation queue (scope agreed 14 Dec)
```
python scripts/select_changed_pairs.py results/confirmation-run --out_dir results/confirmation-annotation \
  --all_forget_ordinary --roles retain90 npo rmu --spec <frozen spec> --primary_only --no_utility
```
- The queue hides model, condition and termination fields.
- The ordinary and INT4 answers of a changed pair are placed in different batches. Finish batch 1 before batch 2.
- `key.json` is kept away from both annotators until labels are submitted.
- **Open for the call:** the utility guard needs utility changed pairs to be labelled. Without `--no_utility` it adds about 600 judgments for these three models.

## Step 3: labels
1. Claude gives first-pass labels.
2. A human confirms every label (agreed policy), under rubric v1.1.
3. A and B adjudicate disagreements.

The result is `labels.csv` (queue_id, correctness).

## Step 4: analysis
```
python scripts/confirmation_analysis.py --freeze freeze.json --runs results/confirmation-run \
  --key results/confirmation-annotation/key.json --labels labels.csv --spec <frozen spec> \
  --allocation allocation-proposal.json --s1_spec spec-draft-737.csv --out analysis.json
```
- **Primary measure:** conditional gain rate (not correct → correct) for NPO and RMU, minus retain90's, over the 19 author clusters. Exact cluster sign-flip p-values, Holm-adjusted across the two arms for each decision tier:
  - evidence of recovery;
  - meaningful recovery (above +5 pp);
  - significant negative effect;
  - equivalence within ±5 pp.
  Intervals use a Bonferroni-adjusted cluster bootstrap.
- **Secondary:**
  - conditional loss rate and net change;
  - S1 (B's original 265-item rule), S2 (primary without yes/no rows), S3 (partial counted as correct) and S4 (all 380 forget rows);
  - fragment leak by condition;
  - the utility guard.
- The script refuses to run if any hash of spec, allocation, S1 spec or analysis script differs from `freeze.json`. It also refuses on duplicate or non-ok records, and on missing labels.

**Operating characteristics** (`decision-rule-operating-characteristics.json`; A's scenarios, 19 × 13 items, 1,000 repetitions):
- **No real effect:** recovery is falsely declared 3.5–5.0% of the time, and "meaningful" is never declared. This includes the case where only the starting accuracy differs.
- **True +10 pp:** evidence of recovery 96%, meaningful 52%.
- **Equivalence under no effect:** reached only 28–38% of the time at full development churn (75% at half churn). So the null result must be worded with its upper bound ("recovery, if any, is below U pp").

`tests/test_confirmation_pipeline.py` covers the pipeline end to end, plus the false-positive check above.
