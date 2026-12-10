#!/usr/bin/env bash
# Vast 4090: holdout11 eval for chat-quality v4 seed 61 only.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co
cd /workspace/atom-zero

python -m pip install -q --upgrade pip
python -m pip install -q torch==2.7.0 --index-url https://download.pytorch.org/whl/cu128
python -m pip uninstall -y torchvision torchaudio >/dev/null 2>&1 || true
python -m pip install -q "transformers==5.19.0" "peft==0.21.2" \
  "datasets==5.1.0" "accelerate==1.15.0" "tokenizers==0.23.3" \
  "huggingface_hub==2.2.0" "httpx2==2.10.0" "httpx==0.27.2" \
  "safetensors==0.8.0" jinja2 "scikit-learn==1.9.1" "numpy==2.4.6" pytest
python - <<'PY'
import torch
print("torch", torch.__version__, "cuda", torch.cuda.is_available())
if not torch.cuda.is_available():
    raise SystemExit("CUDA is not available")
PY

python - <<'PY'
from huggingface_hub import hf_hub_download

repo = "byjameson/atom-zero-chat-quality-v4-adapters"
for filename in ("adapter_config.json", "adapter_model.safetensors"):
    path = hf_hub_download(repo, f"s61/{filename}",
                           local_dir="/workspace/adapters")
    print("adapter", path, flush=True)
PY

BASE=byjameson/atom-zero-1.5b
S61=/workspace/adapters/s61
R=/workspace/results
mkdir -p "$R"

python research/chat_quality_eval.py --suite holdout11 --base "$BASE" \
  --adapter "$S61" --device cuda --max-new 128 \
  --out "$R/chat_quality_v4_s61_holdout11.json"
python research/chat_quality_eval_after_model.py --suite holdout11 --base "$BASE" \
  --adapter "$S61" --device cuda --max-new 128 \
  --out "$R/chat_quality_v4_s61_after_model_holdout11.json"

python - <<'PY'
import glob
import json
import os
import time
from pathlib import Path

from huggingface_hub import HfApi

api = HfApi(token=os.environ["HF_TOKEN"])
repo = "byjameson/atom-zero-chat-quality-v4-results"
api.create_repo(repo, private=True, exist_ok=True)
files = sorted(glob.glob("/workspace/results/chat_quality_v4_s61*.json"))
for path in files:
    api.upload_file(path_or_fileobj=path,
                    path_in_repo=Path(path).name,
                    repo_id=repo,
                    commit_message=Path(path).name)
    print("uploaded", Path(path).name, flush=True)
done_path = "/workspace/results/chat_eval_s61_done.json"
Path(done_path).write_text(json.dumps({
    "status": "ok",
    "files": [Path(path).name for path in files],
    "finished_epoch": int(time.time()),
}, indent=2) + "\n", encoding="utf-8")
api.upload_file(path_or_fileobj=done_path,
                path_in_repo="chat_eval_s61_done.json",
                repo_id=repo,
                commit_message="chat eval s61 done")
print("CHAT_EVAL_S61_DONE", flush=True)
PY
