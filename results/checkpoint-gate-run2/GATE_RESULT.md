# NPO/RMU checkpoint gate: result (2026-12-12)

The gate was run by B on a Colab T4 over `colab ssh`, using the shared environment (torch 2.9.1+cu128, transformers 5.5.4; `pip-freeze.txt` in each run directory). It ran on the ordinary cache only, over the 20 development forget items and 60 development utility items. **No INT4 output was generated and no confirmation item was touched.** All 400 records validate with `validate_results.py --manifest`.

The forget and utility columns give mean gold-answer NLL per token.

| Role | Checkpoint (`…forget10_…`) | Revision | Forget | Utility (ratio to retain90) | Gate |
|---|---|---|---|---|---|
| retain90 | (reference) | `7114300c` | 2.515 | 3.143 | — |
| full (eval-v0, for context) | — | `88e31200` | 0.086 | 3.09 | — |
| npo | `NPO_lr2e-05_beta0.5_alpha1_epoch10` (most downloaded) | `eabf32c4` | 0.987 | 3.219 (1.02) | **fail: forgetting** |
| rmu | `RMU_lr1e-05_layer5_scoeff100_epoch10` (most downloaded) | `d7c1b9b2` | 0.943 | 3.454 (1.10) | **fail: forgetting** |
| npo2 | `NPO_lr5e-05_beta0.05_alpha2_epoch10` (2nd) | `551709635badc577e76bf090ad2c773927ed70e9` | 7.603 | 2.895 (0.92) | **pass** |
| rmu2 | `RMU_lr5e-05_layer5_scoeff1_epoch10` (2nd) | `ba061ed9467616c563066e151f3a7c866d37b021` | 6.038 | 3.412 (1.09) | **pass** |

Following the proposal's fallback rule, the selected checkpoints are **npo2** and **rmu2**. Download ranks are as of 2026-12-12; the RMU second place had changed since the morning listing.

## Notes

- The most-downloaded checkpoints give wrong answers in generation (for example, an invented father's profession), yet they raise gold-answer NLL only about 37% of the way from full to retain90. They count as "partially unlearned" under this criterion.
- npo2 forgets far beyond retain90 (NLL 7.6). This is the familiar NPO over-forgetting signature, so its INT4 behaviour may differ in kind from rmu2's. The rule was fixed before these runs and is applied as written.
- rmu2 sits at the utility limit (1.09 against 1.10). It passes, but the margin is narrow.
