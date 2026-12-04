#!/usr/bin/env bash
# Snapshot the current ModelScope checkpoint and upload it to HF in parts.
set -e

cd /mnt/workspace/atom-zero
cp /mnt/workspace/ckpt/model.pt /tmp/ckpt_snapshot.pt
python scripts/split_upload_6b_checkpoint.py \
  --checkpoint /tmp/ckpt_snapshot.pt \
  --repo byjameson/atom-zero-6b-v6-ms \
  --parts-dir /tmp/ms_parts \
  --train-log /mnt/workspace/ckpt/train_log.jsonl \
  > /mnt/workspace/ms_upload.log 2>&1
rm -f /tmp/ckpt_snapshot.pt
