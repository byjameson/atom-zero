#!/usr/bin/env bash
# Vast.ai 4.8 repair-mix arm: one arm (r100/r48) x one seed.
# SEED is the job id, e.g. r100-13 or r48-23.
set -euo pipefail
: "${SEED:?set SEED to arm-seed, e.g. r100-13}"
: "${HF_TOKEN:?set HF_TOKEN}"
JOB_ID="$SEED"
ARM="${JOB_ID%%-*}"
SEED_NUM="${JOB_ID##*-}"
case "$ARM" in
  r100|r48) ;;
  *) echo "bad arm: $ARM"; exit 1 ;;
esac
TAG="${ARM}_s${SEED_NUM}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

cd /workspace/atom-zero
python -m pip install -q --upgrade pip
python -m pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.13" "numpy<2" pytest
python -m pip uninstall -y torchvision >/dev/null 2>&1 || true

python - "$ARM" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download

arm = sys.argv[1]
repo = "byjameson/atom-zero-47-repair-mix"
manifest = hf_hub_download(repo, "manifest.json", repo_type="dataset",
                           local_dir="/workspace/data")
meta = json.loads(Path(manifest).read_text(encoding="utf-8"))
path = Path(hf_hub_download(repo, f"{arm}.jsonl", repo_type="dataset",
                            local_dir="/workspace/data"))
actual = hashlib.sha256(path.read_bytes()).hexdigest()
rows = sum(1 for line in path.open(encoding="utf-8") if line.strip())
expected = meta["arms"][arm]["sha256"]
print("data", arm, "rows", rows, "sha256", actual, flush=True)
if rows != 22237 or actual != expected:
    raise SystemExit("data manifest mismatch")
PY

DATA="/workspace/data/${ARM}.jsonl"
OUT="/workspace/lora47_${ARM}_s${SEED_NUM}"
ADAPTER="$OUT/adapter"
python research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data "$DATA" \
  --out "$OUT" \
  --steps 1200 --seq 512 --batch 1 --grad-accum 8 --lr 1e-4 \
  --rank 32 --alpha 64 --seed "$SEED_NUM"

test -f "$ADAPTER/adapter_config.json"
echo "adapter files:"; ls -l "$ADAPTER"

upload_result() {
  local name="$1"
  python - "$TAG" "$name" <<'PY'
import os
import sys

from huggingface_hub import HfApi

tag, name = sys.argv[1], sys.argv[2]
api = HfApi(token=os.environ["HF_TOKEN"])
api.create_repo("byjameson/atom-zero-48-results", private=True,
                exist_ok=True)
api.upload_file(
    path_or_fileobj=f"/workspace/{name}",
    path_in_repo=name,
    repo_id="byjameson/atom-zero-48-results",
    commit_message=name,
)
print("uploaded", name, flush=True)
PY
}

# Preserve the trained adapter before any evaluation can fail.
python - "$ARM" "$SEED_NUM" <<'PY'
import os
import sys

from huggingface_hub import HfApi

arm, seed = sys.argv[1], sys.argv[2]
api = HfApi(token=os.environ["HF_TOKEN"])
repo = f"byjameson/atom-zero-1.5b-code-lora-48-{arm}-s{seed}"
api.create_repo(repo, private=True, exist_ok=True)
api.upload_folder(
    folder_path=f"/workspace/lora47_{arm}_s{seed}/adapter",
    repo_id=repo,
    commit_message=f"4.8 repair-mix {arm} seed {seed} final adapter",
)
results = "byjameson/atom-zero-48-results"
api.create_repo(results, private=True, exist_ok=True)
log_path = f"/workspace/lora47_{arm}_s{seed}/train_log.jsonl"
if os.path.isfile(log_path):
    api.upload_file(
        path_or_fileobj=log_path,
        path_in_repo=f"train_log_{arm}_s{seed}.jsonl",
        repo_id=results,
        commit_message=f"train log {arm} seed {seed}",
    )
print("adapter uploaded before eval", flush=True)
PY

python research/controller_eval.py \
  --policy pipeline \
  --base byjameson/atom-zero-1.5b \
  --adapter "$ADAPTER" --max-new 512 \
  --mbpp-count 30 --mbpp-offset 0 \
  --out "/workspace/ood_a_${TAG}.json"
upload_result "ood_a_${TAG}.json"

python research/controller_eval.py \
  --policy pipeline \
  --base byjameson/atom-zero-1.5b \
  --adapter "$ADAPTER" --max-new 512 \
  --mbpp-count 30 --mbpp-offset 30 --skip-fresh \
  --out "/workspace/ood_b_${TAG}.json"
upload_result "ood_b_${TAG}.json"

python research/eval_authored_code.py \
  --family code \
  --base byjameson/atom-zero-1.5b \
  --adapter "$ADAPTER" --max-new 512 \
  --out "/workspace/authored_${TAG}.json"
upload_result "authored_${TAG}.json"

python - "$ARM" "$SEED_NUM" "$TAG" <<'PY'
import json
import os
import sys

from huggingface_hub import HfApi

arm, seed, tag = sys.argv[1], sys.argv[2], sys.argv[3]
a = json.load(open(f"/workspace/ood_a_{tag}.json", encoding="utf-8"))
b = json.load(open(f"/workspace/ood_b_{tag}.json", encoding="utf-8"))
c = json.load(open(f"/workspace/authored_{tag}.json", encoding="utf-8"))
clean_a = [row for row in a.get("mbpp", [])
           if row.get("name") != "mbpp_30"]
clean_b = [row for row in b.get("mbpp", [])
           if row.get("name") not in ("mbpp_49", "mbpp_67")]
summary = {
    "arm": arm,
    "seed": seed,
    "ood_a_raw_passed": a.get("mbpp_passed"),
    "ood_a_raw_examples": a.get("mbpp_examples"),
    "ood_a_clean_passed": sum(1 for row in clean_a if row.get("success")),
    "ood_a_clean_examples": len(clean_a),
    "ood_b_raw_passed": b.get("mbpp_passed"),
    "ood_b_raw_examples": b.get("mbpp_examples"),
    "ood_b_clean_passed": sum(1 for row in clean_b if row.get("success")),
    "ood_b_clean_examples": len(clean_b),
    "fresh_passed": a.get("fresh_passed"),
    "fresh_examples": a.get("fresh_examples"),
    "tool_gate": a.get("tool_gate"),
    "authored_passed": c.get("passed"),
    "authored_examples": c.get("examples"),
}
print("SUMMARY", json.dumps(summary), flush=True)
with open(f"/workspace/summary_{tag}.json", "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=2)
    fh.write("\n")
api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj=f"/workspace/summary_{tag}.json",
    path_in_repo=f"summary_{tag}.json",
    repo_id="byjameson/atom-zero-48-results",
    commit_message=f"summary {tag}",
)
print("uploaded summary", tag, flush=True)
PY

echo "DONE 4.7 $TAG"
