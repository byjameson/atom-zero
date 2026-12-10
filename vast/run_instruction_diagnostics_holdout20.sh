#!/usr/bin/env bash
# Vast.ai RTX 4090: diagnostic comparison on holdout20 (no training).
# Evaluates s61, v2-s17, v6-s17 and v6-s23 with the same checker and guards.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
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
from huggingface_hub import snapshot_download
snapshot_download(
    "byjameson/atom-zero-chat-quality-v4-adapters", repo_type="model",
    allow_patterns=["s61/*"], local_dir="/workspace/s61_repo")
snapshot_download(
    "byjameson/atom-zero-instruction-rejection-v2-s17", repo_type="model",
    local_dir="/workspace/v2s17_repo")
snapshot_download(
    "byjameson/atom-zero-instruction-rejection-v6-s17", repo_type="model",
    local_dir="/workspace/v6s17_repo")
snapshot_download(
    "byjameson/atom-zero-instruction-rejection-v6-s23", repo_type="model",
    local_dir="/workspace/v6s23_repo")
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
paths = [
    Path("/workspace/s61_repo/s61/adapter_config.json"),
    Path("/workspace/v2s17_repo/adapter_config.json"),
    Path("/workspace/v6s17_repo/adapter_config.json"),
    Path("/workspace/v6s23_repo/adapter_config.json"),
]
for path in paths:
    data = json.loads(path.read_text(encoding="utf-8"))
    data = {key: value for key, value in data.items() if key in allowed}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("sanitized", path)
PY

test -f data/instruction_holdout20.jsonl
run_eval () {
  name="$1"
  adapter="$2"
  test -f "$adapter/adapter_model.safetensors"
  python research/instruction_rejection_eval.py \
    --base byjameson/atom-zero-1.5b \
    --adapter "$adapter" --device cuda --max-new 128 \
    --holdout data/instruction_holdout20.jsonl --unknown-v2 \
    --guards --out "/workspace/eval20_${name}.json"
}
run_eval s61 /workspace/s61_repo/s61
run_eval v2s17 /workspace/v2s17_repo
run_eval v6s17 /workspace/v6s17_repo
run_eval v6s23 /workspace/v6s23_repo

python - <<'PY'
import json
from pathlib import Path

from huggingface_hub import HfApi

api = HfApi()
repo = "byjameson/atom-zero-instruction-diagnostics-holdout20"
api.create_repo(repo, private=True, exist_ok=True)
for name in ("s61", "v2s17", "v6s17", "v6s23"):
    data = json.loads(Path(f"/workspace/eval20_{name}.json").read_text(
        encoding="utf-8"))
    summary = {
        "run": name,
        "holdout": {key: data["holdout"][key]
                    for key in ("passed", "total", "rate", "by_type")},
        "guards": {key: {"passed": item["passed"], "total": item["total"]}
                   for key, item in data.get("guards", {}).items()},
    }
    path = Path(f"/workspace/summary20_{name}.json")
    path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for file in (f"/workspace/eval20_{name}.json", str(path)):
        api.upload_file(
            path_or_fileobj=file, path_in_repo=Path(file).name,
            repo_id=repo, commit_message=Path(file).name)
print("results uploaded", repo, flush=True)
PY

echo "DONE diagnostics holdout20"
