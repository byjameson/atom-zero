#!/usr/bin/env bash
# 6B-token v6 pretrain on one OVH A100-40GB.
#
# Run inside the OVH AI Notebook/Training container after mounting a persistent
# volume at $CKPT_DIR (or accept that a notebook-local checkpoint dies with the
# session). The trainer resumes from $CKPT_DIR/model.pt when present.
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/atom-zero}"
CORPUS_DIR="${CORPUS_DIR:-/workspace/corpus_v6}"
CORPUS="${CORPUS:-$CORPUS_DIR/tokens.bin}"
CKPT_DIR="${CKPT_DIR:-/workspace/ckpt}"
HF_CKPT_REPO="${HF_CKPT_REPO:-byjameson/atom-zero-6b-v6-ckpt}"
STEPS="${STEPS:-183105}"
BATCH="${BATCH:-32}"
GRAD_ACCUM="${GRAD_ACCUM:-2}"
SAVE_EVERY="${SAVE_EVERY:-1000}"
VAL_EVERY="${VAL_EVERY:-1000}"
export REPO_DIR CORPUS_DIR CORPUS CKPT_DIR HF_CKPT_REPO

# Accept the HF token as $1 so the OVH command needs no shell quoting.
if [ -n "${1:-}" ]; then
  HF_TOKEN="$1"
fi
export HF_TOKEN
if [ -z "${HF_TOKEN:-}" ]; then
  echo "HF_TOKEN is required for checkpoint sync" >&2
  exit 2
fi
python -c "import huggingface_hub" 2>/dev/null || pip install -q huggingface_hub

mkdir -p "$CORPUS_DIR" "$CKPT_DIR"

if [ ! -d "$REPO_DIR/.git" ]; then
  git clone --depth 1 https://github.com/byjameson/atom-zero.git "$REPO_DIR"
fi
cd "$REPO_DIR"

if [ ! -f "$CORPUS" ]; then
  python - <<'PY'
import os
from huggingface_hub import hf_hub_download
corpus_dir = os.environ.get("CORPUS_DIR", "/workspace/corpus_v6")
hf_hub_download(repo_id="byjameson/atom-zero-corpus-v6", filename="tokens.bin",
                repo_type="dataset", local_dir=corpus_dir)
PY
fi

python -c "import os,sys; p=os.environ.get('CORPUS','/workspace/corpus_v6/tokens.bin'); n=os.path.getsize(p); print('corpus bytes', n); sys.exit(0 if n==12000007500 else 1)"

PYTHONPATH="$REPO_DIR:$REPO_DIR/src" python research/train_dense_lm.py \
  --corpus "$CORPUS" --out "$CKPT_DIR" \
  --dim 1280 --layers 14 --heads 16 --ff 5120 \
  --seq 512 --batch "$BATCH" --grad-accum "$GRAD_ACCUM" \
  --steps "$STEPS" --lr 3e-4 --warmup 300 \
  --save-every "$SAVE_EVERY" --val-every "$VAL_EVERY" --log-every 50 \
  --hf-ckpt-repo "$HF_CKPT_REPO" \
  --no-checkpoint --resume
