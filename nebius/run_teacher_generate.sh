#!/usr/bin/env bash
# Generate verifier-filterable teacher samples on the Nebius H100.
# Default teacher is the 7B code model; override with TEACHER=...
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
: "${TEACHER:=Qwen/Qwen2.5-Coder-7B-Instruct}"
: "${SAMPLES:=4}"
: "${MAX_NEW:=512}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

cd /workspace/atom-zero
source /workspace/venv/bin/activate
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

python research/teacher_generate.py \
  --model "$TEACHER" \
  --data data/mbpp_code_sft/train.jsonl \
  --samples "$SAMPLES" --max-new "$MAX_NEW" \
  --out /workspace/teacher_samples.json
touch /workspace/TEACHER_DONE
