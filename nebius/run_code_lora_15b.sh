#!/usr/bin/env bash
# 1.5B Atom Zero code LoRA (600 steps) + merge + file-fix OOD pipeline eval.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

sudo apt-get update -qq
sudo apt-get install -y -qq git python3-venv python3-pip

mkdir -p /workspace
cd /workspace
rm -rf atom-zero venv
python3 -m venv venv
# shellcheck disable=SC1091
source venv/bin/activate
pip install -q --upgrade pip
pip install -q "torch==2.7.0" --index-url https://download.pytorch.org/whl/cu128
pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.23" "numpy<2" pytest

git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

python nebius/prep_15b_data.py
python research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/code_sft_15b/train.jsonl \
  --out /workspace/code_lora \
  --steps 600 --seq 512 --batch 1 --grad-accum 8 --lr 1e-4 \
  --merge-out /workspace/code_15b_merged

python research/controller_eval.py \
  --policy pipeline \
  --base /workspace/code_15b_merged \
  --adapter "" \
  --max-new 512 \
  --mbpp-count 30 --skip-fresh \
  --out /workspace/two_model_eval_15b_lora_512.json

python - <<'PY'
import os
from huggingface_hub import HfApi
api = HfApi(token=os.environ["HF_TOKEN"])
repo = "byjameson/atom-zero-1.5b-code-lora"
api.create_repo(repo_id=repo, repo_type="model", private=True, exist_ok=True)
api.upload_folder(repo_id=repo, repo_type="model",
                  folder_path="/workspace/code_lora",
                  commit_message="1.5B code LoRA adapter")
api.upload_file(
    path_or_fileobj="/workspace/two_model_eval_15b_lora_512.json",
    path_in_repo="two_model_eval_15b_lora_512.json",
    repo_id="byjameson/atom-zero-6b-v6-ms-vast",
    repo_type="model",
    commit_message="1.5B code LoRA pipeline OOD")
print("uploaded")
PY
touch /workspace/LORA15B_DONE
