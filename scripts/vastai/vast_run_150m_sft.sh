#!/bin/bash
set -euo pipefail
cd /workspace/atomzero
export PYTHONPATH=/workspace/atomzero/src
python research/finetune_copy_control.py \
  --base checkpoints/atom-zero-150m-v3 \
  --train data/scratch_sft_v1/train.jsonl \
  --eval data/scratch_sft_v1/eval_small.jsonl \
  --out checkpoints/atom-zero-150m-sft-v1 \
  --steps 3000 --lr 1e-4 --batch-size 8 --max-seq 256 \
  --content-weight 2.0 \
  --result research/results/sft150_full.json \
  --comparison research/results/sft150_compare.json
