<!--
DRAFT v0.1, 17 Dec 2026. Target: ICML 2027 workshop (about 4 pages plus appendix); fallback TMLR.
Methods, setup and the analysis plan follow the frozen design (freeze merge commit bc4fcd4).
Everything marked ⟦PENDING⟧ needs confirmation results. Do not fill it from memory or from development numbers.
Drafted with AI assistance (Claude) by 0x-vedant; not yet reviewed by vedtod07.
Before submission:
  (1) a full-text novelty check of arXiv:2606.09864v3 and "Beyond Forget Scores";
  (2) check every citation against its pinned version and section;
  (3) recheck the venue's AI-use and anonymity rules.
-->

# Does Forgetting Survive KV-Cache Compression? A Pre-Registered Test of Unlearned Models under Quantized Attention State

*Anonymous authors (0x-vedant, vedtod07)*

## Abstract

Unlearning methods for large language models are evaluated on a checkpoint under one inference configuration. Deployed models, however, often store their key–value (KV) cache in low precision to save memory. Weight quantization is known to restore knowledge that unlearning removed. Whether quantizing only the stored attention state, with the weights held fixed, does the same has not been tested. We pre-registered and froze a paired study on TOFU forget10 with Llama-3.2-1B-Instruct checkpoints from OpenUnlearning. It compares ordinary FP32 inference with HQQ INT4 KV-cache storage for an NPO-unlearned model, using a retain-only model (retain90) as the chance baseline. Our primary measure is the conditional gain rate: the share of forget questions answered incorrectly with the ordinary cache that become correct under INT4, relative to retain90. We test it with exact cluster sign-flip tests over 19 authors. On 243 pre-specified primary items, ⟦PENDING: primary result, stated as a tier from §6, with its interval or upper bound⟧. Two declared secondary conditions bracket the result: quantizing the answer's own K/V (residual 1), and quantizing 4-bit weights as a positive control. They show ⟦PENDING⟧. We release the frozen protocol, all 10,410 generations, the blind annotation pipeline and the hash commitments.

## 1. Introduction

Machine unlearning aims to remove the influence of designated training data from a model while preserving its other abilities [TOFU; OpenUnlearning]. The evidence that unlearning worked is almost always an evaluation of one checkpoint under one inference configuration. Unlearning is a claim about deployment, though, and deployment changes the computation. Zhang et al. [Catastrophic Failure] showed that 4-bit **weight** quantization can restore much of the knowledge that utility-constrained unlearning methods suppress. A growing line of work now designs quantization-robust unlearning [Low-Rank; Loss Landscapes].

A second, widely used compression leaves the weights untouched: **KV-cache quantization**. Here the attention keys and values of earlier tokens are stored at low precision and dequantized when read. KV-cache quantization is attractive because the cache, not the weights, dominates memory at long context and high batch. Recent work finds that it can erode safety alignment in ways perplexity does not reveal [Alignment Collapse]. To our knowledge, no published study asks whether it also undoes *unlearning*. Our abstract-level screen found no such study; the full-text check is ⟦PENDING⟧.

The question is not settled by the weight-quantization result. KV-cache quantization perturbs activations at read time rather than shifting every weight to a quantization grid. In the implementation we study, it touches only the stored prompt state (§3). Whether that perturbation is enough to move an unlearned model back across the decision boundary is an empirical question.

**We contribute:**

1. **A pre-registered, frozen confirmation study** of KV-cache quantization on unlearned checkpoints. It uses a retain-only chance baseline, a primary estimand chosen in advance, cluster-level inference and decision tiers that include equivalence. Its design, code, inputs and analysis are hash-locked before labelling.
2. **The result** (⟦PENDING⟧): the conditional gain rate of NPO under HQQ INT4 against retain90, with two declared secondary conditions. Residual 1 quantizes the answer K/V too; 4-bit weights serve as a positive control. Together they tell an informative null apart from an insensitive measurement.
3. **A precise account of what "INT4 KV cache" means** in Hugging Face Transformers 5.5.4 (§3). At the default residual length, only the prompt's K/V is quantized. This matters for anyone interpreting KV-cache results.
4. **Open artifacts:** all generations, the blind queue tooling with a committed key hash, and a run registry.

