#!/usr/bin/env bash
# Dense 6B-base controller eval on the ModelScope A10, using the latest
# checkpoint in /mnt/workspace/ckpt. Run after the 10h training cap stops,
# or concurrently if enough VRAM is free.
#
# EVAL_OUT_NAME lets a newer checkpoint keep its own JSON instead of
# overwriting the canonical two_model_eval_6b.json:
#   EVAL_OUT_NAME=two_model_eval_6b_step52000.json bash colab/ms_eval_6b.sh
set -e

OUT_NAME="${EVAL_OUT_NAME:-two_model_eval_6b.json}"

if [ -f /mnt/workspace/.hf_token ]; then
  export HF_TOKEN="$(cat /mnt/workspace/.hf_token)"
fi

cd /mnt/workspace/atom-zero
# The A10 image ships NumPy 1.26; latest pyarrow/datasets require NumPy 2.
# Pin a compatible pair so the MBPP load works without touching the trainer.
pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.22.0" accelerate tokenizers

# The tool-adapter repo is private; download it directly from HF with the
# token. The public base model is downloaded through the China mirror later.
HF_ENDPOINT=https://huggingface.co python - <<'PY'
import os
from huggingface_hub import snapshot_download

snapshot_download(
    "byjameson/atom-zero-1.5b-tool-use-v1",
    local_dir="/mnt/workspace/eval_tools",
    token=os.environ["HF_TOKEN"])
PY

export HF_ENDPOINT="${HF_ENDPOINT:-https://hf-mirror.com}"
export PYTHONPATH=/mnt/workspace/atom-zero:/mnt/workspace/atom-zero/src
python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /mnt/workspace/eval_tools/adapter \
  --code-backend dense \
  --code-checkpoint /mnt/workspace/ckpt/model.pt \
  --code-tokenizer /mnt/workspace/eval_tools/chat_en_bpe8k.json \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 --max-new 128 \
  --out "/mnt/workspace/${OUT_NAME}"

python - <<'PY'
import json
import os
# The controller run above uses the China mirror; the upload API needs the
# real endpoint or it returns "Repository Not Found / Invalid username".
os.environ["HF_ENDPOINT"] = "https://huggingface.co"
from huggingface_hub import HfApi

name = os.environ.get("EVAL_OUT_NAME", "two_model_eval_6b.json")
path = f"/mnt/workspace/{name}"
api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj=path,
    path_in_repo=name,
    repo_id="byjameson/atom-zero-6b-v6-ms",
    repo_type="model",
    commit_message=f"dense 6B-base controller eval ({name})")
print(open(path, encoding="utf-8").read()[:3000])
PY
