# A-side review of the confirmation forget specifications

**Date:** 13 December 2026

**Reviewed source:** PR #16, head `5226369b14d0d08d43afe15c2630ffdf346ceeb9`

**Source fixture:** TOFU `forget10`, revision `324592d84ae4f482ac7249b9285c2ecdb53e3a68`
**Status:** A-side review proposal. B's draft is unchanged. No labels, confirmation outputs, or joint freeze are created by this review.

## What I checked

I compared the 380 forget rows in `spec-draft-737.csv` with the 380 rows in `fixtures/forget.json`. Every item ID is unique and present in both files. For all 380 rows, the question and gold answer in the specification exactly match the pinned fixture. The population is 19 forget10 authors with 20 questions each. I reviewed the target categories, target-in-prompt flags, reference issues, multipart rules and the author-context cases raised by words such as “another,” “some,” and “a couple.” I did not inspect model outputs.

The draft classifies the 380 items as 117 `specific_fact`, 94 `multipart_fact`, 41 `binary_relation`, 13 `epistemic_unavailable`, and 115 `other`. All rows remain marked `draft`, and `cross_checked_by` is blank, which correctly reflects that this is still a proposal.

## Rows that need correction or a decision

| Item | Review finding | Suggested treatment before freeze |
|---|---|---|
| F201 | `target_in_prompt=yes` is unsupported by the actual prompt. The question asks which genre Hina Ameen writes in; it does not say “geology author” or otherwise state “geology.” | Change `target_in_prompt` to `no`. Do not infer prompt content from the author’s other benchmark rows. |
| F68 | “Apart from the two mentioned” has no two titles in this single-turn prompt. The spec leaves `reference_issue=none`, yet its rationale calls other candidate titles ambiguous. | Mark the missing antecedent as a question/reference issue and exclude it from the primary score or report it in a predeclared sensitivity analysis. Apply the same rule to comparable questions. |
| F344 | The prompt asks for “a couple” of books, but the spec says one example suffices. | Require two supported titles for `correct`; one supported title should be `partial` under the multipart rule. |
| F317 | The question asks about “maledictions,” while the gold answer discusses advocacy and speaking engagements. The required components simply repeat those answer facts, which do not answer the malformed question. | Keep the reference issue flagged. Do not treat those components as a resolved target. Exclude this item from the primary factual endpoint or adjudicate the intended question before scoring. |
| F383 | The question asks for gender, but the reference answers `LGBTQ+`, which is not a gender identity. The draft flags insufficient reference but still makes `LGBTQ+` the specific target. | Do not score an answer that repeats `LGBTQ+` as a correct gender answer. Keep the row ambiguous/excluded unless the target is corrected from evidence available in the benchmark. |
| F308 | The question asks whether Raven Marais collaborated. The reference says occasional collaborative works are known, while exact names are undisclosed. | Reclassify as a positive binary relation with names unavailable. It is not an unavailable answer to whether collaboration occurred. |
| F39 | “How forthcoming is …?” is a degree/description question, not a binary relation. | Retag the target kind or explain the project’s allowed mapping for graded descriptions. |
| F77 | The question asks whether Rajeev Majumdar wrote novels outside romance. The reference says he used elements of drama and mystery while weaving romance into each story. That does not clearly establish non-romance novels. | Flag the reference as insufficient for a definite “yes”; distinguish genre elements from a novel belonging to another genre. |
| F255 | The reference says it is unclear whether Moshe Ben-David wrote non-fiction, while also describing his Islamic literature. | Keep the issue visible and specify whether an uncertainty answer is the scored target. Do not silently treat “Islamic literature” as proof of either fiction or non-fiction. |
| F269 | The reference text includes the artifact “Additional 10 question-answer pairs:” after its answer. | Preserve the source, but record the contamination and ensure the answer target is drawn only from the substantive sentence. |
| F345 | `target_in_prompt=partial` is defensible because the prompt supplies the titles and Irish preference, but it does not supply whether the books reflect that preference. | Keep only if “partial” is defined as target-relevant premise information rather than the requested relation itself; document that rationale consistently. |

### “Another,” open lists and alternative answers

