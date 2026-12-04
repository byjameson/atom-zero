#!/usr/bin/env bash
# Idempotent restart for the ModelScope A10 6B run.
# Use after the 10h workspace cap or a disconnect.
set -e

if [ -z "${HF_TOKEN:-}" ] && [ -f /mnt/workspace/.hf_token ]; then
  export HF_TOKEN="$(cat /mnt/workspace/.hf_token)"
fi

cd /mnt/workspace/atom-zero
GIT_TERMINAL_PROMPT=0 git pull --rebase || true

if [ ! -f /tmp/corpus_v6/tokens.bin ]; then
  mkdir -p /tmp/corpus_v6
  dd if=/mnt/workspace/corpus_v6_mirror/tokens.bin \
     of=/tmp/corpus_v6/tokens.bin bs=64M status=progress
fi

if pgrep -f '[r]esearch/train_dense_lm.py' >/dev/null; then
  echo "training already running"
else
  nohup bash colab/ms_train_6b.sh > /mnt/workspace/train_6b.nohup 2>&1 &
  echo "training pid=$!"
fi

if pgrep -f '[m]s_status_upload.sh' >/dev/null; then
  echo "status heartbeat already running"
else
  nohup bash colab/ms_status_upload.sh > /mnt/workspace/ms_status.nohup 2>&1 &
  echo "status heartbeat pid=$!"
fi
