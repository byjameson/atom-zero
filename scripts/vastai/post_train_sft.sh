#!/bin/bash
set -euo pipefail
while pgrep -f train_dense_lm >/dev/null; do
  sleep 30
done
sleep 5
cd /workspace/atomzero
bash scripts/vastai/vast_run_150m_sft.sh > /workspace/train150_sft.log 2>&1
echo SFT_DONE
tail -n 5 /workspace/train150_sft.log
