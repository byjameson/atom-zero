#!/usr/bin/env bash
# Snapshot the latest ModelScope checkpoint and upload it to a CLEAN HF repo.
# The shared status repo had stale same-size parts, so join_parts failed.
set -e

if [ -z "${HF_TOKEN:-}" ] && [ -f /mnt/workspace/.hf_token ]; then
  export HF_TOKEN="$(cat /mnt/workspace/.hf_token)"
fi
cd /mnt/workspace/atom-zero

# The uploader reuses same-size parts, so a stale parts directory from an
# earlier snapshot would silently corrupt the join again. Start clean.
rm -rf /tmp/ckpt_clean.pt /tmp/ms_parts_clean
REPO="${REPO:-byjameson/atom-zero-6b-v6-ms-clean}"

cp -f /mnt/workspace/ckpt/model.pt /tmp/ckpt_clean.pt
python scripts/split_upload_6b_checkpoint.py \
  --checkpoint /tmp/ckpt_clean.pt \
  --repo "$REPO" \
  --parts-dir /tmp/ms_parts_clean \
  --train-log /mnt/workspace/ckpt/train_log.jsonl \
  > "/mnt/workspace/ms_upload_clean_${REPO##*/}.log" 2>&1
rm -f /tmp/ckpt_clean.pt
