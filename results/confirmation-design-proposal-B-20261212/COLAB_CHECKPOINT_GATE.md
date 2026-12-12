# Colab: NPO/RMU checkpoint gate (ordinary cache only, about 5 min on a T4)

Runtime: T4 GPU. Use the shared environment (`requirements-shared.txt`). Restart after installing.

```python
# Cell 1: environment
!pip -q uninstall -y torchvision torchaudio
!pip -q install --extra-index-url https://download.pytorch.org/whl/cu128 -r https://raw.githubusercontent.com/vedtod07/kv-cache-unlearning/master/requirements-shared.txt
# then Runtime > Restart session
```

```python
# Cell 2: code (private repo: authenticate with a GitHub token stored in Colab secrets as GH_TOKEN)
from google.colab import userdata
import os, subprocess
tok = userdata.get('GH_TOKEN')
!git clone -q https://{tok}@github.com/vedtod07/kv-cache-unlearning.git kv
%cd kv
!git checkout -q b/confirmation-design-proposal && git log --oneline -1
```

```python
# Cell 3: ordinary-cache run on the 80 development items (no INT4)
M = ["retain90=open-unlearning/tofu_Llama-3.2-1B-Instruct_retain90@7114300c0049527a71833f5683965c358ad9dcbf",
     "npo=open-unlearning/unlearn_tofu_Llama-3.2-1B-Instruct_forget10_NPO_lr2e-05_beta0.5_alpha1_epoch10@eabf32c4883a5647c784c60c998b4b96cd48b798",
     "rmu=open-unlearning/unlearn_tofu_Llama-3.2-1B-Instruct_forget10_RMU_lr1e-05_layer5_scoeff100_epoch10@d7c1b9b20bb479acff44bd841b05742ea9ef5b2b"]
FX = ["results/day2/day2_20261019T122314559618Z/fixtures.json",
      "results/day4/day4_20261020T103718004368Z/fixtures-with-prompts.json"]
!python scripts/evaluate_cache.py --models {" ".join(M)} --fixtures {" ".join(FX)} --conditions ordinary --phase development --out_dir results/checkpoint-gate-run; echo exit=$?
```

```python
# Cell 4: gate decision, then zip everything to send back
!python scripts/checkpoint_gate.py results/checkpoint-gate-run --out results/checkpoint-gate-run/gate.json
!cd results && zip -qr /content/checkpoint-gate-run.zip checkpoint-gate-run && ls -la /content/checkpoint-gate-run.zip
from google.colab import files; files.download('/content/checkpoint-gate-run.zip')
```

If the evaluator stops with a chat-template hash error, that candidate fails the compatibility criterion. Record it and move to that method's next most-downloaded checkpoint.
