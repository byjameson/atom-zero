#!/usr/bin/env bash
# Vast.ai RTX 4090: one instruction-rejection v2 seed (s61 init + KL anchor).
set -euo pipefail
: "${SEED:?set SEED}"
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

mkdir -p /workspace/data
python - <<'PY'
from huggingface_hub import hf_hub_download, snapshot_download
path = hf_hub_download(
    "byjameson/atom-zero-instruction-rejection-v2", "train_mix.jsonl",
    repo_type="dataset", local_dir="/workspace/data")
print("mix", path)
snapshot_download(
    "byjameson/atom-zero-chat-quality-v4-adapters", repo_type="model",
    allow_patterns=["s61/*"], local_dir="/workspace/s61_repo")
print("s61 adapter ready")
PY
python - <<'PY'
import json
from pathlib import Path
path = Path("/workspace/s61_repo/s61/adapter_config.json")
data = json.loads(path.read_text(encoding="utf-8"))
allowed = {
    "base_model_name_or_path", "bias", "fan_in_fan_out", "inference_mode",
    "init_lora_weights", "lora_alpha", "lora_dropout", "modules_to_save",
    "peft_type", "r", "target_modules", "task_type", "use_dora",
    "use_rslora",
}
data = {key: value for key, value in data.items() if key in allowed}
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print("sanitized s61 adapter_config", path)
PY
ROWS="$(wc -l < /workspace/data/train_mix.jsonl)"
echo "rows $ROWS"
test "$ROWS" -ge 1000
S61="/workspace/s61_repo/s61"
test -f "$S61/adapter_model.safetensors"
test -f "$S61/adapter_config.json"

OUT="/workspace/instruction_rejection_v2_s${SEED}"
ADAPTER="$OUT/adapter"
python research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data /workspace/data/train_mix.jsonl \
  --out "$OUT" \
  --steps 600 --seq 512 --batch 1 --grad-accum 8 --lr 5e-5 \
  --warmup 20 --dropout 0.05 --rank 32 --alpha 64 --seed "$SEED" \
  --load-4bit --init-adapter "$S61" --kl-ref "$S61" \
  --kl-beta 0.5 --kl-temp 2.0

test -f "$ADAPTER/adapter_model.safetensors"
echo "adapter files:"; ls -l "$ADAPTER"

python - "$SEED" <<'PY'
import os
import sys

from huggingface_hub import HfApi

seed = sys.argv[1]
api = HfApi(token=os.environ["HF_TOKEN"])
repo = f"byjameson/atom-zero-instruction-rejection-v2-s{seed}"
api.create_repo(repo, private=True, exist_ok=True)
api.upload_folder(
    folder_path=f"/workspace/instruction_rejection_v2_s{seed}/adapter",
    repo_id=repo,
    commit_message=f"instruction rejection v2 seed {seed} adapter",
)
print("adapter uploaded", repo, flush=True)
PY

python research/instruction_rejection_eval.py \
  --base byjameson/atom-zero-1.5b \
  --adapter "$ADAPTER" --device cuda --max-new 128 \
  --holdout data/instruction_rejection_v2/holdout.jsonl --unknown-v2 \
  --guards --out "/workspace/eval_s${SEED}.json"

python - "$SEED" <<'PY'
import json
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

seed = sys.argv[1]
api = HfApi(token=os.environ["HF_TOKEN"])
repo = "byjameson/atom-zero-instruction-rejection-v2-results"
api.create_repo(repo, private=True, exist_ok=True)
data = json.loads(Path(f"/workspace/eval_s{seed}.json").read_text(
    encoding="utf-8"))
summary = {
    "seed": seed,
    "holdout": {key: data["holdout"][key]
                for key in ("passed", "total", "rate", "by_type")},
    "guards": {name: {"passed": item["passed"], "total": item["total"]}
               for name, item in data.get("guards", {}).items()},
}
Path(f"/workspace/summary_s{seed}.json").write_text(
    json.dumps(summary, indent=2) + "\n", encoding="utf-8")
for name in (f"eval_s{seed}.json", f"summary_s{seed}.json"):
    api.upload_file(
        path_or_fileobj=f"/workspace/{name}",
        path_in_repo=name,
        repo_id=repo,
        commit_message=name,
    )
log = f"/workspace/instruction_rejection_v2_s{seed}/train_log.jsonl"
if os.path.isfile(log):
    api.upload_file(path_or_fileobj=log, path_in_repo=f"train_log_s{seed}.jsonl",
                    repo_id=repo, commit_message=f"train log seed {seed}")
print("results uploaded", repo, flush=True)
PY

echo "DONE seed $SEED"
