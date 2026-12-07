#!/usr/bin/env bash
# Nebius L40S controller recheck for the 8k code-SFT checkpoint (max-new 512).
# Runs on a fresh Ubuntu 24.04 CUDA image; no Vast tooling is used.
set -euo pipefail

: "${HF_TOKEN:?set HF_TOKEN}"
: "${CKPT_REPO:=byjameson/atom-zero-6b-v6-ms-vast-sft-v2-8k}"
: "${EVAL_OUT_NAME:=two_model_eval_6b_sft_v2_512.json}"
: "${STATUS_REPO:=byjameson/atom-zero-6b-v6-ms-vast}"

export HF_TOKEN
export HF_HUB_DISABLE_XET=1
export HF_ENDPOINT=https://huggingface.co
export STATUS_REPO
export EVAL_OUT_NAME
export CKPT_REPO

sudo apt-get update -qq
sudo apt-get install -y -qq git python3-venv python3-pip

mkdir -p /workspace
cd /workspace
rm -rf atom-zero venv ckpt eval_tools
python3 -m venv venv
# shellcheck disable=SC1091
source venv/bin/activate

pip install -q --upgrade pip
pip install -q "torch==2.4.0" --index-url https://download.pytorch.org/whl/cu121
pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.23" "numpy<2"
pip uninstall -y torchvision || true
pip install -q pytest

git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero

python - <<'PY'
import os, shutil
from huggingface_hub import hf_hub_download
path = hf_hub_download(
    os.environ.get("CKPT_REPO", "byjameson/atom-zero-6b-v6-ms-vast-sft-v2-8k"),
    "model.pt", repo_type="model", token=os.environ["HF_TOKEN"])
os.makedirs("/workspace/ckpt", exist_ok=True)
shutil.copy(path, "/workspace/ckpt/model.pt")
print("checkpoint", os.path.getsize("/workspace/ckpt/model.pt"), flush=True)
PY

python - <<'PY'
import os
from huggingface_hub import snapshot_download
snapshot_download(
    "byjameson/atom-zero-1.5b-tool-use-v1",
    local_dir="/workspace/eval_tools",
    token=os.environ["HF_TOKEN"],
)
PY

python - <<'PY'
import json
from pathlib import Path
path = Path("/workspace/eval_tools/adapter/adapter_config.json")
data = json.loads(path.read_text(encoding="utf-8"))
keep = {key: data[key] for key in (
    "peft_type", "task_type", "base_model_name_or_path", "r",
    "lora_alpha", "target_modules", "lora_dropout", "bias",
    "fan_in_fan_out", "inference_mode",
) if key in data}
path.write_text(json.dumps(keep, indent=2) + "\n", encoding="utf-8")
print("minimal adapter config", keep, flush=True)
PY

export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src
python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /workspace/eval_tools/adapter \
  --code-backend dense \
  --code-checkpoint /workspace/ckpt/model.pt \
  --code-tokenizer /workspace/eval_tools/chat_en_bpe8k.json \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 --max-new 512 \
  --out "/workspace/${EVAL_OUT_NAME}"

python - <<'PY'
import os
from huggingface_hub import HfApi
name = os.environ.get("EVAL_OUT_NAME", "two_model_eval_6b_sft_v2_512.json")
api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj=f"/workspace/{name}",
    path_in_repo=name,
    repo_id=os.environ.get("STATUS_REPO", "byjameson/atom-zero-6b-v6-ms-vast"),
    repo_type="model",
    commit_message=f"Gate 2 recheck on Nebius L40S ({name})",
)
print(open(f"/workspace/{name}", encoding="utf-8").read())
PY

touch /workspace/EVAL_DONE
echo "Nebius eval complete"