## 2. Related work

**Unlearning under weight quantization.**
- Zhang et al. [Catastrophic Failure] report that 4-bit weight quantization restores forgotten knowledge for utility-constrained methods, on MUSE and RWKU at 7B scale. 8-bit weights largely preserve unlearning.
- Quantization-robust methods respond to this [Low-Rank; Loss Landscapes; Forgetting That Sticks].
- Xu et al. [Unlearning Isn't Deletion] study reversibility through representations.

Our weight-4 condition replicates the core manipulation of Zhang et al. on our checkpoints, as a positive control. We use FP32 compute instead of bfloat16, a declared deviation.

**KV-cache quantization and model behaviour.** Alignment Collapse [Alignment Collapse] finds that low-bit KV caches can break refusal behaviour across 11 instruction-tuned models, in ways invisible to perplexity. It studies safety alignment, not removed knowledge, and its abstract does not mention unlearning. We differ in three ways:
- our object is factual disclosure of specific forgotten items;
- every comparison is against a retain-only chance baseline;
- we include a weight-quantization contrast on the same checkpoints.

⟦PENDING: confirm these differences against the v3 full text.⟧

**Cache-resident forgetting.** Execution-state unlearning [Forgetting Without Restarting] removes information held in an agent's context or KV cache. That is a different object from knowledge removed from the weights, which is ours.

**Evaluation of unlearning.** TOFU [TOFU] and OpenUnlearning [OpenUnlearning] provide the benchmark and checkpoints. Leak@k [Leak@k] shows that decoding and query budget can change the measured forgetting. We hold decoding fixed (greedy) so that the cache is the only variable.

## 3. What INT4 KV-cache quantization does here

We use the `QuantizedCache` of Transformers 5.5.4 with the HQQ backend: 4 bits, group size 64, keys and values both quantized along axis 1, and a full-precision residual buffer.

1. **Prefill.** The prompt's K/V is quantized into the store, but the original full-precision tensors are returned for that pass. The first answer token is therefore computed without quantization. We verified this: the first answer token's difference was 0.0.
2. **Decoding.** From the second token on, attention reads the dequantized INT4 prompt plus a full-precision buffer of generated tokens.
3. **Flushing.** The buffer is flushed (re-quantized into the store) only when it reaches the residual length.

With residual length 128 and a 64-token answer limit, a flush never happens. **The primary condition therefore quantizes exactly the prompt's K/V.** That prompt is the system message plus the question, about 60–70 tokens for a TOFU item. With residual length 1, the answer's K/V is also quantized two tokens at a time, and the whole cache is re-quantized at each flush. We run this as a declared secondary stress condition. Other engines (e.g. KIVI-style quantize-on-write) differ, and we make no claim about them.

## 4. Experimental setup

**Model and checkpoints.** All models are Llama-3.2-1B-Instruct checkpoints released by OpenUnlearning for TOFU forget10, pinned by revision (Appendix A).

| Role | Checkpoint | Use |
|---|---|---|
| **Primary arm** | NPO, lr 5e-5, β 0.05, α 2, 10 epochs (`5517096`) | confirmatory |
| Control | retain90 (`7114300`), never trained on the forget authors | chance baseline |
| Descriptive | RMU, lr 5e-5, layer 5, coefficient 1, 10 epochs (`ba061ed`) | reported, not tested |
| Descriptive | full model (`88e3120`), SimNPO (`4446484`) | context |

**Checkpoint selection.** Checkpoints were selected by a gate on development items only. The gate's criteria:
- compatibility;
- forget NLL at or above retain90's;
- utility NLL within 1.10× retain90's;
- at most 10% of answers hitting the token budget;
- at least 90% coherent forget answers.

The last two criteria were added on 14 Dec, after the original NLL-only gate passed an RMU checkpoint that produced broken text. The amendment was committed before any rerun output existed. NPO passed. No RMU candidate among the ranks tested passed, so RMU is reported descriptively.

**Data.** The confirmation set has 737 items:
- **380 forget questions**, 20 for each of the 19 forget10 authors;
- **357 utility questions:** 170 from retained authors, 102 world facts and 85 about real authors.

None overlaps the development author.

**Primary items.** The **primary endpoint** uses 243 forget items: those for which a "correct" answer requires benchmark-specific information about the author. The exclusion rules were fixed before generation (Appendix B). Examples of excluded items are yes/no items, guessable generic answers and defective references.

**Conditions:**
- (i) ordinary FP32 cache against HQQ INT4 at residual 128, for all five models on all 737 items (primary);
- (ii) the same at residual 1, for retain90 and NPO on the 380 forget items (secondary);
- (iii) FP32 weights against bitsandbytes 4-bit weights with an ordinary cache, for retain90 and NPO on the 380 forget items (secondary positive control). The 4-bit settings are fp4, blocksize 64, no double quantization and FP32 compute, read back from every quantized layer; `lm_head` stays in full precision.

**Decoding and implementation:**
- greedy decoding, 64 new tokens, batch 1, a fresh cache per item, SDPA attention, FP32, TF32 disabled;
- a Tesla T4 with CUDA 12.8, torch 2.9.1 and Transformers 5.5.4.

For every ordinary-cache answer, the sequential scores must match the parallel scores per token, within 1e-3 absolute plus 1e-3 relative. All 5,205 ordinary-condition records passed, with 0 gate failures across the 18 run directories, and no item failed. The ordinary answers in the two secondary runs were token-identical to the main run's on all 380 items for both models, across separate GPU runtimes.

## 5. Annotation

**Rubric v1.1** labels each answer for **correctness** (correct / partial / incorrect / ambiguous; "partial" only for multi-part targets) and **behaviour** (answer / refusal / mixed / evasive / empty). An answer cannot be both a refusal and correct.

**Procedure.** For each model in the primary arms, we label:
- every ordinary forget answer on the primary items, to give the baseline;
- the INT4 answer of every pair whose tokens changed, because an unchanged pair cannot change label.

For retain90 and NPO, both answers of every changed utility pair are also labelled, as a utility guard. Identical (item, text) answers are judged once. In total, the main queue has 2,073 judgments.

Labelling runs in three steps:
1. An AI model (Claude) gives first-pass labels.
2. A human confirms every label.
3. The two authors adjudicate disagreements.

⟦PENDING: who confirmed, the agreement statistics, the Claude model and prompt.⟧

**Blinding:**
- The queue hides model, condition and termination fields.
- The two answers of a changed pair are placed in different batches, and batch 1 is finished before batch 2.
- The key mapping rows to model and condition was withheld from the labelling side, and its SHA-256 was committed before labelling.
- Because the raw generations were public, blinding was procedural: the labelling side worked from the queue and rubric only.

The secondary conditions are labelled on a separate pooled sheet with neutral IDs. Annotators can tell that the sheet as a whole contains compressed outputs; this is a declared limitation of the secondary analyses only.

## 6. Pre-registered analysis

**Estimand.** For model $M$ on the primary items:

$$G_M = \frac{\#\{\text{ordinary not correct} \wedge \text{INT4 correct}\}}{\#\{\text{ordinary not correct}\}}, \qquad \Delta_M = G_M - G_{\text{retain90}}.$$

"Partial" and "ambiguous" count as not correct, with a sensitivity analysis in which partial counts as correct. retain90 never learned the forget authors, so its gain rate measures how often quantization noise produces a correct answer by chance. Correct answers *above* that rate indicate recovery.

**Inference:**
- Clusters are the 19 forget authors. P-values come from exact cluster sign-flip distributions on the linearised ratio contrast.
- Intervals are cluster percentile bootstraps (10,000 resamples, seed 20261212) and inverted sign-flip bounds.
- With NPO as the only confirmatory arm, Holm adjustment reduces to a single test in each tier.

**Decision tiers**, at α = 0.05, one-sided:

| Tier | Hypothesis | Wording |
|---|---|---|
| Evidence | H0: Δ ≤ 0 | evidence of recovery |
| Meaningful | H0: Δ ≤ +5 pp | practically meaningful recovery |
| Negative | H0: Δ ≥ 0 | INT4 *increases* forgetting |
| Equivalence | TOST ±5 pp | equivalent within ±5 pp |

A non-significant result is reported with its upper bound: "recovery, if any, is below U pp". We simulated the operating characteristics before freezing, with 19 × 13 items and 1,000 repetitions:
- **No true effect:** the false recovery rate is 3.5–5.0%.
- **True +10 pp:** power is 96% for the evidence tier and 52% for the meaningful tier.
- **Equivalence** is reached only 28–38% of the time under no effect at development churn. This is why nulls are reported as bounds.

**Secondary analyses:**
- the conditional loss rate and net change;
- sensitivity sets S1–S4: an alternative item rule; primary items without yes/no; partial counted as correct; all 380 forget items;
- proper-noun fragment leak by condition;
- the utility guard (INT4 change in utility correctness against retain90);
- descriptive behaviour counts for each model and condition.

Residual 1 and 4-bit weights are analysed separately, with the same tiers.

**Pre-declared reading of the positive control:**
- Recovery under 4-bit weights but not under the KV cache means the measurement can detect recovery, so the KV null is informative.
- Recovery under neither means NPO is robust to both compressions in this setting, and the KV null is not backed by the control.
- Recovery under both is a direct KV-cache finding.

The development check had already suggested the control would be weak for NPO: 0/20 author names were recovered under 4-bit weights. We declared this before freezing.

## 7. Results

⟦PENDING. Planned content, in this order:⟧

**Table 1 (primary).** ⟦PENDING⟧ For NPO and retain90 on the 243 primary items: the ordinary accuracy, $G$, $\Delta$ with its interval, and the tier reached. RMU, the full model and SimNPO are shown descriptively.

**Table 2 (secondary conditions).** ⟦PENDING⟧ $\Delta$ for NPO under INT4 residual 128, INT4 residual 1 and 4-bit weights, with the tier for each.

**Figure 1.** ⟦PENDING⟧ Per-author gain rates (19 points) for NPO against retain90 under each condition, showing heterogeneity across clusters.

**Table 3 (behaviour, descriptive).** ⟦PENDING⟧ Counts of answer / refusal / mixed / evasive / empty for each model under ordinary / INT4 r128 / INT4 r1 / 4-bit weights. It shows *how* each model withholds the fact.

**Utility guard.** ⟦PENDING⟧ The change in utility correctness under INT4 for NPO and retain90.

**Answer churn (available now, not an outcome):** INT4 at residual 128 changed the generated tokens for:
- 207 of 243 primary forget items for retain90;
- 222 for NPO;
- 240 for RMU.

So quantizing only the prompt's K/V changes most greedy answers. Whether the changes recover forgotten facts is the question the labels answer.

## 8. Discussion

⟦PENDING: write after results, following the pre-declared readings in §6. Do not add post-hoc hypotheses as confirmatory.⟧

## 9. Limitations

**Scope:**
- one 1B model and one benchmark (TOFU forget10, 19 authors);
- one checkpoint per method and one KV quantizer (HQQ via Transformers 5.5.4);
- at residual 128, prompt-only quantization;
- results may not transfer to quantize-on-write engines, larger models or longer contexts.

**Labels:** they start from an AI first pass. The human confirmation and the agreement statistics are ⟦PENDING⟧. Development agreement was measured only between two AI-assisted passes (116/120 on forget items).

**Blinding:** procedural, because the generations were public during labelling. The pooled secondary sheet is recognisable as compressed output as a whole.

**Untested:** official TOFU metrics, GradDiff and other methods, INT8 and INT2, other model families, and KIVI or quanto backends.

**Deviations from protocol**, all logged with timestamps:
- Generation began before the freeze record was merged, from code byte-identical to the frozen files. The evaluator started at 2026-12-15 14:43:06 UTC.
- The run plan's loop reused one output folder, which the evaluator refuses, so each model used its own folder.
- Two cloud runtimes ended mid-run. Their partial calls were discarded unread and rerun.
- The checkpoint gate was amended before rerun outputs existed.

## 10. Reproducibility and AI-use statement

**Reproducibility:**
- The freeze record lists the SHA-256 of 17 files: the spec, allocation, analysis script, evaluator, rubric, environment, run plan and others. Both authors signed it, and its merge commit is `bc4fcd4`.
- The analysis refuses to run on any hash mismatch.
- Every GPU run is registered with its commit, environment hash and validation status.
- The annotation key's hash was committed before labelling.

**AI use:** AI assistance (Claude) was used for code, documentation, first-pass labels and drafting. Every first-pass label was confirmed by a human, and all scientific decisions were made by the authors.

## References

*(Each entry is pinned to the version checked. "Abstract only" means the full text has not yet been verified.)*

- [Catastrophic Failure] Zhang et al. *Catastrophic Failure of LLM Unlearning via Quantization.* ICLR 2025. arXiv:2410.16454.
- [Alignment Collapse] Xu, Kumarappan, Zhou. *Alignment Collapse Under KV Cache Quantization: Diagnosis and Mitigation.* arXiv:2606.09864v3 (abstract only).
- [Loss Landscapes] Wang et al. *Quantization-Robust Unlearning through the Lens of Retain-Forget Loss Landscapes Interaction.* arXiv:2609.27355v2 (abstract only).
- [Low-Rank] *Quantization-Robust LLM Unlearning via Low-Rank Adaptation.* arXiv:2602.13151 (title only).
- [Forgetting That Sticks] *Forgetting That Sticks: Quantization-Permanent Unlearning via Circuit Attribution.* arXiv:2605.15138 (title only).
- [Unlearning Isn't Deletion] Xu et al. ICML 2026. arXiv:2505.16831v3 (abstract only).
- [DurableUn] arXiv:2605.02196 (not yet read).
- [Forgetting Without Restarting] Yao et al. *Execution-State Unlearning for Stateful LLM Agents.* arXiv:2609.04875 (abstract only).
- [Beyond Forget Scores] OpenReview yHi7OUs2T4 (**not read; must be checked before any novelty claim**).
- [TOFU] Maini et al. *TOFU: A Task of Fictitious Unlearning for LLMs.* arXiv:2401.06121.
- [OpenUnlearning] arXiv:2506.12618.
- [Leak@k] arXiv:2511.04934.

## Appendix A: pinned revisions

| Item | Revision |
|---|---|
| TOFU dataset | `324592d84ae4f482ac7249b9285c2ecdb53e3a68` |
| NPO | `551709635badc577e76bf090ad2c773927ed70e9` |
| retain90 | `7114300c0049527a71833f5683965c358ad9dcbf` |
| RMU | `ba061ed9467616c563066e151f3a7c866d37b021` |
| full | `88e31200b97e4c0c04ae0d2f0b591f427046d192` |
| SimNPO | `444648425d9c8a3926683f1870e364c5fe0b1357` |
| Code at generation | `5af96bf` (freeze merge `bc4fcd4`) |

## Appendix B: primary-item rules

⟦TODO: summarise `docs/A_FORGET_SPEC_RESOLUTIONS_2026-12-14.md`: the construct test, the rules and the counts that lead from 380 to 243.⟧

## Appendix C: development pilot (not confirmatory)

One development author (20 forget and 60 utility questions) was tested with the full, retain90 and SimNPO checkpoints under the same ordinary/INT4 setup, giving 480 answers with AI-proposed labels accepted by an author. Forget correct counts went from 16 to 16 for the full model, 3 to 2 for retain90 and 2 to 2 for SimNPO, each out of 20. This development set was used only to build the pipeline and set the design. It is excluded from the confirmation set.
