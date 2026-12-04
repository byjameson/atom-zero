#!/usr/bin/env bash
# Download and verify the private C checkpoint parts on the ModelScope DSW.
set -e

cd /mnt/workspace/atom-zero
mkdir -p /mnt/workspace/ckpt
python scripts/join_parts.py \
  --repo byjameson/atom-zero-6b-v6-ckpt \
  --out /mnt/workspace/ckpt/model.pt \
  --token "$HF_TOKEN"
ls -lh /mnt/workspace/ckpt/model.pt
