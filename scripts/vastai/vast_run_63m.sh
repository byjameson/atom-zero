#!/bin/bash
set -euo pipefail
cd /workspace/atomzero
export PYTHONPATH=/workspace/atomzero/src
mkdir -p checkpoints/atom-zero-63m-vast
if [ ! -f checkpoints/atom-zero-63m-vast/model.pt ]; then
  cp checkpoints/atom-zero-63m-v2/init.pt checkpoints/atom-zero-63m-vast/model.pt
fi
python research/train_dense_lm.py \
  --corpus data/scratch_corpus_v2/tokens.bin \
  --out checkpoints/atom-zero-63m-vast \
  --dim 768 --layers 8 --heads 12 --ff 3072 \
  --seq 512 --batch 32 --grad-accum 8 \
  --steps 1526 --lr 6e-4 --warmup 16 \
  --save-every 100 --log-every 20 --val-every 100 \
  --resume
