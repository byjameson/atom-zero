#!/usr/bin/env bash
# Gate 1 dense eval for the completed 6B base on a fresh Vast 24GB GPU.
# Required env: HF_TOKEN, CKPT_REPO (e.g. byjameson/atom-zero-6b-v6-ms-vast-190600)
set -euo pipefail

: "${HF_TOKEN:?set HF_TOKEN}"
: "${CKPT_REPO:?set CKPT_REPO to the final -vast-<step> repo}"
: "${EVAL_OUT_NAME:=two_model_eval_6b_step190600.json}"
: "${STATUS_REPO:=byjameson/atom-zero-6b-v6-ms-vast}"
CID="${CID:-$(tr '\0' '\n' < /proc/1/environ | sed -n 's/^CONTAINER_ID=//p')}"
KEY="${KEY:-$(tr '\0' '\n' < /proc/1/environ | sed -n 's/^CONTAINER_API_KEY=//p')}"
if [ -z "$CID" ] || [ -z "$KEY" ]; then
  echo "missing Vast container id/key"
  exit 1
fi

trap 'echo "eval failed; stopping the instance"; command -v vastai >/dev/null 2>&1 && vastai stop instance "$CID" --api-key "$KEY" || true' ERR

export HF_TOKEN
export HF_ENDPOINT=https://huggingface.co
export HF_HUB_DISABLE_XET=1
export STATUS_REPO
export EVAL_OUT_NAME

cd /workspace
rm -rf atom-zero ckpt eval_tools
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero

pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  huggingface_hub vastai
# The Vast PyTorch image can ship a torchvision built for a different torch,
# which breaks the transformers Qwen2 import with torchvision::nms missing.
# The controller eval has no vision path, so remove it.
pip uninstall -y torchvision || true
pip install -q pytest

python scripts/join_parts.py --repo "$CKPT_REPO" --out /workspace/ckpt/model.pt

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
  --mbpp-count 30 --max-new 128 \
  --out "/workspace/${EVAL_OUT_NAME}"

python - <<'PY'
import os
from huggingface_hub import HfApi

name = os.environ.get("EVAL_OUT_NAME", "two_model_eval_6b_step190600.json")
api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj=f"/workspace/{name}",
    path_in_repo=name,
    repo_id=os.environ.get("STATUS_REPO", "byjameson/atom-zero-6b-v6-ms-vast"),
    repo_type="model",
    commit_message=f"Gate 1 dense eval ({name})",
)
print(open(f"/workspace/{name}", encoding="utf-8").read())
PY

echo "Gate 1 eval complete; destroying eval instance"
vastai destroy instance "$CID" -y --api-key "$KEY" || \
  vastai stop instance "$CID" --api-key "$KEY" || true
