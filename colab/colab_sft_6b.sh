#!/usr/bin/env bash
# SFT pilot on the Colab T4 from the latest 6B status checkpoint.
# 100 steps on the 814-task MBPP corpus, then the fresh-six controller eval.
set -e

if [ -z "${HF_TOKEN:-}" ]; then
  echo "HF_TOKEN is required" >&2
  exit 1
fi

# The shared status repo (atom-zero-6b-v6-ms) accumulated stale same-size
# parts from an interrupted upload, so the join SHA did not match. The clean
# repo contains one consistent snapshot and its manifest.
CKPT_REPO="${CKPT_REPO:-byjameson/atom-zero-6b-v6-ms-clean}"

cd /content
rm -rf atom-zero sft_base sft_run tool_adapter
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero
export PYTHONPATH="/content/atom-zero:/content/atom-zero/src${PYTHONPATH:+:$PYTHONPATH}"
pip install -q -U transformers peft accelerate datasets tokenizers

echo "checkpoint repo: $CKPT_REPO"
python scripts/join_parts.py \
  --repo "$CKPT_REPO" \
  --out /content/sft_base/model.pt \
  --token "$HF_TOKEN"

python - <<'PY'
import json
import torch

payload = torch.load("/content/sft_base/model.pt", map_location="cpu",
                     weights_only=False)
with open("/content/sft_base/config.json", "w", encoding="utf-8") as handle:
    json.dump(payload["config"], handle)
print("checkpoint_step", payload.get("step"), payload["config"])
PY

python - <<'PY'
from huggingface_hub import snapshot_download

snapshot_download(
    "byjameson/atom-zero-1.5b-tool-use-v1",
    local_dir="/content/tool_adapter")
PY
cp /content/tool_adapter/chat_en_bpe8k.json \
  /content/sft_base/chat_en_bpe8k.json

python research/build_mbpp_code_sft.py --out data/mbpp_code_sft

python research/finetune_copy_control.py \
  --base /content/sft_base \
  --train data/mbpp_code_sft/train.jsonl \
  --eval data/mbpp_code_sft/eval.jsonl \
  --out /content/sft_run \
  --steps 100 --lr 1e-4 --batch-size 1 --max-seq 512 \
  --content-weight 1.0 --seed 2026 \
  --result /content/sft_result.json \
  --comparison /content/sft_compare.json \
  --device cuda

python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /content/tool_adapter/adapter \
  --code-backend dense \
  --code-checkpoint /content/sft_run/model.pt \
  --code-tokenizer /content/sft_base/chat_en_bpe8k.json \
  --fresh-root examples/agent_loop_fresh \
  --limit-fresh 6 --skip-mbpp --max-new 64 \
  --out /content/dense_sft_eval.json

python - <<'PY'
import os
from pathlib import Path

from huggingface_hub import HfApi

api = HfApi(token=os.environ["HF_TOKEN"])
for name in ("sft_result.json", "sft_compare.json", "dense_sft_eval.json"):
    path = Path("/content") / name
    if path.is_file():
        api.upload_file(
            path_or_fileobj=str(path),
            path_in_repo=f"sft_pilot/{name}",
            repo_id="byjameson/atom-zero-6b-v6-ms",
            repo_type="model",
            commit_message=f"SFT pilot {name}")
        print(name, "uploaded", path.stat().st_size)
PY

cat /content/sft_result.json
cat /content/dense_sft_eval.json
