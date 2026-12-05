#!/usr/bin/env bash
# Resume the 6B run on a Vast 24GB GPU. Run inside the instance.
# Required env: HF_TOKEN, CKPT_REPO (e.g. byjameson/atom-zero-6b-v6-ms-65000)
set -e

: "${HF_TOKEN:?set HF_TOKEN}"
: "${CKPT_REPO:?set CKPT_REPO to the latest -ms-<step> repo}"

export HF_TOKEN
export HF_HUB_DISABLE_XET=1

cd /workspace
rm -rf atom-zero ckpt corpus
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero

pip install -q -U huggingface_hub numpy

python scripts/join_parts.py --repo "$CKPT_REPO" \
  --out /workspace/ckpt/model.pt

python -c "from huggingface_hub import hf_hub_download; hf_hub_download('byjameson/atom-zero-corpus-v6','tokens.bin',repo_type='dataset',local_dir='/workspace/corpus')"

export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src
python research/train_dense_lm.py \
  --corpus /workspace/corpus/tokens.bin \
  --out /workspace/ckpt \
  --dim 1280 --layers 14 --heads 16 --ff 5120 --seq 512 \
  --batch 32 --grad-accum 2 \
  --steps 190600 --total-steps 190600 \
  --lr 3e-4 --warmup 300 \
  --save-every 200 --val-every 1000 --log-every 50 \
  --causal-sdpa --no-checkpoint --resume \
  --hf-ckpt-repo byjameson/atom-zero-6b-v6-ms-vast \
  2>&1 | tee /workspace/train_vast.log
