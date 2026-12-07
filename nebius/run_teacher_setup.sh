#!/usr/bin/env bash
# Fresh Nebius H100 setup + verifier-filterable teacher generation.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
: "${TEACHER:=Qwen/Qwen2.5-Coder-1.5B-Instruct}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

sudo apt-get update -qq
sudo apt-get install -y -qq git python3-venv python3-pip

mkdir -p /workspace
cd /workspace
rm -rf atom-zero venv
python3 -m venv venv
# shellcheck disable=SC1091
source venv/bin/activate
pip install -q --upgrade pip
pip install -q "torch==2.7.0" --index-url https://download.pytorch.org/whl/cu128
pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.23" "numpy<2" pytest

git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

python research/teacher_generate.py \
  --model "$TEACHER" \
  --data data/mbpp_code_sft/train.jsonl \
  --samples 4 --max-new 512 \
  --out /workspace/teacher_samples.json

touch /workspace/TEACHER_DONE
