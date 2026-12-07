#!/usr/bin/env bash
# Deterministic pipeline eval: Qwen writes the patch, scripted tools apply/test.
set -euo pipefail
cd /workspace/atom-zero
set -a
. /workspace/hf.env
set +a
source /workspace/venv/bin/activate
pip install -q pytest
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

python research/controller_eval.py \
  --policy pipeline \
  --base Qwen/Qwen2.5-Coder-1.5B-Instruct \
  --adapter "" \
  --max-new 512 \
  --fresh-root examples/agent_loop_fresh \
  --mbpp-count 30 \
  --out /workspace/two_model_eval_qwen_pipeline_512.json

python /workspace/upload_eval.py /workspace/two_model_eval_qwen_pipeline_512.json
touch /workspace/PIPELINE_DONE
