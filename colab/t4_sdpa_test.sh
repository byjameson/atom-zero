#!/usr/bin/env bash
# Compare the explicit-mask attention with causal SDPA on one Colab T4,
# using the real training script and the 286M/seq-512 config.
set -e

cd /content
rm -rf atom-zero tiny.bin ckpt_mha ckpt_sdpa mha.log sdpa.log
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero
python - <<'PY'
import numpy as np
rng = np.random.default_rng(7)
rng.integers(0, 8192, size=2_000_000, dtype=np.uint16).tofile('/content/tiny.bin')
PY

export PYTHONPATH=/content/atom-zero:/content/atom-zero/src
COMMON="--corpus /content/tiny.bin --dim 1280 --layers 14 --heads 16 --ff 5120 \
--seq 512 --batch 16 --grad-accum 2 --steps 30 --lr 3e-4 --warmup 10 \
--save-every 1000 --val-every 0 --log-every 10 --no-checkpoint"

python research/train_dense_lm.py $COMMON --out /content/ckpt_mha \
  > /content/mha.log 2>&1
python research/train_dense_lm.py $COMMON --causal-sdpa \
  --out /content/ckpt_sdpa > /content/sdpa.log 2>&1

echo '---MHA'
tail -4 /content/mha.log
echo '---SDPA'
tail -4 /content/sdpa.log
