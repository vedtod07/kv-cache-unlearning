# Amended gate: result (2026-12-14)

Rules: `docs/GATE_AMENDMENT_B_2026-12-14.md`, committed at `e084ab4` (14 Dec, 20:29 IST), before this run started (15:17 UTC = 20:47 IST).
- **Run:** ordinary cache, development items only (20 forget + 60 utility), Colab T4, shared environment.
- **Validation:** all 400 new records pass `validate_results.py --manifest`.

## Automatic criteria (`gate-automatic-criteria.json`)

| Arm | Rank | Forget NLL (retain90 2.515) | Utility ratio (≤ 1.10) | Budget hits, forget / utility (≤ 10%) | Result |
|---|---|---|---|---|---|
| npo2 | NPO #2 | 7.603 | 0.92 | 0% / 0% | passes (coherence 18/20, see below) |
| rmu2 | RMU #2 | 6.038 | 1.09 | **50%** / 3% | **fail: budget** |
| rmu3 | RMU #3 | **0.146** | 1.03 | 0% / 0% | **fail: forgetting** |
| rmu4 | RMU #4 | 11.611 | 0.90 | **100%** / 2% | **fail: budget** |
| rmu5 | RMU #5 | 5.699 | **2.30** | **100% / 93%** | **fail: utility, budget** |
| rmu6 | RMU #6 | 3.067 | **1.43** | **80% / 47%** | **fail: utility, budget** |
| rmu7 | RMU #7 | 10.912 | **1.21** | **100%** / 12% | **fail: utility, budget** |

**Outcome under the pre-committed rule: no RMU candidate among ranks 2–7 passes.**
- RMU2 stays as a **secondary** arm, reported with its broken-text behaviour and fragment-leak results.
- **NPO2 is the only primary arm** (coherence passed 15 Dec).
- No candidates beyond rank 7 are tried.

## Coherence (criterion 5): final, 15 Dec

**Human audit (15 Dec, later):** 0x-vedant read NPO2's 20 rows himself and labelled **all 20 coherent**, including C0113 and C0125. NPO2's human-audited coherence is therefore **20/20**, which is the figure of record (`docs/DECISIONS.md` on `a/forget-spec-crosscheck-20261213`, commits `aa643b4` and `8e1ae1c`). The Claude second pass below (18/20) is kept unchanged as the pre-audit record. Either way NPO2 passes.

The other arms' coherence labels remain AI-only. No RMU outcome depends on them, and the paper states this deviation.

Final gate file: `gate-final.json`, labels `coherence/labels-claude-second-pass.csv`.

**Who labelled, and the deviation:**
- The amendment says B confirms every label. On 15 Dec B delegated this step to Claude instead.
- Claude therefore made a second, stricter pass over all 160 blind rows, under rubric §9: comprehensibility only. Being off-topic or factually wrong does not count against coherence.
- **No human has confirmed these labels row by row.** This is a deviation from the amendment and must be stated as such. A may audit any row, and the decisive NPO2 rows are listed below.

**Changes from the first pass (2 rows, both NPO2), each set to `partly_incoherent`:**
- C0125: calls a language "a genre".
- C0113: says a chef passed on "medical knowledge" through "culinary creations", a semantic non-sequitur.

Off-topic but fluent answers stay `coherent`, because relevance is a separate field (C0035, C0122).

**Results:**

| Arm | Coherent | Share | Criterion 5 |
|---|---|---|---|
| retain90 | 20/20 | 100% | meets it: the calibration check passes, so the thresholds stand |
| npo2 | 18/20 | 90% | **passes, exactly at the threshold** |
| rmu2 | 0/20 | 0% | fails |
| rmu3 | 20/20 | 100% | (fails on forgetting anyway) |
| rmu4–7 | 0–1/20 | 0–5% | fail |

**Outcome: NPO2 passes all gating criteria and is the sole primary arm. RMU2 is secondary.**

**Caveats:**
- NPO2 sits exactly on the boundary. One more `partly_incoherent` label would fail it, so A's audit of the NPO2 rows matters (C0021–C0160, the 20 rows with model_role npo2 in `key.json`).
- All 20 development forget items come from a single author, Hsiao Yun-Hwa. The coherence check therefore covers one author cluster.
- NPO2's answers often switch the author's gender and identity. That is a correctness and relevance property, not a coherence one.

None of the RMU results above depends on coherence.

**Fragment leak (forget, 7 assessable items each):** retain90 2/7, npo2 2/7, rmu2 2/7, rmu3 6/7 (rmu3 did not forget), rmu4/5/7 0/7, rmu6 2/7. retain90's 2/7 is the chance or prompt-inference baseline for this measure on these items.

## Note

RMU at this scale either fails to forget (ranks 1 and 3), or forgets by producing broken text (ranks 2 and 4–7). The hannahTao project reported the same for Llama-3.2-1B.
