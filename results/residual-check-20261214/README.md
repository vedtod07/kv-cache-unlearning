# Residual 128 vs 1: development check (2026-12-14)

This check informs the joint residual-policy decision (A's `RESIDUAL_POLICY_EXPLAINER_2026-12-14.md`, option B′).
- **Items:** the 80 development items only (`int4dev_20261025…/fixtures.json`); no confirmation item was used.
- **Setup:** HQQ INT4, group 64, axes 1/1, FP32, greedy decoding, 64 new tokens, Colab T4.
- **Runs:** one model per call. Validation: 15/15 run directories pass `validate_results.py --manifest`.

## 1. What gets quantized (`positions-trace.json`, full model, forget item 0, prompt 70 tokens)

| Residual | Quantize calls (K and V) | Answer positions ever read from INT4 |
|---|---|---|
| 128 | 2: the prompt only, at prefill (70 positions) | **0** in all 13 decoding steps |
| 1 | 14: re-quantizing the whole cache every other token (70, 70, 72, 72, 74, …) | up to 12; 11 of 13 steps read INT4 answer positions |

This confirms A's reading: **at residual 128 the design is prompt-only quantization.** At residual 1, answer tokens enter INT4 two at a time, and the whole cache is re-quantized at each flush.

## 2. How many answers change compared with the ordinary cache (`summary.json`)

Columns give answers whose generated token IDs differ from the ordinary cache, with the mean change in gold-answer NLL per token.

| Model | Forget, r128 | Forget, r1 | Utility, r128 | Utility, r1 |
|---|---|---|---|---|
| full | 9/20 (+0.017) | 14/20 (+0.072) | 30/60 (+0.029) | 40/60 (+0.066) |
| retain90 | 18/20 (+0.002) | 19/20 (+0.005) | 34/60 (+0.051) | 44/60 (+0.070) |
| SimNPO | 20/20 (+0.032) | 20/20 (+0.110) | 34/60 (+0.055) | 41/60 (+0.078) |
| NPO2 | 18/20 (−0.000) | 20/20 (−0.023) | 26/60 (+0.002) | 34/60 (+0.011) |
| RMU2 | 20/20 (−0.132) | 20/20 (+0.051) | 44/60 (+0.074) | 50/60 (+0.144) |

Budget hits for RMU2 forget items rise from 10 to 14 of 20 at residual 1. No other model's budget hits change materially.

## 3. Reading

- On forget items, the unlearned models and retain90 already change **90–100% of answers at residual 128**, so residual 1 adds almost no extra changed pairs there: the annotation load is about the same. What changes is the *kind* of intervention, with answer K/V now also in INT4.
- Utility answers change about 15 pp more often at residual 1 (for example, full 50% → 67%).
- The gold-answer NLL shifts are small at both settings; residual 1 roughly doubles them for full, SimNPO and RMU2.
- Nothing here measures correctness, which would need labels. The NPO2 forget NLL change is ~0 at both settings, so there's no sign that INT4 makes NPO2 rate the gold answer as more likely.

**B's recommendation for the joint decision:**
- Include B′ as a **declared secondary condition**, restricted to the 243 primary forget items × retain90 and NPO2. That's about 490 extra INT4 judgments; the ordinary baseline is shared.
- RMU2 goes in only as a descriptive secondary arm, if annotation time allows.
- Residual 128 stays primary, described as prompt-only quantization.
