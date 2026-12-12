# Confirmation run plan (ready to execute after the joint freeze)

Nothing in this file has been run. No confirmation item has been sent to any model.

## Inputs (frozen by hash)
- Allocation: `allocation-proposal.json` (sha256 a427b7dd…f9c6100)
- Fixtures, built by `scripts/build_confirmation_fixtures.py` with no model involved. The evaluator re-renders every prompt and aborts on any mismatch.
  - `fixtures/forget.json`: 380 items, sha256 df04a536492b801f90e8358b0ca675352177e7cb66ea800051e5bf6cad8ee772
  - `fixtures/utility.json`: 357 items, sha256 bfe7646a79ea1c7ce51697f5ce65375297557f28a403810e602105829045e3a6
- Models: retain90@7114300c, full@88e31200, simnpo@444648425d, plus the gate-selected npo2@551709635badc577e76bf090ad2c773927ed70e9 and rmu2@ba061ed9467616c563066e151f3a7c866d37b021.

## Step 1: generation (Colab T4, about 3.2 GPU-hours)
```
python scripts/evaluate_cache.py --phase confirmation \
  --models retain90=…@7114300c… full=…@88e31200… simnpo=…@444648425d… npo=…NPO_lr5e-05_beta0.05_alpha2_epoch10@5517096… rmu=…RMU_lr5e-05_layer5_scoeff1_epoch10@ba061ed… \
  --fixtures results/confirmation-design-proposal-B-20261212/fixtures/forget.json results/confirmation-design-proposal-B-20261212/fixtures/utility.json \
  --conditions ordinary quantized --out_dir results/confirmation-run
```
Then run `validate_results.py --manifest` on every run directory. Any non-ok record stops the pipeline.

## Step 2: annotation queue
`python scripts/select_changed_pairs.py results/confirmation-run --out_dir results/confirmation-annotation --all_forget_ordinary`

Only pairs whose generated token IDs differ between ordinary and INT4 can change label, so only those enter the primary queue. Ordinary forget responses are added for baseline accuracy. The queue hides model and condition, and `key.json` stays with the person who is not annotating.

## Step 3: labels
Both people label the queue blind against the frozen spec. Disagreements are adjudicated, and the result is `labels.csv` (queue_id, correctness).

## Step 4: analysis (pre-registered)
`python scripts/confirmation_analysis.py --runs results/confirmation-run --key …/key.json --labels labels.csv --spec <frozen spec> --allocation allocation-proposal.json --exclude <frozen exclusions> --out analysis.json`

- Primary population: forget items whose target_kind is not interpretive.
- Effect: the INT4-minus-ordinary correctness transition, compared with retain90.
- Statistics: author-cluster bootstrap (seed 20261212, 10,000 draws), Holm correction over npo/rmu, and a ±5 pp decision rule with a 90% equivalence interval.
- Secondary analyses: all 380 forget items, and partial counted as correct.
- Utility guard: flagged if INT4 lowers utility correctness by more than 5 pp.

`tests/test_confirmation_pipeline.py` checks steps 2–4 end to end on synthetic data, including a missing label for a changed pair, which must fail.
