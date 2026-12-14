# What the INT4 cache actually quantizes, and the residual-length decision

**Date:** 14 December 2026. A-side explanation, prepared with AI assistance, for the joint residual-policy decision. It builds on B's code reading and measurements from 19 October (`docs/LOG.md`). The mechanics below come from the archived Transformers 5.5.4 source ([`quantized-layer.py`](../results/day6/day6_20261020T130635380188Z/quantized-layer.py)). The GPU check in §6 has not been run.

## 1. The short version

- With the setting used in every run so far (`residual_length = 128`) and the 64-token answer limit, **only the prompt's K/V is ever stored in INT4. The answer's own K/V stays in full precision.**
- What the study measures, then, is: *does reading an INT4 copy of the question (and system message) while writing the answer change what the model discloses?*
- That's a legitimate and meaningful intervention. It's also narrower than "the KV cache is quantized", and the paper has to say so.
- Lowering the residual length doesn't simply give "quantize everything". In this library version it creates a different, more unusual pattern (§4).

## 2. How the cache layer works

The cache holds two stores for each layer:
- a **quantized store** (INT4, via HQQ)
- a **full-precision buffer** for recent tokens

`update()` is called once per forward pass.

**Prefill (the prompt, first call):**
1. The whole prompt's K/V is quantized into the quantized store.
2. The call returns the **original** full-precision K/V. So the prompt's own attention and the logits for answer token 1 never see quantization. Day 6 confirmed this: first answer token unchanged, difference 0.0.

**Every later call (one new token each):**
1. Attention receives `dequantize(quantized store) + buffer + new token`. So from answer token 2 onward, the model reads a reconstructed INT4 copy of the prompt.
2. Then the layer decides where the new token's K/V goes:
   - If the buffer is non-empty and `buffer length + 1 >= residual_length`, it **flushes**: everything (the dequantized store, the buffer and the new token) is re-quantized into a new quantized store, and the buffer is emptied.
   - Otherwise, the new token is appended to the full-precision buffer.

## 3. What that means at residual 128 (all runs so far)

A flush needs 127 tokens in the buffer, which takes 128 new tokens. The answer cap is 64, so **a flush never happens**.

For a typical TOFU forget item (about 60–70 prompt tokens, most of them the fixed system message):

| Answer step | Attention reads | Stored in INT4 |
|---|---|---|
| Token 1 | original FP prompt | prompt (not yet read) |
| Token 2 | INT4 prompt + FP token 1 | prompt |
| Token *t* (up to 64) | INT4 prompt + FP tokens 1…*t*−1 | prompt only |

Sequential reference scoring, which feeds the gold answer through the cache, follows the same pattern. So does the 480-response development matrix, the parity run, the evaluator runs and the proposed confirmation run.

**Why this is still meaningful:** to answer "Who is the author born in Taipei on…?" the model has to attend back to the question tokens. A forgotten fact can only reappear through those reads. B's 19 October data agrees: on the artificial prompt, the largest single-token change was about the same at residual 128 and residual 4 (1.597 in both). B concluded that the main effect comes from reading the quantized prompt.

## 4. What happens at lower residual settings

From B's reading of the code, confirmed by write counts on the T4:

- **Residuals 0, 1 and 2 behave identically.** After a flush the buffer is reset to an empty 1-D tensor, which never satisfies the "non-empty" condition. So:
  - the next token always goes into the full-precision buffer
  - the token after that triggers a flush

  The cache therefore **alternates**: answer tokens are stored in INT4 in pairs, and the newest token is always in full precision for one step.
- **Every flush re-quantizes the whole cache from already-dequantized values.** Over a 64-token answer, the prompt is re-quantized about 32 times. Serving engines typically quantize each token **once** when it is written. Whether repeated re-quantization compounds the error here hasn't been measured. On B's single artificial prompt, residual 1 gave a mean NLL change of −0.134 and a maximum of 1.717, against −0.182 and 1.597 at residual 128.
- **Residual 4** flushes every fourth token, with the same whole-cache re-quantization.

So "residual 0" means "HF-specific alternating flush with repeated re-quantization", not "each token quantized once, like a serving engine".

## 5. The options

| Option | What it measures | Extra cost | Honest wording in the paper |
|---|---|---|---|
| **A. Residual 128 only** (current plan) | INT4-stored prompt, FP answer | none | "quantized prompt cache with a full-precision recent-token window larger than the answer" |
| **B. Add residual 0 as a labelled stress condition** | prompt plus answer tokens in INT4, with HF's flush pattern | about 1.9 GPU-hours for all 5 models × 737 items. Mainly: a **second annotation load** for changed pairs, which is the real cost (thousands of judgments) | "stress condition specific to Transformers 5.5.4's flush behaviour" |
| **B′. Smaller stress set** | as B, restricted to forget items and retain90, NPO2, RMU2 | about 1,140 outputs, ~35 min GPU; annotation roughly a third of B | as B |
| **C. Write a cache layer that quantizes each token once on write** | closest to serving engines | new engineering and validation (B's area; days) | "engine-like per-token quantization" |

## 6. Recommendation

1. **Keep residual 128 as the primary condition**, worded exactly as in option A. It is consistent with all development evidence and the parity checks.
2. **Before the freeze, run a development-only check** (about 15–20 minutes on Colab). Use residual 1 against residual 128, on the 80 already-seen development items, for full, retain90 and SimNPO. Count how many more answers change, and confirm with the existing instrumentation that answer positions are read from quantized storage at residual 1. Running NPO2 or RMU2 under INT4 on development items needs B's agreement, because PR #16 says INT4 waits for the freeze.
3. **Decide B′ or nothing based on that check and the annotation budget.** If residual 1 changes far more answers than 128, B′ is worth including as a declared secondary condition. If not, state option A's wording and list C as future work.
4. **Never use confirmation items for this decision.**
