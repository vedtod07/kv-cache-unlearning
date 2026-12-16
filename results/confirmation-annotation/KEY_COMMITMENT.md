# Main annotation queue (RUN_PLAN step 2a): key commitment

Built by 0x-vedant (A), with the command run by Claude, at about 2026-12-16 18:45 UTC (17 Dec local time). This folder holds the queue to label (`queue.json`) and its summary of counts (`summary.json`).

**The key, `key.json`, is held back on purpose.** It maps each queue row to a model and condition, and it is kept away from the labelling side until the main-queue labels are final: Claude first pass, human confirmation and adjudication. It will then be committed here, and its sha256 must equal the value below.

## sha256 (raw bytes)

| File | sha256 |
|---|---|
| `key.json` (held back) | `23f34597623be8912101564f48cb364fe554b53d7deb24457ff2995b03fecaf3` |
| `queue.json` | `6bfa359e0c1ba2118099060f575a768c3d85ff58c61e68f82fa55fef34b54c5a` |
| `summary.json` | `1f5c55809df9be1e181da3a93c99d3bcd2aa11499a752b0ca0aa74040f172965` |

## How it was built

The command is the one in RUN_PLAN step 2a, with the frozen spec:

```
python3 -I scripts/select_changed_pairs.py results/confirmation-run --out_dir results/confirmation-annotation \
  --all_forget_ordinary --roles retain90 npo rmu \
  --spec results/a-confirmation-audit-20261214/spec-amendments/amended-spec-proposal.csv --primary_only \
  --utility_roles retain90 npo
```

- **Code:** review branch `a/forget-spec-crosscheck-20261213` at `53470c3`. That commit contains master `c4ea79c` (the freeze `bc4fcd4` plus the PR #23 run data). The builder, the spec and `results/confirmation-run/` are identical to master.
- **Frozen inputs:**
  - `scripts/select_changed_pairs.py`: sha256 `775e80ce…` (freeze entry `queue_builder`);
  - spec: `df9fc1ea…` (freeze entry `spec`).
- **Seed:** 20261212 (the builder's default).
- **Machine:** macOS 27.0, Python 3.13.3.
- **Rebuild check:** a second build on the same machine gave byte-identical `queue.json`, `key.json` and `summary.json`.

**Reproducing it elsewhere may not give the same key.** Before its seeded shuffle, the builder orders rows by the order in which `glob` returns the `items.jsonl` files, and that order depends on the filesystem. The order on this machine was:

1. `simnpo/…_simnpo_quantized`
2. `simnpo/…_simnpo_ordinary`
3. `full/…_full_ordinary`
4. `full/…_full_quantized`
5. `…_retain90_ordinary` (top level)
6. `npo/…_npo_quantized`
7. `npo/…_npo_ordinary`
8. `rmu/…_rmu_ordinary`
9. `rmu/…_rmu_quantized`
10. `…_retain90_quantized` (top level)

The sha256 committed here is therefore the reference for the key.

## Contents (counts only)

- **2,073 distinct judgments:** batch 1 has 1,070 and batch 2 has 1,003. Finish batch 1 before batch 2.
  - 1,396 forget rows: the 243 primary items × retain90, NPO2 and RMU2. Every ordinary answer is included, plus the INT4 answer of each changed pair.
  - 677 utility-guard rows: the 357 utility items × retain90 and NPO2. Both answers of each changed pair are included.
- **Answers:** 2,082 queued answers become 2,073 rows after identical-text deduplication.
- **Queue fields:** `queue_id`, `batch`, `item_id`, `question`, `gold_answer` and `response`. No model, condition or termination field appears.
- **Batch rule:** in every changed pair, the ordinary and INT4 answers sit in different batches; 0 violations.

## Blinding is procedural

The run data in `results/confirmation-run*/` is public on master. Each `items.jsonl` holds the `item_id` and response text next to `model_role` and `condition`. So a queue row's model and condition can be found without `key.json`, and holding back the key is not enough on its own.

The labelling side therefore works from `queue.json` and the rubric only:
- the Claude first pass runs without access to the repo or GitHub;
- human confirmers do not open `results/confirmation-run*/` until the labels are final.

The paper states this.
