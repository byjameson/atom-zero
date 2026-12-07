#!/usr/bin/env bash
# Gate 2 SFT + eval for the completed 6B base on a fresh Vast 24GB GPU.
# Required env: HF_TOKEN, CKPT_REPO (e.g. byjameson/atom-zero-6b-v6-ms-vast-190600)
set -euo pipefail

: "${HF_TOKEN:?set HF_TOKEN}"
: "${CKPT_REPO:?set CKPT_REPO to the final -vast-<step> repo}"
: "${OUT_REPO:=byjameson/atom-zero-6b-v6-ms-vast-sft-2000}"
: "${STATUS_REPO:=byjameson/atom-zero-6b-v6-ms-vast}"
: "${SFT_STEPS:=2000}"
: "${SFT_EVAL_OUT:=two_model_eval_6b_sft.json}"
CID="${CID:-$(tr '\0' '\n' < /proc/1/environ | sed -n 's/^CONTAINER_ID=//p')}"
KEY="${KEY:-$(tr '\0' '\n' < /proc/1/environ | sed -n 's/^CONTAINER_API_KEY=//p')}"
if [ -z "$CID" ] || [ -z "$KEY" ]; then
  echo "missing Vast container id/key"
  exit 1
fi

export HF_TOKEN
export HF_ENDPOINT=https://huggingface.co
export HF_HUB_DISABLE_XET=1
# hf_transfer parallelizes large uploads; the default HTTP path on some Vast
# hosts is ~0.5-1 MB/s. Keep it optional so a missing wheel cannot fail the run.
export HF_HUB_ENABLE_HF_TRANSFER=1
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

trap 'echo "SFT failed; stopping the instance"; command -v vastai >/dev/null 2>&1 && vastai stop instance "$CID" --api-key "$KEY" || true' ERR

cd /workspace
rm -rf atom-zero sft_base sft_smoke sft_6b eval_tools
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero

pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.23" "numpy<2" hf_transfer vastai
pip uninstall -y torchvision || true
pip install -q pytest

python scripts/join_parts.py --repo "$CKPT_REPO" --out /workspace/sft_base/model.pt

python - <<'PY'
import os, shutil
from huggingface_hub import snapshot_download
snapshot_download(
    "byjameson/atom-zero-1.5b-tool-use-v1",
    local_dir="/workspace/eval_tools",
    token=os.environ["HF_TOKEN"],
)
shutil.copy(
    "/workspace/eval_tools/chat_en_bpe8k.json",
    "/workspace/sft_base/chat_en_bpe8k.json",
)
print("tokenizer copied from the tool-use snapshot", flush=True)
PY

echo "1-step SFT smoke on the joined checkpoint"
python research/finetune_copy_control.py \
  --base /workspace/sft_base \
  --train data/mbpp_code_sft/train.jsonl \
  --eval data/mbpp_code_sft/eval.jsonl \
  --out /workspace/sft_smoke \
  --steps 1 --lr 2e-6 --batch-size 1 --max-seq 256 \
  --content-weight 1.0 --seed 13 --freeze none \
  --device cuda \
  --result /workspace/sft_smoke/result.json \
  --comparison /workspace/sft_smoke/comparison.json

echo "full SFT: ${SFT_STEPS} steps"
python research/finetune_copy_control.py \
  --base /workspace/sft_base \
  --train data/mbpp_code_sft/train.jsonl \
  --eval data/mbpp_code_sft/eval.jsonl \
  --out /workspace/sft_6b \
  --steps "$SFT_STEPS" --lr 2e-6 --batch-size 1 --max-seq 256 \
  --content-weight 1.0 --seed 13 --freeze none \
  --device cuda \
  --result /workspace/sft_6b/result.json \
  --comparison /workspace/sft_6b/comparison.json

python - <<'PY'
import os
from huggingface_hub import HfApi
api = HfApi(token=os.environ["HF_TOKEN"])
repo = os.environ.get("OUT_REPO", "byjameson/atom-zero-6b-v6-ms-vast-sft-2000")
api.create_repo(repo_id=repo, repo_type="model", private=True, exist_ok=True)
api.upload_folder(
    repo_id=repo,
    repo_type="model",
    folder_path="/workspace/sft_6b",
    commit_message="Gate 2 SFT checkpoint and result",
)
print("uploaded", repo, flush=True)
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

python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /workspace/eval_tools/adapter \
  --code-backend dense \
  --code-checkpoint /workspace/sft_6b/model.pt \
  --code-tokenizer /workspace/eval_tools/chat_en_bpe8k.json \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 --max-new 128 \
  --out "/workspace/${SFT_EVAL_OUT}"

python - <<'PY'
import os
from huggingface_hub import HfApi
name = os.environ.get("SFT_EVAL_OUT", "two_model_eval_6b_sft.json")
api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj=f"/workspace/{name}",
    path_in_repo=name,
    repo_id=os.environ.get("STATUS_REPO", "byjameson/atom-zero-6b-v6-ms-vast"),
    repo_type="model",
    commit_message=f"Gate 2 SFT eval ({name})",
)
print(open(f"/workspace/{name}", encoding="utf-8").read())
PY

echo "Gate 2 complete; destroying SFT instance"
vastai destroy instance "$CID" -y --api-key "$KEY" || \
  vastai stop instance "$CID" --api-key "$KEY" || true
