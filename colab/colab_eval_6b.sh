#!/usr/bin/env bash
# Full dense controller eval on a Colab T4 from a sharded HF checkpoint.
# This is the eval-only path used to validate the chat-template/raw_decode
# fixes without stopping the A10 trainer.
set -e

if [ -z "${HF_TOKEN:-}" ]; then
  echo "HF_TOKEN is required" >&2
  exit 1
fi
CKPT_REPO="${CKPT_REPO:-byjameson/atom-zero-6b-v6-ms-31200}"
OUT="${OUT:-/content/two_model_eval_6b_step31200_parserfix.json}"
OUT_NAME="${OUT_NAME:-two_model_eval_6b_step31200_parserfix.json}"

cd /content
rm -rf atom-zero eval_base eval_tools
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero
export PYTHONPATH=/content/atom-zero:/content/atom-zero/src

pip install -q -U "transformers==4.46.3" "peft==0.22.0" \
  accelerate tokenizers datasets

python scripts/join_parts.py \
  --repo "$CKPT_REPO" \
  --out /content/eval_base/model.pt \
  --token "$HF_TOKEN"

python - <<'PY'
import json
import torch

payload = torch.load("/content/eval_base/model.pt", map_location="cpu",
                     weights_only=False)
with open("/content/eval_base/config.json", "w", encoding="utf-8") as handle:
    json.dump(payload["config"], handle)
print("checkpoint_step", payload.get("step"), payload["config"])
PY

python - <<'PY'
import os
from huggingface_hub import snapshot_download

snapshot_download(
    "byjameson/atom-zero-1.5b-tool-use-v1",
    local_dir="/content/eval_tools",
    token=os.environ["HF_TOKEN"])
PY
cp /content/eval_tools/chat_en_bpe8k.json /content/eval_base/chat_en_bpe8k.json

HF_ENDPOINT=https://huggingface.co python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /content/eval_tools/adapter \
  --code-backend dense \
  --code-checkpoint /content/eval_base/model.pt \
  --code-tokenizer /content/eval_base/chat_en_bpe8k.json \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 --max-new 128 \
  --out "$OUT"

python - <<PY
import os
from huggingface_hub import HfApi

api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj="$OUT",
    path_in_repo="$OUT_NAME",
    repo_id="byjameson/atom-zero-6b-v6-ms",
    repo_type="model",
    commit_message="dense eval step 31200 with parser fixes")
print(open("$OUT", encoding="utf-8").read()[:3000])
PY
