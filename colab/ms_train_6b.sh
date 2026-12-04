#!/usr/bin/env bash
# Continue the 6B v6 run on the ModelScope A10 from the verified C checkpoint.
set -e

cd /mnt/workspace/atom-zero
export PYTHONPATH=/mnt/workspace/atom-zero:/mnt/workspace/atom-zero/src

python research/train_dense_lm.py \
  --corpus /tmp/corpus_v6/tokens.bin \
  --out /mnt/workspace/ckpt \
  --dim 1280 --layers 14 --heads 16 --ff 5120 --seq 512 \
  --batch 32 --grad-accum 2 \
  --steps 183105 --total-steps 190600 --lr 3e-4 --warmup 300 \
  --save-every 200 --val-every 1000 --log-every 50 \
  --causal-sdpa --no-checkpoint --resume \
  >> /mnt/workspace/train_6b.log 2>&1
