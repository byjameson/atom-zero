#!/usr/bin/env bash
# Measure A10 throughput for the 286M/seq-512 model at two batch layouts.
set -e

cd /mnt/workspace/atom-zero
python - <<'PY'
import numpy as np
rng = np.random.default_rng(7)
rng.integers(0, 8192, size=2_000_000, dtype=np.uint16).tofile(
    "/mnt/workspace/tiny.bin")
PY

export PYTHONPATH=/mnt/workspace/atom-zero:/mnt/workspace/atom-zero/src
COMMON="--corpus /mnt/workspace/tiny.bin --dim 1280 --layers 14 --heads 16 \
--ff 5120 --seq 512 --steps 30 --lr 3e-4 --warmup 10 --save-every 1000 \
--val-every 0 --log-every 10 --no-checkpoint"

rm -rf /mnt/workspace/ckpt_b16 /mnt/workspace/ckpt_b32
python research/train_dense_lm.py $COMMON --batch 16 --grad-accum 2 \
  --out /mnt/workspace/ckpt_b16 > /mnt/workspace/speed_b16.log 2>&1
python research/train_dense_lm.py $COMMON --batch 32 --grad-accum 1 \
  --out /mnt/workspace/ckpt_b32 > /mnt/workspace/speed_b32.log 2>&1

echo '---B16'
tail -4 /mnt/workspace/speed_b16.log
echo '---B32'
tail -4 /mnt/workspace/speed_b32.log
