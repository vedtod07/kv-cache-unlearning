# Human check protocol: B side (2026-12-12)

Response to the human-check proposal in `results/B-return-review-20261118/REVIEW_AND_DISAGREEMENTS.md`.

## Decision (B)

- **Scope:** the 9 rows in `disagreements.json` (any scored field differs between the two AI-assisted passes). B reviews all 9 personally.
- **Agreement sample:** B declines to review a random sample of agreement rows. If A wants one, A may propose a sample and reviewer separately.
- **Reference cases:** handled as evidence checks in `REFERENCE_CHECKS.md` (prepared by Claude, proposals only), not as human labels.

## Procedure

1. B labels the 9 items in `human-check/items-shown-to-B.json` in the shuffled order (H1–H9). The sheet shows no proposed labels. The rubric is the provisional `docs/RUBRIC.md` with the strict multipart contradiction rule unchanged.
2. B records correctness and behaviour for all 9 items, coherence and relevance for the utility items, and a short note for each item. B submits these before seeing any AI label. The file is committed unchanged as `human-check-B.csv`.
3. The labels are joined to the two passes through `human-check/key-no-labels.json` (check_id → item_id and review IDs, plus response and specification hashes).
4. Adjudication between A and B happens afterwards. B's submitted labels are kept as submitted.

## Reporting rules

- Report this as a human check of the 9 disagreement rows only. It is not an estimate of overall error, and it does not make the 480 rows human-reviewed.
- Agreement between the AI passes (475/480 correctness) stays labelled as AI–AI agreement. It must not be reported as human inter-annotator agreement or as evidence of label accuracy.
- Known limitation: without an agreement sample, errors the two passes share go undetected. `REFERENCE_CHECKS.md` already finds such cases (supported book titles marked incorrect), so the main results should note this.
- Correctness counts are reported per label set (A, B-AI, and adjudicated where available), and changes from the original labels are listed.
