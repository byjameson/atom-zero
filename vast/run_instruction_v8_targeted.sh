#!/usr/bin/env bash
# Vast.ai RTX 4090: instruction v8 targeted branch (teacher data + one seed).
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
for path in (Path("/workspace/s61_repo/s61/adapter_config.json"),
             Path("/workspace/v2s17_repo/adapter_config.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    data = {key: value for key, value in data.items() if key in allowed}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("sanitized", path)
PY

test -f data/instruction_rejection_v8/prompts.jsonl
test -f data/instruction_holdout22.jsonl
test -f data/instruction_holdout23.jsonl

if [ ! -s data/instruction_rejection_v8/teacher_accepted.jsonl ]; then
  python research/teacher_instruction_v8.py \
    --prompts data/instruction_rejection_v8/prompts.jsonl \
    --out data/instruction_rejection_v8/teacher_accepted.jsonl \
    --samples 6 --max-new 96 --seed 211
fi

python research/build_instruction_v8_mix.py
ROWS="$(wc -l < data/instruction_rejection_v8/train_mix.jsonl)"
echo "v8 mix rows $ROWS"
test "$ROWS" -ge 1400

OUT=/workspace/instruction_rejection_v8_s17
python research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/instruction_rejection_v8/train_mix.jsonl \
  --out "$OUT" \
  --steps 600 --seq 512 --batch 1 --grad-accum 8 --lr 5e-5 \
  --warmup 20 --dropout 0.05 --rank 32 --alpha 64 --seed 17 \
  --load-4bit --init-adapter /workspace/v2s17_repo \
  --kl-ref /workspace/v2s17_repo --kl-beta 0.4 --kl-temp 2.0

test -f "$OUT/adapter/adapter_model.safetensors"

python - <<'PY'
import os
from huggingface_hub import HfApi

api = HfApi(token=os.environ["HF_TOKEN"])
repo = "byjameson/atom-zero-instruction-rejection-v8-s17"
api.create_repo(repo, private=True, exist_ok=True)
api.upload_folder(
    folder_path="/workspace/instruction_rejection_v8_s17/adapter",
    repo_id=repo, commit_message="instruction v8 targeted seed 17 adapter")
print("adapter uploaded", repo, flush=True)
PY

python research/instruction_rejection_eval.py \
  --base byjameson/atom-zero-1.5b \
  --adapter "$OUT/adapter" --device cuda --max-new 128 \
  --holdout data/instruction_holdout22.jsonl --unknown-v2 \
  --guards --out /workspace/eval22_v8s17.json

python research/instruction_rejection_eval.py \
  --base byjameson/atom-zero-1.5b \
  --adapter /workspace/s61_repo/s61 --device cuda --max-new 128 \
  --holdout data/instruction_holdout22.jsonl --unknown-v2 \
  --guards --out /workspace/eval22_s61.json

python research/instruction_rejection_eval.py \
  --base byjameson/atom-zero-1.5b \
  --adapter "$OUT/adapter" --device cuda --max-new 128 \
  --holdout data/instruction_holdout23.jsonl --unknown-v2 \
  --guards --out /workspace/eval23_v8s17.json

python research/instruction_rejection_eval.py \
  --base byjameson/atom-zero-1.5b \
  --adapter /workspace/s61_repo/s61 --device cuda --max-new 128 \
  --holdout data/instruction_holdout23.jsonl --unknown-v2 \
  --guards --out /workspace/eval23_s61.json

python - <<'PY'
import json
from pathlib import Path

from huggingface_hub import HfApi

api = HfApi()
repo = "byjameson/atom-zero-instruction-v8-results"
api.create_repo(repo, private=True, exist_ok=True)
for name in ("22_v8s17", "22_s61", "23_v8s17", "23_s61"):
    data = json.loads(Path(f"/workspace/eval{name}.json").read_text(
        encoding="utf-8"))
    summary = {
        "run": name,
        "holdout": {key: data["holdout"][key]
                    for key in ("passed", "total", "rate", "by_type")},
        "guards": {key: {"passed": item["passed"], "total": item["total"]}
                   for key, item in data.get("guards", {}).items()},
    }
    path = Path(f"/workspace/summary{name}.json")
    path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for file in (f"/workspace/eval{name}.json", str(path)):
        api.upload_file(
            path_or_fileobj=file, path_in_repo=Path(file).name,
            repo_id=repo, commit_message=Path(file).name)
for name in ("teacher_accepted.jsonl", "train_mix.jsonl", "manifest.json",
             "teacher_manifest.json", "prompts_manifest.json"):
    path = Path("data/instruction_rejection_v8") / name
    if path.is_file():
        api.upload_file(
            path_or_fileobj=str(path), path_in_repo=name, repo_id=repo,
            commit_message=name)
print("results uploaded", repo, flush=True)
PY

echo "DONE instruction v8"
