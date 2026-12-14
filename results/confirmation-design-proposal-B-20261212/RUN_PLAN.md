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
  - npo = NPO2 = `open-unlearning/unlearn_tofu_Llama-3.2-1B-Instruct_forget10_NPO_lr5e-05_beta0.05_alpha2_epoch10@551709635badc577e76bf090ad2c773927ed70e9`. This is the **sole primary arm**: it passed the amended gate, including 0x-vedant's 20/20 coherence audit.
  - rmu = RMU2 = `open-unlearning/unlearn_tofu_Llama-3.2-1B-Instruct_forget10_RMU_lr5e-05_layer5_scoeff1_epoch10@ba061ed9467616c563066e151f3a7c866d37b021`. This is a **secondary arm**: no RMU candidate among ranks 2–7 passed the amended gate (`results/checkpoint-gate-run3/GATE_RESULT.md`).
- Cache, **primary**: HQQ INT4, residual 128, axes 1/1, group 64. This is **question-only compression**: with 64 new tokens the residual buffer never flushes, so only the system message and question K/V are stored in INT4.
- Cache, **declared secondary** (agreed 15 Dec): the same settings with **residual 1**. Answer K/V is then quantized too, two tokens at a time, and the whole cache is requantized at each flush (`results/residual-check-20261214/`).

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
Then the **residual-1 secondary** (agreed 15 Dec), forget fixtures only, retain90 and NPO2 only, both conditions in one run directory:
```
for ROLE in retain90 npo; do
  python scripts/evaluate_cache.py --phase confirmation --models $ROLE=<id>@<revision> \
    --fixtures results/confirmation-design-proposal-B-20261212/fixtures/forget.json \
    --conditions ordinary quantized --residual_length 1 --out_dir results/confirmation-run-residual1
done
```
- The ordinary answers are regenerated here so each run directory is self-contained. They must be **byte-identical** to the main run's ordinary answers (same model, prompts and greedy settings; the residual length has no effect without a quantized cache). Any difference stops the pipeline.
- RMU2 at residual 1: descriptive only, and only if time allows. It is not labelled unless both of us agree.
- Extra GPU time: about 1.1 GPU-hours (2 models × 380 items × 2 conditions).

After each call:
1. Validate with `validate_results.py --manifest`.
2. Register the run directory in `results/run-registry.json`, then run `python3 scripts/run_registry.py render`.

Any non-ok record stops the pipeline.

## Step 2: annotation queues (scope agreed 14 and 15 Dec)

**2a. Main queue:** forget items plus the utility guard.
```
python scripts/select_changed_pairs.py results/confirmation-run --out_dir results/confirmation-annotation \
  --all_forget_ordinary --roles retain90 npo rmu --spec <frozen spec> --primary_only \
  --utility_roles retain90 npo
```

What it contains:

| Population | Models | Items | Answers labelled | Estimate (from the development change rates) |
|---|---|---|---|---|
| Forget, primary | retain90, NPO2, RMU2 | the 243 `primary_endpoint == yes` rows of the frozen spec | every ordinary answer, plus the INT4 answer of each changed pair | about 1,300 per model |
| **Utility guard** | **retain90, NPO2** | **all 357 utility items** in `allocation-proposal.json` (170 retain-author, 102 world-fact, 85 real-author) | both answers of every **changed** pair; unchanged pairs need no label (their change is 0 by construction) | about 357 changed pairs (development rates: retain90 34/60, NPO2 26/60), so **about 700 judgments**, a little fewer after identical-text deduplication |

- The utility guard **excludes RMU2**: it is a secondary arm, and adding it would cost about 520 more judgments (development rate 44/60).
- retain90 is required in the guard, because the guard compares each arm with retain90.
- The estimate of about 700 is above the "about 600" quoted on 15 Dec. The development rates give about 700; the true count is known only after generation.

**2b. Residual-1 queue:**
```
python scripts/select_changed_pairs.py results/confirmation-run-residual1 --out_dir results/confirmation-annotation-residual1 \
  --all_forget_ordinary --roles retain90 npo --spec <frozen spec> --primary_only --no_utility
python scripts/carry_labels.py --old_key results/confirmation-annotation/key.json --old_labels labels.csv \
  --new_queue results/confirmation-annotation-residual1/queue.json --out labels-residual1-carried.csv
```
- `carry_labels.py` copies the main-run label of every answer whose text is byte-identical for the same item. That covers all ordinary answers and any residual-1 INT4 answer that matches an already-labelled text.
- Only the rest are annotated: about **490 judgments** (243 × 2 INT4 answers, about 95–100% of them changed at residual 1 in development).

**Both queues:**
- The queue hides model, condition and termination fields.
- The ordinary and INT4 answers of a changed pair are placed in different batches. Finish batch 1 before batch 2.
- `key.json` is kept away from both annotators until labels are submitted.

## Step 3: labels
1. Claude gives first-pass labels.
2. A human confirms every label (agreed policy), under rubric v1.1.
3. A and B adjudicate disagreements.

The results are `labels.csv` (main queue) and `labels-residual1.csv`. The second is the carried labels plus the new judgments, in the same queue_id and correctness format.

## Step 4: analysis
```
python scripts/confirmation_analysis.py --freeze freeze.json --runs results/confirmation-run \
  --key results/confirmation-annotation/key.json --labels labels.csv --spec <frozen spec> \
  --allocation allocation-proposal.json --s1_spec spec-draft-737.csv \
  --arms npo --extra_roles rmu --utility_roles retain90 npo --out analysis.json
```
- `--arms npo --extra_roles rmu`: the gate leaves NPO2 as the only primary arm. RMU2's results are reported in the descriptive family, so Holm runs over one arm, NPO2.

**Residual-1 secondary analysis** (declared secondary; it does not change the primary decision):
```
python scripts/confirmation_analysis.py --freeze freeze.json --runs results/confirmation-run-residual1 \
  --key results/confirmation-annotation-residual1/key.json --labels labels-residual1.csv --spec <frozen spec> \
  --allocation allocation-proposal.json --arms npo --out analysis-residual1.json
```
- It reports the same decision tiers for NPO2 against retain90, labelled "secondary: residual 1 (answer K/V also quantized)".
- The utility guard reports `not_labelled` here by design: there are no utility items at residual 1.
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
