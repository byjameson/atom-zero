#!/usr/bin/env bash
# Reconstruct a 27,351-step checkpoint from the 27,200 HF snapshot.
# The Modal 27,351 weights/optimizer are gone; this is a documented
# reconstruction from commit 27ea5af15 (sha d48a2da6...), not bit-identical.
# Run inside a Vast 24GB instance with HF_TOKEN set.
set -e

: "${HF_TOKEN:?set HF_TOKEN}"

export HF_TOKEN
export HF_HUB_DISABLE_XET=1

cd /workspace
rm -rf atom-zero rkpt rcorpus rparts
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero

pip install -q -U huggingface_hub numpy

python scripts/join_parts.py \
  --repo byjameson/atom-zero-6b-v6-ms-clean \
  --revision 27ea5af15 \
  --out /workspace/rkpt/model.pt

python -c "from huggingface_hub import hf_hub_download; hf_hub_download('byjameson/atom-zero-corpus-v6','tokens.bin',repo_type='dataset',local_dir='/workspace/rcorpus')"

export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src
python research/train_dense_lm.py \
  --corpus /workspace/rcorpus/tokens.bin \
  --out /workspace/rkpt \
  --dim 1280 --layers 14 --heads 16 --ff 5120 --seq 512 \
  --batch 32 --grad-accum 2 \
  --steps 27351 --total-steps 190600 \
  --lr 3e-4 --warmup 300 \
  --save-every 50 --val-every 1000 --log-every 10 \
  --causal-sdpa --no-checkpoint --resume

python scripts/split_upload_6b_checkpoint.py \
  --checkpoint /workspace/rkpt/model.pt \
  --repo byjameson/atom-zero-6b-v6-ms-27351-reconstructed \
  --parts-dir /workspace/rparts \
  --train-log /workspace/rkpt/train_log.jsonl
