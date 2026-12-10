#!/usr/bin/env bash
# Vast.ai RTX 4090 job: 4.6 code LoRA v3, one seed, full pre-registered gate.
#
# The combined 22,317-row corpus is private on the Hub:
#   byjameson/atom-zero-code-sft-v3-22k/train.jsonl
#
# The job trains one rank-32 adapter, then evaluates:
#   - OOD-A (MBPP 11-40), with fresh six + tool gate
#   - OOD-B (MBPP 41-70), fresh skipped because the tool gate already ran
#   - authored 24-task code holdout
# and uploads the adapter plus every JSON to private Hub repos.
set -euo pipefail
: "${SEED:?set SEED}"
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

cd /workspace/atom-zero

python -m pip install -q --upgrade pip
python -m pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.13" "numpy<2" pytest
# The Vast PyTorch image can ship a torchvision built for another torch;
# transformers does not need it for text models.
python -m pip uninstall -y torchvision >/dev/null 2>&1 || true

python - <<'PY'
import torch
print("torch", torch.__version__, "cuda", torch.cuda.is_available(),
      torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none")
if not torch.cuda.is_available():
    raise SystemExit("CUDA is not available")
PY

python - <<'PY'
from huggingface_hub import hf_hub_download
path = hf_hub_download(
    "byjameson/atom-zero-code-sft-v3-22k", "train.jsonl",
    repo_type="dataset", local_dir="/workspace/data")
print("data", path)
PY
ROWS="$(wc -l < /workspace/data/train.jsonl)"
echo "rows $ROWS"
test "$ROWS" = "22317"

OUT="/workspace/code_lora_v3_s${SEED}"
ADAPTER="$OUT/adapter"
python research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data /workspace/data/train.jsonl \
  --out "$OUT" \
  --steps 1200 --seq 512 --batch 1 --grad-accum 8 --lr 1e-4 \
  --rank 32 --alpha 64 --seed "$SEED"

test -f "$ADAPTER/adapter_config.json"
echo "adapter files:"; ls -l "$ADAPTER"

upload_result() {
  local name="$1"
  python - "$SEED" "$name" <<'PY'
import os
import sys

from huggingface_hub import HfApi

seed, name = sys.argv[1], sys.argv[2]
api = HfApi(token=os.environ["HF_TOKEN"])
api.create_repo("byjameson/atom-zero-46-results", private=True, exist_ok=True)
api.upload_file(
    path_or_fileobj=f"/workspace/{name}",
    path_in_repo=name,
    repo_id="byjameson/atom-zero-46-results",
    commit_message=name,
)
print("uploaded", name, flush=True)
PY
}

# Preserve the trained adapter before any evaluation can fail.
python - "$SEED" <<'PY'
import os
import sys

from huggingface_hub import HfApi

seed = sys.argv[1]
api = HfApi(token=os.environ["HF_TOKEN"])
repo = f"byjameson/atom-zero-1.5b-code-lora-v3-s{seed}"
api.create_repo(repo, private=True, exist_ok=True)
api.upload_folder(
    folder_path=f"/workspace/code_lora_v3_s{seed}/adapter",
    repo_id=repo,
    commit_message=f"4.6 code LoRA v3 seed {seed} final adapter",
)
results = "byjameson/atom-zero-46-results"
api.create_repo(results, private=True, exist_ok=True)
log_path = f"/workspace/code_lora_v3_s{seed}/train_log.jsonl"
if os.path.isfile(log_path):
    api.upload_file(
        path_or_fileobj=log_path,
        path_in_repo=f"train_log_s{seed}.jsonl",
        repo_id=results,
        commit_message=f"train log seed {seed}",
    )
print("adapter uploaded before eval", flush=True)
PY

# OOD-A keeps the fresh six + tool gate in the same report.
python research/controller_eval.py \
  --policy pipeline \
  --base byjameson/atom-zero-1.5b \
  --adapter "$ADAPTER" --max-new 512 \
  --mbpp-count 30 --mbpp-offset 0 \
  --out "/workspace/ood_a_s${SEED}.json"
upload_result "ood_a_s${SEED}.json"

python research/controller_eval.py \
  --policy pipeline \
  --base byjameson/atom-zero-1.5b \
  --adapter "$ADAPTER" --max-new 512 \
  --mbpp-count 30 --mbpp-offset 30 --skip-fresh \
  --out "/workspace/ood_b_s${SEED}.json"
upload_result "ood_b_s${SEED}.json"

python research/eval_authored_code.py \
  --family code --split holdout \
  --base byjameson/atom-zero-1.5b \
  --adapter "$ADAPTER" --max-new 512 \
  --out "/workspace/authored_s${SEED}.json"
upload_result "authored_s${SEED}.json"

python - "$SEED" <<'PY'
import json
import sys

seed = sys.argv[1]
a = json.load(open(f"/workspace/ood_a_s{seed}.json", encoding="utf-8"))
b = json.load(open(f"/workspace/ood_b_s{seed}.json", encoding="utf-8"))
c = json.load(open(f"/workspace/authored_s{seed}.json", encoding="utf-8"))
kept = [row for row in b.get("mbpp", [])
        if row.get("name") not in ("mbpp_49", "mbpp_67")]
summary = {
    "seed": seed,
    "ood_a_passed": a.get("mbpp_passed"),
    "ood_a_examples": a.get("mbpp_examples"),
    "ood_b_raw_passed": b.get("mbpp_passed"),
    "ood_b_raw_examples": b.get("mbpp_examples"),
    "ood_b_clean_passed": sum(1 for row in kept if row.get("success")),
    "ood_b_clean_examples": len(kept),
    "fresh_passed": a.get("fresh_passed"),
    "fresh_examples": a.get("fresh_examples"),
    "tool_gate": a.get("tool_gate"),
    "authored_passed": c.get("passed"),
    "authored_examples": c.get("examples"),
}
print("SUMMARY", json.dumps(summary), flush=True)
with open(f"/workspace/summary_s{seed}.json", "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=2)
    fh.write("\n")
PY

python - "$SEED" <<'PY'
import os
import sys

from huggingface_hub import HfApi

seed = sys.argv[1]
api = HfApi(token=os.environ["HF_TOKEN"])
results_repo = "byjameson/atom-zero-46-results"
api.create_repo(results_repo, private=True, exist_ok=True)
for name in (f"ood_a_s{seed}.json", f"ood_b_s{seed}.json",
             f"authored_s{seed}.json", f"summary_s{seed}.json"):
    api.upload_file(
        path_or_fileobj=f"/workspace/{name}",
        path_in_repo=name,
        repo_id=results_repo,
        commit_message=name,
    )
print("uploaded", adapter_repo, results_repo, flush=True)
PY

echo "DONE seed $SEED"
