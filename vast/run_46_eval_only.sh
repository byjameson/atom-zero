#!/usr/bin/env bash
# Vast.ai eval-only job: pull an already trained 4.6 adapter and run the
# pre-registered gate evals. Used when training succeeded but evaluation or
# upload failed on the original instance.
set -euo pipefail
: "${SEED:?set SEED}"
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

cd /workspace/atom-zero
python -m pip install -q --upgrade pip
python -m pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.13" "numpy<2" pytest
python -m pip uninstall -y torchvision >/dev/null 2>&1 || true

python - "$SEED" <<'PY'
import sys
from huggingface_hub import snapshot_download

seed = sys.argv[1]
path = snapshot_download(
    repo_id=f"byjameson/atom-zero-1.5b-code-lora-v3-s{seed}",
    local_dir=f"/workspace/adapter_s{seed}")
print("adapter", path)
PY
ADAPTER="/workspace/adapter_s${SEED}"
test -f "$ADAPTER/adapter_config.json"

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

python - "$SEED" <<'PY'
import json
import os
import sys

from huggingface_hub import HfApi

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
api = HfApi(token=os.environ["HF_TOKEN"])
api.create_repo("byjameson/atom-zero-46-results", private=True, exist_ok=True)
for name in (f"ood_a_s{seed}.json", f"ood_b_s{seed}.json",
             f"authored_s{seed}.json", f"summary_s{seed}.json"):
    api.upload_file(path_or_fileobj=f"/workspace/{name}", path_in_repo=name,
                    repo_id="byjameson/atom-zero-46-results",
                    commit_message=name)
print("uploaded results", flush=True)
PY
echo "DONE eval seed $SEED"
