#!/usr/bin/env bash
# Wait for the old-SFT eval and the repair-checkpoint upload, then run the
# repair controller eval on the same Nebius L40S instance.
set -euo pipefail
cd /workspace/atom-zero
set -a
. /workspace/hf.env
set +a
source /workspace/venv/bin/activate
pip install -q pytest
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

while [ ! -f /workspace/OLD_EVAL_DONE ]; do
  sleep 20
done

mkdir -p /workspace/ckpt_repair
python - <<'PY'
import os, time
from huggingface_hub import HfApi, hf_hub_download
repo = "byjameson/atom-zero-6b-v6-ms-vast-sft-repair-3k"
api = HfApi(token=os.environ["HF_TOKEN"])
while not api.file_exists(repo, "model.pt", repo_type="model"):
    print("waiting for repair checkpoint on HF", flush=True)
    time.sleep(30)
p = hf_hub_download(repo, "model.pt", repo_type="model",
                    token=os.environ["HF_TOKEN"])
import shutil
shutil.copy(p, "/workspace/ckpt_repair/model.pt")
print("repair checkpoint", os.path.getsize("/workspace/ckpt_repair/model.pt"))
PY

python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /workspace/eval_tools/adapter \
  --code-backend dense \
  --code-checkpoint /workspace/ckpt_repair/model.pt \
  --code-tokenizer /workspace/eval_tools/chat_en_bpe8k.json \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 --max-new 512 \
  --out /workspace/two_model_eval_6b_sft_repair_512.json

python /workspace/upload_eval.py /workspace/two_model_eval_6b_sft_repair_512.json
touch /workspace/REPAIR_EVAL_DONE
