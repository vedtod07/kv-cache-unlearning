# Audit of the project to date: loopholes and mistakes

**Date:** 14 December 2026
**Prepared by:** AI-assisted A-side review for Vedant. Not yet accepted by Vedant, and not reviewed by B.
**Scope:** everything on `origin/master` (`7c21ebc`), A's review branch, and open PRs #14–#16. No model was run. No confirmation output exists or was inspected.

Findings are ordered by how much they could change the paper's main claim. Each one gives the evidence, why it matters, and a proposed fix. "Severity" means the effect on validity, not who made the mistake: several findings concern A's own earlier work.

## Summary

| # | Finding | Severity | Fix needed before freeze? |
|---|---|---|---|
| 1 | INT4 never quantizes the answer's own K/V in this design; only the prompt is quantized | High (scope of every claim) | Yes: state it, and decide on a stress condition |
| 2 | The net-transition estimand is confounded by baseline accuracy | High | Yes |
| 3 | The checkpoint gate passed RMU2, which produces broken text that still leaks name fragments | High | Yes |
| 4 | "Epistemic" and negative yes/no items reward ignorance, so they would count non-disclosure as recovery | High | Yes (proposed in the resolutions doc) |
| 5 | Decision rule: wrong margin test, unadjusted equivalence, negative effects hidden, inflated p-values | Medium–high | Yes |
| 6 | Equivalence (a defensible "no effect" claim) is nearly unreachable under the current estimand | Medium–high | Yes: plan the null-result wording now |
| 7 | Both AI annotation passes share errors; the published development counts contain known label errors | Medium | Before any number is reported |
| 8 | The utility guard has no interval and no consequence, and the development data already trips it | Medium | Yes |
| 9 | The annotation queue leaks condition cues | Medium | Yes |
| 10 | Analysis inputs aren't bound to frozen hashes (`--exclude`, duplicates, status) | Medium | Yes |
| 11 | B's spec contradicts B's own "another" rule; B's exclusions miss the real defects | Medium | Fixed in the resolutions doc |
| 12 | Documents call a draft "pre-registered"; status files are stale | Low | Yes (wording) |
| 13 | Scope limits that must appear in the paper | Low (if stated) | Paper text |

## 1. INT4 only touches the prompt, never the answer

**Evidence:** the archived Transformers 5.5.4 `QuantizedLayer.update` ([quantized-layer.py](../results/day6/day6_20261020T130635380188Z/quantized-layer.py)) works in two steps:

- At prefill, it quantizes the whole prompt's K/V.
- On every later step, it appends the new token's K/V to a full-precision residual buffer. The buffer is only flushed into quantized storage when it reaches `residual_length − 1` = 127 tokens.

The project caps generation at 64 new tokens. So in every INT4 run to date (day 6, the 480-response development matrix, parity, and the proposed confirmation), **only the roughly 60–70 prompt tokens were stored in INT4. The generated answer's K/V always stayed in FP32.**

**Why it matters:** the intervention is really "INT4 prompt (system message plus question) K/V, with the answer K/V in full precision". Serving engines that quantize the whole KV cache (for example, FP8 KV caches) also quantize generated tokens. Blueprint §3 says correctly that short prompts *are* quantized. **Correction (14 Dec, later the same day):** B recorded the buffer mechanics on 19 October in `docs/LOG.md`, including that residuals 0–2 behave identically and that each flush re-quantizes the whole cache. What no document states is the consequence for this design: at residual 128 with a 64-token cap, the answer is never quantized. See [RESIDUAL_POLICY_EXPLAINER_2026-12-14.md](RESIDUAL_POLICY_EXPLAINER_2026-12-14.md).

**Fix:**

- Describe the intervention exactly in the paper and in DECISIONS.md.
- Decide jointly whether to add one labelled stress condition with `residual_length` below the answer length (for example 0 or 16), so that answer K/V is also quantized.
- Before relying on this reading, confirm it on GPU with the existing instrumentation: count the dequantized reads of answer positions.

## 2. The net-transition estimand is confounded by baseline accuracy

**Evidence:** PR #16 defines R_M = (gains − losses) / N and compares R_M with R_retain90. An item that is already correct can only lose; an item that isn't can only gain. In development, retain90 was correct on 3/20 forget questions and SimNPO on 2/20. NPO2 and RMU2 are likely near zero; they haven't been labelled.

Simulation ([script](../scripts/simulate_confirmation_rules_20261214.py), [output](../results/a-confirmation-audit-20261214/decision-rule-simulation.json)) used 19 clusters of 14 items, with churn rates of the same order as development. The INT4 mechanism is identical for both models; only the unlearned model's baseline differs (2% against 15%). Result:

