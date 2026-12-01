#!/bin/bash
set -euo pipefail
cd /workspace/atomzero
export PYTHONPATH="$PWD:$PWD/src"
export HF_HOME=/workspace/hf_cache
export PYTHONIOENCODING=utf-8
python3 research/build_teacher_benign_chat.py \
  --model Qwen/Qwen2.5-7B-Instruct \
  --device cuda \
  --prompts-file data/teacher_benign_7b_v1/prompts_260.jsonl \
  --rows 260 \
  --batch-size 4 \
  --max-new-tokens 96 \
  --seed 41 \
  --out out/teacher_benign_7b_v1/train.jsonl \
  --manifest out/teacher_benign_7b_v1/manifest.json \
  --force
