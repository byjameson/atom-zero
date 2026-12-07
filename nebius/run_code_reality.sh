#!/usr/bin/env bash
# Code-specialized reality check: Qwen2.5-Coder as the code backend.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
: "${CODE_BASE:=Qwen/Qwen2.5-Coder-1.5B-Instruct}"
: "${EVAL_OUT:=two_model_eval_qwen25coder15b_512.json}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

sudo apt-get update -qq
sudo apt-get install -y -qq git python3-venv python3-pip

mkdir -p /workspace
cd /workspace
rm -rf atom-zero venv eval_tools
python3 -m venv venv
# shellcheck disable=SC1091
source venv/bin/activate
pip install -q --upgrade pip
pip install -q "torch==2.7.0" --index-url https://download.pytorch.org/whl/cu128
pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.23" "numpy<2"
pip uninstall -y torchvision || true
pip install -q pytest

git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero

python - <<'PY'
import os
from huggingface_hub import snapshot_download
snapshot_download("byjameson/atom-zero-1.5b-tool-use-v1",
                  local_dir="/workspace/eval_tools",
                  token=os.environ["HF_TOKEN"])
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
  --code-backend hf \
  --code-base "$CODE_BASE" \
  --code-adapter "" \
  --max-new 512 \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 \
  --out "/workspace/${EVAL_OUT}"

python /workspace/upload_eval.py "/workspace/${EVAL_OUT}"
touch /workspace/CODE_REALITY_DONE