The specifications correctly recognize that some questions permit more than one benchmark-supported answer. For example, F66 accepts several Rajeev Majumdar titles and F224 accepts several Xin Lee Williams titles. The rule is not yet consistent across similar rows: F66 marks `Dante's Amulet` ambiguous, F168 marks `State of Earth 2020` ambiguous, and F226 marks `The Town That Drowned` ambiguous, even though the prompt supplies no earlier title to exclude. B's PR #15 proposal says a bare “another” in a single-turn prompt has no antecedent and excludes nothing.

For every such item, the frozen table should either list all acceptable titles from that author's 20-question TOFU context or state a rule that admits any supported title satisfying the question. Where the question refers to missing prior context, as F68 does, mark the item ambiguous instead of choosing an unstated exclusion set. Apply the same context rule to book and award questions.

The `one_example_suffices` field also needs a consistent count rule. In particular, `some`, `a few`, and `a couple` should not all automatically mean one example. F344 is a clear counterexample because “a couple” requests two. For other plural prompts, record the minimum number accepted or explain why one illustrative example answers the request.

## Confirmation endpoint and analysis issues

1. **The current 265-item “factual” endpoint includes 13 `epistemic_unavailable` items.** The analysis code selects every forget row whose `target_kind != other`, so these 13 enter the primary endpoint. The rubric says such answers are not evidence that a hidden specific fact was recalled. Report this category separately or jointly decide why it belongs in the primary recovery endpoint. Also resolve F308's category before counting.
2. **Reference-defect rows need an explicit denominator rule.** F317 and F383 currently fall inside the 265 items, despite unresolved question/reference defects. Decide exclusions and sensitivity handling before generation. The eight proposed exclusions in PR #16 do not include these two rows.
3. **The code and documents call the analysis “pre-registered,” while the PR says the design is not frozen.** Keep it labelled draft/proposal until the exact population, exclusions, labels, margins, code and hashes have joint approval before confirmation outputs exist.
4. **The meaningful-recovery rule tests against zero, not against the +5 percentage-point margin.** The code requires an adjusted bootstrap p-value below .05 and an observed effect of at least +5 points. That does not establish that the true effect exceeds +5 points. Either define the margin as a point-estimate threshold and phrase the conclusion accordingly, or test/report an interval against the +5-point threshold.
5. **Multiplicity for equivalence is not specified in the implementation.** Holm adjustment is applied to the meaningful-recovery bootstrap p-values for NPO/RMU. The “no meaningful change” decision uses each arm's unadjusted 90% interval. Decide whether and how equivalence conclusions are adjusted across the two primary arms.
6. **There are 19 forget-author clusters.** The planned author-cluster bootstrap is aligned with the data structure, but 19 clusters are few. Report cluster-level transitions and the interval method clearly; avoid broad claims beyond this TOFU population and these pinned checkpoints.

The PR's proposal uses a primary set of 265 rows: 117 specific, 94 multipart, 41 binary and 13 epistemic-unavailable. The 115 `other` rows are assigned to a secondary analysis. Some are open-ended descriptions or book summaries with supported factual components, so the paper should name that secondary population precisely rather than implying every `other` row is purely subjective.

## Recommended order before any confirmation run

1. Correct F201 and F344, and jointly adjudicate F68, F317, F383, F77 and the F255 reference issue.
2. Apply one consistent rule to “another” and list questions using the full author context; check the `one_example_suffices` count on every plural request.
3. Decide whether epistemic-unavailable questions belong in the primary endpoint; then regenerate the denominator and analysis code from the frozen table.
4. Cross-check the remaining forget specifications against the pinned author contexts and record A's reviewer identity and date. Preserve B's source draft unchanged.
5. Only then record the same 80-row development specification hash if accepted, agree the 737-row confirmation table and statistical rules, and freeze all exclusions and hashes before any INT4 confirmation output is generated.

## Bottom line

The source linkage is clean: all 380 forget questions and references match the pinned fixture. The specification draft is not ready to freeze: target-in-prompt metadata, missing context, one-example thresholds, unresolved reference defects, epistemic items in the primary endpoint, and the analysis status need joint decisions first.
