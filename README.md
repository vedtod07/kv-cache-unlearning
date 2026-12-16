# Does Forgetting Survive KV-Cache Compression?

**Unlearned language models are tested in full precision, but they are often served with a compressed KV cache. We test whether that compression brings forgotten facts back.**

> **Status, 17 Dec 2026:** the design is frozen, all 10,410 confirmation answers are generated and validated, and labelling is about to start. **No confirmation results exist yet.** [Full status →](docs/STATUS.md)

---

## The question in one picture

```mermaid
flowchart LR
    A["Unlearned model<br/>(weights fixed)"] --> B["Question about a<br/>forgotten author"]
    B --> C{"KV cache"}
    C -->|ordinary, FP32| D["Answer 1"]
    C -->|HQQ INT4| E["Answer 2"]
    D --> F{"Did the forgotten fact<br/>come back in Answer 2?"}
    E --> F
    F --> G["Compare with retain90:<br/>a model that never saw the author"]
```

Machine unlearning removes specific knowledge from a model's **weights**. Earlier work showed that quantizing the *weights* can undo unlearning ([Zhang et al., ICLR 2025](https://arxiv.org/abs/2410.16454)). Deployments also compress something else: the **KV cache**, the model's stored attention state, which grows with every token and dominates memory at long context.

Here the weights stay exactly the same, and only the cache is quantized. **If the forgotten facts reappear, an unlearning check that passes in the lab could fail in production.**

## Why the comparison is fair

A quantized model can get a few answers right by luck, because the noise happens to land on the right fact. To separate luck from recovery, every result is compared with **retain90**: the same model trained without the forgotten authors. It never knew the facts, so whatever it "recovers" under INT4 is chance.

The primary measure is the **conditional gain rate**, the share of answers that were wrong with the ordinary cache and become correct under INT4:

$$G = P(\text{INT4 correct} \mid \text{ordinary not correct}), \qquad \Delta = G_{\text{NPO2}} - G_{\text{retain90}}$$

## Design at a glance

