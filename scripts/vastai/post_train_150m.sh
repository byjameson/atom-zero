#!/bin/bash
set -euo pipefail
while pgrep -f train_dense_lm >/dev/null; do
  sleep 30
done
cd /workspace/atomzero
python /workspace/strip_checkpoint.py \
  checkpoints/atom-zero-150m-v3/model.pt \
  checkpoints/atom-zero-150m-v3/model_fp16.pt
stat -c "%n %s" \
  checkpoints/atom-zero-150m-v3/model.pt \
  checkpoints/atom-zero-150m-v3/model_fp16.pt
