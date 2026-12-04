#!/usr/bin/env bash
# Download the public v6 corpus on the ModelScope DSW instance.
# The primary Xet path stalled at 256MB on 2026-12-04; use the China
# mirror with the legacy LFS downloader first.
set -e

cd /mnt/workspace
export HF_HOME=/mnt/workspace/hf
export HF_ENDPOINT=https://hf-mirror.com
export HF_HUB_DISABLE_XET=1

# Keep any partial file so an interrupted legacy LFS download resumes.
hf download byjameson/atom-zero-corpus-v6 tokens.bin \
  --repo-type dataset --local-dir /mnt/workspace/corpus_v6_mirror
ls -lh /mnt/workspace/corpus_v6_mirror/tokens.bin