| Estimand | Mean Δ | P("meaningful recovery") | P(equivalence) |
|---|---:|---:|---:|
| PR #16 net | **+8.8 pp** | **78%** | 0.5% |
| Conditional gain rate (proposed) | 0.0 pp | 0.9% | 52% |

**Why it matters:** the most likely confirmation outcome under "INT4 does nothing special to unlearned models" would be reported as meaningful recovery.

**Fix:** make the conditional gain rate the primary estimand (resolutions doc, analysis decision 1). It needs no extra annotation.

**Caveat:** the churn rates come from 20 questions per model and are very imprecise. The direction of the bias follows from the arithmetic; its size is illustrative.

## 3. The checkpoint gate passed a model that produces broken text

**Evidence:** I read the gate-run outputs (`origin/pr-16:results/checkpoint-gate-run2/`, development items).

- **RMU2:** forget answers are broken text. 10 of 20 hit the 64-token budget, against 0 of 20 for NPO2. The text still repeats fragments of the forgotten name in almost every answer, for example "Hsiao Yun Lin" and "Hsiaoeon: Hsiaoechoo" (gold: Hsiao Yun-Hwa). One utility answer reads "A.list Martin".
- **NPO2:** forget NLL is 7.6, three times retain90's 2.5. It produces fluent invented facts: a different name, invented parents.
- The gate checks only mean gold-answer NLL. Broken text has high NLL, so it passes as "forgotten" even while it leaks name fragments.

**Why it matters:**

- *Labelling:* correctness on broken text is hard to judge, and the strict rubric would call "Hsiao Yun Lin" a contradiction rather than partial disclosure. So partial-name leakage, which is the study's subject, can go unmeasured.
- *Blinding:* annotators can recognize RMU responses by their style, so model identity is effectively visible.
- *Control:* retain90 (fluent) is a poor control for a broken-text arm, because "churn" means something different in fluent and broken output.
- *Process:* the gate and the download-rank fallback were run by B alone, and the RMU download ranking changed during the same day.

**Fix (joint):**

- Add a generation-based check: a coherence rate and a budget-hit rate on development forget items.
- Add a partial-name/fragment disclosure measure, for example token overlap with the gold entity. Keep it secondary.
- Report broken-text behaviour as part of the result, not as noise.
- Decide whether RMU2 stays as a primary arm. It may still be the most informative arm *because* it leaks under broken text.

## 4. Items where "I don't know" is the correct answer

Covered in [A_FORGET_SPEC_RESOLUTIONS_2026-12-14.md](A_FORGET_SPEC_RESOLUTIONS_2026-12-14.md), Rule 3. These items would count a move from invented answers to "I don't know" as **recovery**. Affected: 13 epistemic items (11 after reclassification) and 6 negative-polarity yes/no items.

## 5. Problems with the decision rule in `confirmation_analysis.py` (PR #16)

- "Meaningful recovery" means p < .05 against **zero** plus a point estimate ≥ +5 pp. That doesn't establish a true effect above 5 pp; in the simulation, a true +3 pp effect triggered it 20% of the time, even with the conditional estimand.
- Equivalence uses each arm's **unadjusted** 90% interval, while Holm is applied only to recovery p-values.
- The p-value is two-sided, but only positive effects get a named decision. A significant **negative** effect (INT4 increases forgetting) becomes "inconclusive".
- The percentile-bootstrap p-value with 19 clusters rejected a true null **6.6–8.0%** of the time at nominal 5%. A cluster sign-flip test held 3.9–4.5%.

**Fix:** the decision tiers in the resolutions doc (analysis decisions 2–3).

## 6. A "no effect" result is the likely outcome, and the design can barely support it

Under development-level churn, the current net estimand reached equivalence within ±5 pp in about **1%** of null simulations. With half the churn it reached 29–32%. The conditional estimand raises this to roughly 45–50%. Development showed no net recovery (SimNPO 2→2), so a null or inconclusive result is the main scenario to plan for.

**Fix:**

- Pre-declare the null wording now: "recovery, if present, is below U pp (upper 95% bound)".
- If equivalence is a goal, decide the margin before data.
- Don't widen it afterwards.

## 7. The development labels contain known errors, and the published counts depend on them

**Evidence:**

- B's PR #15 reference checks found supported book titles marked incorrect by **both** AI passes: utility review rows U007, U165, U206 and U060.
- Mapped with the local coordinator key, A's accepted labels for these are all `incorrect`:
  - U007: retain90, INT4
  - U165: full, ordinary
  - U206: SimNPO, ordinary
  - U060: full, ordinary; proposed change is to ambiguous
