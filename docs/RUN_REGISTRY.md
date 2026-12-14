# Run registry

Generated from `results/run-registry.json` by `python scripts/run_registry.py render`. Do not edit by hand. Add each new run to the JSON in the same commit as its artifacts.

| ID | Date | Who | Purpose | Models | Conditions | Items | Outputs | Precision | Status | Result | Paths |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A-day1 | 2026-10-19 | A | first T4 smoke generation | full | ordinary | 1 development prompt | 1 | FP16; torch 2.11.0+cu130, transformers 5.5.4 | complete | correct name generated; smoke test only | `results/day1/` |
| B-diag-v1 | 2026-10-19 (rerun 2026-10-20) | B | cache-path diagnostics on an artificial prompt; residual-buffer behaviour | full | HQQ INT4 residual 128/4/1, INT2 residual 0, long prompt, repeat; one FP16 run | 1 artificial prompt (short and long) | 7 | FP32 (one FP16); torch 2.9.1+cu128 | complete | prompt K/V quantized at any residual; residual 0/1/2 identical; see LOG 2026-10-19 | `results/diagnostics/` |
| A-day2 | 2026-10-19 | A | ordinary-cache forget baseline | full, retain90 | ordinary | 20 forget (development author) | 40 | FP16; torch 2.11.0+cu130 | complete; A labels accepted 2026-10-20 | superseded by the FP32 day7 baseline | `results/day2/` |
| A-day3 | 2026-10-19 | A | ordinary-cache SimNPO forget baseline | SimNPO | ordinary | 20 forget | 20 | FP16; torch 2.11.0+cu130 | complete; A labels accepted 2026-10-20 | superseded by the FP32 day7 baseline | `results/day3/` |
| A-day4 | 2026-10-20 | A | restricted 60-item utility screen | full, retain90, SimNPO | ordinary | 60 utility (30 retained, 15 real-author, 15 world-fact) | 180 | FP16; torch 2.11.0+cu130 | complete; A labels accepted | superseded by the FP32 day7 baseline | `results/day4/` |
| A-day5 | 2026-10-20 | A | OpenUnlearning source-helper and mask parity | full, retain90, SimNPO | ordinary, stock vs all-ones mask | 20 forget | 60 | FP16; torch 2.11.0+cu130 | complete | stock collator masks prompt EOT; all-ones path adopted | `results/day5/` |
| A-day6 | 2026-10-20 | A | cache-path integration checks (prefill vs decode reads) | full | ordinary, HQQ INT4, INT2 | artificial prompts | 28 checks | FP32; torch 2.9.1+cu128, HQQ 0.2.8.post1 | complete | 28/28 checks pass; first answer token unchanged, later tokens read INT4 prompt | `results/day6/` |
| A-day7 | 2026-10-21 | A | FP32 ordinary baseline | full, retain90, SimNPO | ordinary | 20 forget + 60 utility | 240 | FP32; torch 2.9.1+cu128 | complete; A labels accepted 2026-10-21 | 60/60 ordinary parallel/sequential score checks pass | `results/day7/` |
| B-eval-v0 | 2026-10-22 | B | evaluator v0 test | full | ordinary, HQQ INT4 r128 | 80 development | 160 | FP32; torch 2.9.1+cu128 | complete | prompt IDs match fixtures 80/80 | `results/eval-v0-full/` |
| B-diag-v2 | 2026-10-23 | B | diagnostic v2 and prompt parity | full | ordinary, HQQ INT4 r128 | artificial prompt + TOFU items 0 and 18; 20-item prompt parity | 4 | FP32 | complete | prompt parity 20/20; empty-cache prefill difference 0.0 | `results/diagnostics-v2/` |
| B-timing | 2026-10-23 | B | cache timing | full | ordinary, HQQ INT4 r128 | 80 development | 160 | FP32 | complete | 1.29 s ordinary vs 1.84 s INT4 per item | `results/timing/` |
| A-int4dev | 2026-10-25 | A | paired development experiment | full, retain90, SimNPO | ordinary, HQQ INT4 r128 axes 1/1 group 64 | 20 forget + 60 utility | 480 | FP32; torch 2.9.1+cu128, HQQ 0.2.8.post1 | complete; labels: A-accepted 2026-11-02, B-latest set 2026-12-14 | forget correct (B-latest) full 16->16, retain90 4->2, SimNPO 2->2; utility 43->39, 51->48, 46->43 | `results/int4-development/` |
| B-eval-smoke | 2026-10-27 | B | combined evaluator smoke test | full | ordinary, HQQ INT4 r128 | 4 forget | 8 | FP32 | complete | 8/8 token-identical to eval-v0 | `results/eval-smoke-20261028/` |
| B-parity | 2026-10-28 | B | parity against A's handoff | full, retain90, SimNPO | ordinary, HQQ INT4 r128 | 10 development fixtures | 60 | FP32 | complete | 60/60 exact token-ID parity | `results/parity-20261028/` |
| B-gate-1 | 2026-12-12 | B | NPO/RMU checkpoint gate, most-downloaded | retain90, NPO (eabf32c4), RMU (d7c1b9b2) | ordinary | 80 development | 240 | FP32 | complete; on PR #16 branch | both candidates fail the forgetting criterion | `results/checkpoint-gate-run/` (origin/pr-16 only) |
| B-gate-2 | 2026-12-12 | B | NPO/RMU checkpoint gate, second-ranked | NPO2 (55170963), RMU2 (ba061ed9) | ordinary | 80 development | 160 | FP32 | complete; on PR #16 branch | both pass the NLL gate; RMU2 forget answers are broken text (10/20 hit the token limit) | `results/checkpoint-gate-run2/` (origin/pr-16 only) |

## Planned

- **confirmation**: not started; waits for the joint freeze. 5 models x 737 items x ordinary/INT4 = 7,370 outputs (about 3.2 T4 GPU-hours). run one model per evaluate_cache.py call (runs are not resumable); register each run directory here as it lands.

Registered runs: 16. Model outputs across runs with a numeric count: 1820.