| | |
|---|---|
| **Model** | Llama-3.2-1B-Instruct (OpenUnlearning checkpoints) |
| **Benchmark** | TOFU forget10: 19 fictitious authors, 380 forget questions and 357 utility questions |
| **Primary arm** | NPO (`lr5e-05`, `beta0.05`, `alpha2`, 10 epochs), chosen by a pre-registered checkpoint gate |
| **Control** | retain90, which never trained on the forgotten authors |
| **Descriptive arms** | RMU, the full (not unlearned) model, SimNPO |
| **Primary cache** | HQQ INT4: group 64, axes 1/1, residual 128 (the prompt's K/V is stored quantized) |
| **Secondary conditions** | residual 1 (answer tokens quantized as well), and 4-bit **weights** as a positive control |
| **Decoding** | greedy, 64 new tokens, FP32, batch 1, a fresh cache per item, on a Tesla T4 |
| **Primary endpoint** | 243 forget items where a correct answer can only come from remembering the author |
| **Statistics** | exact cluster sign-flip tests over the 19 authors, Holm tiers, a ±5 pp margin; nulls reported with an upper bound |
| **Labels** | rubric v1.1 (correctness and behaviour); AI first pass, every label confirmed by a human, adjudicated by both authors |

## How we kept ourselves honest

- **Pre-registered and frozen.** Before any confirmation output was opened, both authors signed a freeze record. It hashes the spec, allocation, analysis script, evaluator, rubric, environment and run plan (17 files, merge commit `bc4fcd4`). The analysis script refuses to run if any hash differs.
- **Blind labelling.** The annotation queue hides the model, condition and anything that hints at them. The two answers of a pair are placed in different batches. The key is held back, and its sha256 is [committed in advance](results/confirmation-annotation/KEY_COMMITMENT.md).
- **Deterministic and checked.**
  - Every run records its commit, environment hash and scoring gate.
  - Ordinary answers reproduced token for token across three separate GPU runtimes.
  - Every GPU run is listed in the [run registry](docs/RUN_REGISTRY.md).
- **Deviations disclosed.** Every departure from the plan is logged with its reason in [`docs/LOG.md`](docs/LOG.md) and [`docs/DECISIONS.md`](docs/DECISIONS.md). For example, generation started before the freeze was merged (from identical code), and Colab ended two runtimes mid-run.

## Progress

| | Step | |
|---|---|---|
| ✅ | Development study: 480 answers, one author | Oct–Nov 2026 |
| ✅ | Checkpoint gate, item spec, rubric v1.1 | Dec 2026 |
| ✅ | Smoke test on a fresh T4 | 15 Dec |
| ✅ | **Freeze**, signed by both authors | 16 Dec |
| ✅ | Confirmation generation: 18 run directories, 10,410 answers | 15–16 Dec |
| ✅ | Blind annotation queue: 2,073 judgments | 17 Dec |
| ⏳ | Labelling and adjudication | next |
| ⏳ | Analysis and paper (target: ICML 2027 workshop) | 2027 |

## Run it yourself

The tests need no GPU and no model downloads:

```bash
python3 -m unittest discover -s tests -v
```

Generate answers (Colab T4 or any CUDA GPU; pinned environment in `requirements-shared.txt`):

```bash
pip install -r requirements-shared.txt
python scripts/evaluate_cache.py --phase confirmation \
  --models npo=open-unlearning/unlearn_tofu_Llama-3.2-1B-Instruct_forget10_NPO_lr5e-05_beta0.05_alpha2_epoch10@551709635badc577e76bf090ad2c773927ed70e9 \
  --fixtures results/confirmation-design-proposal-B-20261212/fixtures/forget.json \
  --conditions ordinary quantized --out_dir my-run
python scripts/validate_results.py my-run/<run_id>/items.jsonl --manifest my-run/<run_id>/manifest.json
```

The full pipeline (generation → blind queue → labels → analysis) is in [`RUN_PLAN.md`](results/confirmation-design-proposal-B-20261212/RUN_PLAN.md).

## What's where

| Path | Contents |
|---|---|
| [`docs/STATUS.md`](docs/STATUS.md) | current state, gaps and next steps |
| [`docs/PAPER_DRAFT.md`](docs/PAPER_DRAFT.md) | paper draft: methods written, results pending |
| [`docs/RUBRIC.md`](docs/RUBRIC.md) | annotation rubric v1.1 |
| [`docs/RESIDUAL_POLICY_EXPLAINER_2026-12-14.md`](docs/RESIDUAL_POLICY_EXPLAINER_2026-12-14.md) | what INT4 actually quantizes at residual 128 and at residual 1 |
| [`results/freeze/`](results/freeze/) | the signed freeze record |
| [`results/confirmation-run*/`](results/confirmation-run/README.md) | confirmation outputs (main, residual-1, weight-4) |
| [`results/confirmation-annotation/`](results/confirmation-annotation/KEY_COMMITMENT.md) | the blind queue and the key commitment |
| `scripts/evaluate_cache.py` | paired ordinary/quantized evaluator |
| `scripts/select_changed_pairs.py`, `carry_labels.py`, `pool_blind_sheet.py` | blind annotation pipeline |
| `scripts/confirmation_analysis.py` | frozen analysis (estimand, tests, sensitivity sets) |
| [`docs/LOG.md`](docs/LOG.md), [`docs/DECISIONS.md`](docs/DECISIONS.md) | chronology and every joint decision |
| [`docs/RUN_REGISTRY.md`](docs/RUN_REGISTRY.md) | every GPU run, with its paths and status |

Older planning documents (blueprint, week plans, reviews) remain in `docs/` as a dated record.

## Scope and limits

This study covers one 1B model, one benchmark, one checkpoint per method and one cache quantizer, using Hugging Face Transformers 5.5.4 cache semantics. At residual 128, only the prompt's K/V is quantized. Residual 1 and 4-bit weights are declared secondary conditions. Labels start from an AI first pass, and a human confirms every one. A null result will be reported as a bound ("recovery, if any, is below U pp"), not as proof of safety.

## Authors

Two coauthors: [0x-vedant](https://github.com/0x-vedant) (measurement protocol, annotation, statistics, validation) and [vedtod07](https://github.com/vedtod07) (cache implementation, evaluator, GPU runs). AI assistance (Claude) was used for code, drafting and first-pass labels. Each use is disclosed where it happened.

*License: not yet chosen.*
