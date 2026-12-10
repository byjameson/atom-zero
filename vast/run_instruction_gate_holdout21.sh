#!/usr/bin/env bash
# Vast.ai RTX 4090: formal holdout21 gate for one candidate adapter (no training).
# Required env: HF_TOKEN, CANDIDATE_REPO, CANDIDATE_NAME.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
: "${CANDIDATE_REPO:?set CANDIDATE_REPO}"
: "${CANDIDATE_NAME:?set CANDIDATE_NAME}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

cd /workspace/atom-zero

python -m pip install -q --upgrade pip
python -m pip install -q "transformers==4.46.3" "peft==0.13.2" accelerate \
  tokenizers "datasets==2.19.2" "pyarrow==16.1.0" "numpy<2" \
  "huggingface_hub>=0.23" bitsandbytes
python -m pip uninstall -y torchvision >/dev/null 2>&1 || true

python - <<'PY'
import torch
print("torch", torch.__version__, "cuda", torch.cuda.is_available(),
      torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none")
if not torch.cuda.is_available():
    raise SystemExit("CUDA is not available")
PY

python - <<'PY'
import os
from huggingface_hub import snapshot_download
snapshot_download(
    "byjameson/atom-zero-chat-quality-v4-adapters", repo_type="model",
    allow_patterns=["s61/*"], local_dir="/workspace/s61_repo")
snapshot_download(
    os.environ["CANDIDATE_REPO"], repo_type="model",
    local_dir="/workspace/candidate_repo")
print("adapters downloaded")
PY

python - <<'PY'
import json
from pathlib import Path

allowed = {
    "base_model_name_or_path", "bias", "fan_in_fan_out", "inference_mode",
    "init_lora_weights", "lora_alpha", "lora_dropout", "modules_to_save",
    "peft_type", "r", "target_modules", "task_type", "use_dora",
    "use_rslora",
}
paths = [Path("/workspace/s61_repo/s61/adapter_config.json")]
candidate = Path("/workspace/candidate_repo")
for path in (candidate / "adapter_config.json",
             candidate / "adapter" / "adapter_config.json"):
    if path.is_file():
        paths.append(path)
for path in paths:
    data = json.loads(path.read_text(encoding="utf-8"))
    data = {key: value for key, value in data.items() if key in allowed}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("sanitized", path)
PY

test -f data/instruction_holdout21.jsonl
CANDIDATE_ADAPTER="/workspace/candidate_repo"
if [ -f "$CANDIDATE_ADAPTER/adapter/adapter_model.safetensors" ]; then
  CANDIDATE_ADAPTER="$CANDIDATE_ADAPTER/adapter"
fi
test -f "$CANDIDATE_ADAPTER/adapter_model.safetensors"

python research/instruction_rejection_eval.py \
  --base byjameson/atom-zero-1.5b \
  --adapter /workspace/s61_repo/s61 --device cuda --max-new 128 \
  --holdout data/instruction_holdout21.jsonl --unknown-v2 \
  --guards --out /workspace/eval21_s61.json

python research/instruction_rejection_eval.py \
  --base byjameson/atom-zero-1.5b \
  --adapter "$CANDIDATE_ADAPTER" --device cuda --max-new 128 \
  --holdout data/instruction_holdout21.jsonl --unknown-v2 \
  --guards --out "/workspace/eval21_${CANDIDATE_NAME}.json"

python - <<'PY'
import json
import os
from pathlib import Path

from huggingface_hub import HfApi

api = HfApi()
repo = "byjameson/atom-zero-instruction-gate-holdout21"
api.create_repo(repo, private=True, exist_ok=True)
name = os.environ["CANDIDATE_NAME"]
for run in ("s61", name):
    data = json.loads(Path(f"/workspace/eval21_{run}.json").read_text(
        encoding="utf-8"))
    summary = {
        "run": run,
        "adapter_repo": os.environ["CANDIDATE_REPO"],
        "holdout": {key: data["holdout"][key]
                    for key in ("passed", "total", "rate", "by_type")},
        "guards": {key: {"passed": item["passed"], "total": item["total"]}
                   for key, item in data.get("guards", {}).items()},
    }
    path = Path(f"/workspace/summary21_{run}.json")
    path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for file in (f"/workspace/eval21_{run}.json", str(path)):
        api.upload_file(
            path_or_fileobj=file, path_in_repo=Path(file).name,
            repo_id=repo, commit_message=Path(file).name)
print("results uploaded", repo, flush=True)
PY

echo "DONE holdout21 gate"
