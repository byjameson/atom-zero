#!/bin/bash
set -euo pipefail
cd /workspace/atomzero
export PYTHONPATH="$PWD:$PWD/src"
export HF_HOME=/workspace/hf_cache
export PYTHONIOENCODING=utf-8
mkdir -p out/teacher_benign_7b_v1

# Wait for the async snapshot download to finish (max 30 min).
for _ in $(seq 1 180); do
  if ! pgrep -f '[s]napshot_download' >/dev/null 2>&1; then
    break
  fi
  sleep 10
done

if ! ls /workspace/hf_cache/hub/models--Qwen--Qwen2.5-7B-Instruct/snapshots/*/model.safetensors.index.json >/dev/null 2>&1; then
  echo "FAILED: model snapshot incomplete" > /workspace/teacher.failed
  exit 1
fi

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
  --force > out/teacher_run.log 2>&1

echo DONE > /workspace/teacher.done
