# Smoke test, 15 Dec 2026 (RUN_PLAN step 0)

Fresh Colab T4 runtime, master at `c042b11` (after PRs #18 and #19), clean install of `requirements-shared.txt`.

| Check | Result |
|---|---|
| Install | `pip install -r requirements-shared.txt` exit 0; torch 2.9.1+cu128, transformers 5.5.4, CUDA available, bitsandbytes 0.51.0 from the pin |
| Test suite (GPU runtime) | 71 passed |
| KV cache, `--limit 2`, NPO2, development fixtures | 2 ok + 2 ok, 0 ordinary-gate failures, exit 0 |
| 4-bit weights, `--quantized_means weights --limit 2`, NPO2 | 2 ok + 2 ok, 0 ordinary-gate failures, exit 0 |
| `quant_state` check (new in #18) | passed on the GPU: blocksize 64, fp4, no double quantization, read from all 112 `Linear4bit` modules |
| Manifests | all 4 validate with `validate_results.py --manifest` |
| Ordinary answers, KV run vs weights run | token-identical on both items |

Compressed answers changed on 1 of 2 items (KV cache) and 2 of 2 (4-bit weights). These are 2 development items only; they are not results.

Model: `open-unlearning/unlearn_tofu_Llama-3.2-1B-Instruct_forget10_NPO_lr5e-05_beta0.05_alpha2_epoch10@551709635badc577e76bf090ad2c773927ed70e9`.
Fixtures: `results/int4-development/int4dev_20261025T142729681517Z/fixtures.json` (items forget10:train:0 and :1).
Files: run directories under `kv-cache/` and `weights/`, `pip-freeze.txt`, and `smoke.log` (full console output).
No confirmation items were touched.
