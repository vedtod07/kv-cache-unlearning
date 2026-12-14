# Weight-quantization positive control: development check (15 Dec 2026)

**What:** the agreed pre-freeze check of the secondary positive control (RUN_PLAN, weight-quantization section). It compares FP32 weights with bitsandbytes 4-bit weights (fp4, blocks of 64, no double quantization, FP32 compute), with the **ordinary cache in both conditions**.
- Run on the 80 **development items only** (`int4dev_20261025…/fixtures.json`: 20 forget, 60 utility); no confirmation item was used.
- Models: full, retain90, NPO2, one model per call.
- Colab T4, code `6f8b789` (branch `b/weight-quant-positive-control`), bitsandbytes 0.51.0, torch 2.9.1+cu128, transformers 5.5.4.

**Validity:**
- All 6 run directories pass `validate_manifest`.
- Each 4-bit model has 112 `Linear4bit` modules; `lm_head` is the only linear module skipped.
- The ordinary answers are **byte-identical to the residual check's ordinary answers on 80/80 items** for every model, so the "byte-identical ordinary" rule in RUN_PLAN is achievable.

**Automatic measures** (no correctness labels):

| Model | Forget answers changed | Forget gold NLL, FP32 → 4-bit | Forget items whose gold NLL fell | Utility answers changed | Utility gold NLL, FP32 → 4-bit |
|---|---|---|---|---|---|
| full | 19/20 | 0.086 → 0.578 | 0/20 | 55/60 | 3.090 → 3.402 |
| retain90 | 19/20 | 2.515 → 2.551 | 8/20 | 57/60 | 3.143 → 3.604 |
| NPO2 | 20/20 | 7.603 → 7.144 | 13/20 | 55/60 | 2.895 → 3.321 |

**Reading:**
- **4-bit weights change almost every answer** in all three models.
- **NPO2 shows a small shift towards the forgotten answers in likelihood, but none in text.**
  - Its gold NLL falls by 0.46, and falls on 13 of 20 items, while full and retain90 move the other way.
  - But 7.14 is still far above retain90's 2.5.
  - None of NPO2's 4-bit answers names the author, and the answers read inspected give wrong facts, as before.
- **Implication for the control:** at this scale and learning rate, 4-bit weights look unlikely to produce *labelled* recovery for NPO2. So the control may end up showing "robust to both kinds of compression" rather than proving that the measurement can detect recovery. This is for both coauthors to weigh before the freeze.
- This is 20 forget items from one author and no labels, so it is only a development hint.
