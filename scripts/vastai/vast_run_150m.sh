#!/bin/bash
set -euo pipefail
cd /workspace/atomzero
export PYTHONPATH=/workspace/atomzero/src
python research/train_dense_lm.py \
  --corpus data/scratch_corpus_v3/tokens.bin \
  --out checkpoints/atom-zero-150m-v3 \
  --dim 1024 --layers 11 --heads 16 --ff 4096 \
  --seq 512 --batch 32 --grad-accum 8 \
  --steps 7249 --lr 4e-4 --warmup 32 \
  --save-every 100 --log-every 20 --val-every 100
