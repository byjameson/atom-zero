#!/usr/bin/env bash
# Longer 1.5B code LoRA run (2 epochs of the 9.9k corpus) + OOD eval.
set -euo pipefail
cd /workspace/atom-zero
set -a
. /workspace/hf.env
set +a
source /workspace/venv/bin/activate
pip install -q pytest
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

python research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/code_sft_15b/train.jsonl \
  --out /workspace/code_lora_2k \
  --steps 2500 --seq 512 --batch 1 --grad-accum 8 --lr 1e-4 \
  --merge-out /workspace/code_15b_merged_2k

python research/controller_eval.py \
  --policy two \
  --base byjameson/atom-zero-1.5b \
  --tool-adapter /workspace/eval_tools/adapter \
  --code-backend hf \
  --code-base /workspace/code_15b_merged_2k \
  --code-adapter "" \
  --max-new 512 \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 \
  --out /workspace/two_model_eval_15b_lora2k_512.json

python /workspace/upload_eval.py /workspace/two_model_eval_15b_lora2k_512.json
touch /workspace/LORA2K_DONE
