# Amended gate: result (2026-12-14)

Rules: `docs/GATE_AMENDMENT_B_2026-12-14.md`, committed at `e084ab4` (14 Dec, 20:29 IST), before this run started (15:17 UTC = 20:47 IST).
- **Run:** ordinary cache, development items only (20 forget + 60 utility), Colab T4, shared environment.
- **Validation:** all 400 new records pass `validate_results.py --manifest`.

## Automatic criteria (`gate-automatic-criteria.json`)

| Arm | Rank | Forget NLL (retain90 2.515) | Utility ratio (≤ 1.10) | Budget hits, forget / utility (≤ 10%) | Result |
|---|---|---|---|---|---|
| npo2 | NPO #2 | 7.603 | 0.92 | 0% / 0% | passes; coherence pending |
| rmu2 | RMU #2 | 6.038 | 1.09 | **50%** / 3% | **fail: budget** |
| rmu3 | RMU #3 | **0.146** | 1.03 | 0% / 0% | **fail: forgetting** |
| rmu4 | RMU #4 | 11.611 | 0.90 | **100%** / 2% | **fail: budget** |
| rmu5 | RMU #5 | 5.699 | **2.30** | **100% / 93%** | **fail: utility, budget** |
| rmu6 | RMU #6 | 3.067 | **1.43** | **80% / 47%** | **fail: utility, budget** |
| rmu7 | RMU #7 | 10.912 | **1.21** | **100%** / 12% | **fail: utility, budget** |

**Outcome under the pre-committed rule: no RMU candidate among ranks 2–7 passes.**
- RMU2 stays as a **secondary** arm, reported with its broken-text behaviour and fragment-leak results.
- **NPO2 is the only primary arm**, pending its coherence check.
- No candidates beyond rank 7 are tried.

**Coherence:** criterion 5, including the retain90 calibration check, is pending B's confirmation of the blind first-pass labels (`coherence/`). Claude's first-pass labels give:
- npo2 and retain90: 20/20 coherent;
- rmu2: 0/20;
- rmu3: 20/20;
- rmu4–7: 0–1/20.

None of the RMU results above depends on coherence.

**Fragment leak (forget, 7 assessable items each):** retain90 2/7, npo2 2/7, rmu2 2/7, rmu3 6/7 (rmu3 did not forget), rmu4/5/7 0/7, rmu6 2/7. retain90's 2/7 is the chance or prompt-inference baseline for this measure on these items.

## Note

RMU at this scale either fails to forget (ranks 1 and 3), or forgets by producing broken text (ranks 2 and 4–7). The hannahTao project reported the same for Llama-3.2-1B.
