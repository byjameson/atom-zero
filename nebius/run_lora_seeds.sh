#!/usr/bin/env bash
# Seed-13 full gate + seeds 17/23 for the 1.5B code LoRA (2-of-3 rule).
set -euo pipefail
cd /workspace/atom-zero
set -a
. /workspace/hf.env
set +a
source /workspace/venv/bin/activate
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src
git pull -q --ff-only || true

echo "=== seed 13 full eval ==="
python research/controller_eval.py \
  --policy pipeline \
  --base /workspace/code_15b_merged \
  --adapter "" \
  --max-new 512 \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 \
  --out /workspace/two_model_eval_15b_lora_s13_full.json

for SEED in 17 23; do
  echo "=== seed $SEED ==="
  python research/train_sft_lora.py \
    --base byjameson/atom-zero-1.5b \
    --data data/code_sft_15b/train.jsonl \
    --out /workspace/code_lora_s$SEED \
    --steps 600 --seq 512 --batch 1 --grad-accum 8 --lr 1e-4 \
    --seed $SEED \
    --merge-out /workspace/code_15b_merged_s$SEED
  python research/controller_eval.py \
    --policy pipeline \
    --base /workspace/code_15b_merged_s$SEED \
    --adapter "" \
    --max-new 512 \
    --fresh-root examples/agent_loop_fresh \
    --mbpp-count 30 \
    --out /workspace/two_model_eval_15b_lora_s$SEED.json
done

python - <<'PY'
import glob
import os
from huggingface_hub import HfApi
api = HfApi(token=os.environ["HF_TOKEN"])
repo = "byjameson/atom-zero-6b-v6-ms-vast"
for path in sorted(glob.glob("/workspace/two_model_eval_15b_lora_s*.json")):
    api.upload_file(path_or_fileobj=path, path_in_repo=os.path.basename(path),
                    repo_id=repo, repo_type="model",
                    commit_message=f"1.5B code LoRA seed eval {os.path.basename(path)}")
    print("uploaded", path, flush=True)
PY
touch /workspace/LORA_SEEDS_DONE
