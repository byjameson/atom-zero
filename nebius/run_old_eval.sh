#!/usr/bin/env bash
# Old MBPP-only SFT (seed 13) controller eval at max-new 512 on Nebius L40S.
set -euo pipefail
cd /workspace/atom-zero
set -a
. /workspace/hf.env
set +a
source /workspace/venv/bin/activate
pip install -q pytest
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

mkdir -p /workspace/ckpt_old
python - <<'PY'
import os, shutil
from huggingface_hub import hf_hub_download
p = hf_hub_download(
    "byjameson/atom-zero-6b-v6-ms-vast-sft-2000", "model.pt",
    repo_type="model", token=os.environ["HF_TOKEN"])
shutil.copy(p, "/workspace/ckpt_old/model.pt")
print("old checkpoint", os.path.getsize("/workspace/ckpt_old/model.pt"))
PY

python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /workspace/eval_tools/adapter \
  --code-backend dense \
  --code-checkpoint /workspace/ckpt_old/model.pt \
  --code-tokenizer /workspace/eval_tools/chat_en_bpe8k.json \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 --max-new 512 \
  --out /workspace/two_model_eval_6b_sft_old_512.json

python /workspace/upload_eval.py /workspace/two_model_eval_6b_sft_old_512.json
touch /workspace/OLD_EVAL_DONE