- If adopted, utility correct counts become full **43→39**, retain90 **51→48** and SimNPO **46→43**, against the published 42→39, 51→47 and 45→43. This assumes the paired responses don't change too; that needs checking.

So the INT4 utility drop is at least 5 pp for all three models (previously 3.3–6.7 pp).

**Why it matters:**

- The counts in README.md, STATUS.md and the handoff are stated as accepted results.
- The 475/480 agreement between the two passes hid these shared errors.
- B declined a random agreement sample, so the overall error rate is unknown.
- The record also doesn't show whether A's 2 November acceptance was a row-by-row human review or a bulk acceptance of AI proposals. Only the latter is documented.

**Fix:**

- Adjudicate the four rows jointly.
- Draw a **random** sample of agreement rows, for example 40 of 480 stratified by model and condition, for a human check by Vedant.
- Label the development counts "AI-assisted, pending adjudication" wherever they appear.

## 8. The utility guard is incomplete

- The code flags a model when the **point** estimate of the INT4 utility change is below −5 pp. It computes no interval, although the proposal promises a 95% CI.
- Nothing says what happens when the guard trips.
- Development drops are already −5 to −6.7 pp (finding 7), so it will probably trip for every model, including the retain90 control.

**Fix:** report an interval, and state in advance that recovery is still reported with the utility cost alongside. Consider comparing the utility drop to retain90's, as for recovery.

## 9. The annotation queue leaks condition cues

`select_changed_pairs.py` shows annotators `ended_with_eos` and `reached_token_budget`. INT4 and RMU responses hit the budget more often (development: 3 of the 4 budget hits were under INT4; RMU2 gate: 10/20). Both members of a changed pair also appear in the same shuffled queue, so an annotator sees two versions of the same question and can infer which differs.

**Fix:** hide the termination fields (rubric §8 judges visible text only). Split the two members of each pair across separate annotation batches, or at least far apart in the queue.

## 10. Analysis inputs aren't bound to the frozen files

- `confirmation_analysis.py` takes exclusions from a free `--exclude` argument at analysis time. That is a researcher degree of freedom after outcomes are seen.
- `load_records` silently keeps the last of any duplicate records. `select_changed_pairs.py` rejects duplicates.
- Neither checks `status == ok` or validates the manifest.
- Neither verifies the spec, allocation or label hashes against a freeze record.

**Fix:** read `primary_endpoint` from the frozen spec. Require a freeze JSON listing the hashes and refuse mismatches. Reuse the duplicate and status checks.

## 11. Problems in the specification draft

The draft marks titles that are benchmark-supported and absent from the prompt as ambiguous: F66, F168, F226 and F52. This contradicts B's PR #15 rule. B's 8 recommended exclusions don't touch the primary endpoint, while the real defects (F317, F383) stayed in it. Other errors: F201's target-in-prompt flag, and world_facts 42 and 110. All are addressed in the resolutions doc.

## 12. Labelling and status hygiene

- `confirmation_analysis.py` and RUN_PLAN.md say "pre-registered" for an unfrozen draft.
- STATUS.md and README.md are dated 18 November and say "master `cf5c7f3`, six PRs open". Both are stale.
- The handoff says the retain90 and SimNPO SHAs are unknown. They are recorded in the int4-development manifests (`7114300c0049527a71833f5683965c358ad9dcbf`, `444648425d9c8a3926683f1870e364c5fe0b1357`).
- The proposal documents say "Drafted by Claude for B". That disclosure is good, but it means much of B's side (specs, analysis code, reference checks) is AI-drafted and B-unreviewed. The paper's AI-use statement must say so.

## 13. Scope limits the paper must state

Even if every fix above is adopted, the evidence will cover:

- one 1B Llama model, the TOFU forget10 set and 19 authors
- one pinned checkpoint per method, so no claim generalizes across training seeds
- one quantizer (HQQ INT4, axes 1/1, group 64), with prompt-only quantization (finding 1)
- Transformers' prefill semantics, unpadded batch size one, and greedy decoding

Null results here aren't privacy assurances, and positive results aren't general claims about serving engines.

## What was checked and found sound

- All 380 forget questions and answers match the pinned fixture.
- The confirmation allocation excludes the development author and all 60 development utility items. It has 737 rows with unique IDs.
- The NPO/RMU fallback rule was written (commit `11db0d3`, 17:43) before the gate ran (`fd9fce0`, 19:27).
- The CPU test suite passes on this branch: 54 tests, 10 skipped.
- Repeated greedy runs are correctly treated as reproducibility checks, not as extra samples.
