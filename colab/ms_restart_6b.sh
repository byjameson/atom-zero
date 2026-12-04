#!/usr/bin/env bash
# Idempotent restart for the ModelScope A10 6B run.
# Use after the 10h workspace cap or a disconnect.
set -e

# One restart at a time; two concurrent restarts once raced and started the
# trainer on a half-copied corpus.
exec 9>/tmp/ms_restart.lock
flock -n 9 || { echo "restart already running"; exit 0; }

if [ -z "${HF_TOKEN:-}" ] && [ -f /mnt/workspace/.hf_token ]; then
  export HF_TOKEN="$(cat /mnt/workspace/.hf_token)"
fi

cd /mnt/workspace/atom-zero
GIT_TERMINAL_PROMPT=0 git pull --rebase || true

CORPUS=/tmp/corpus_v6/tokens.bin
CORPUS_BYTES=120000007500
if [ ! -f "$CORPUS" ] || [ "$(stat -c %s "$CORPUS")" != "$CORPUS_BYTES" ]; then
  rm -f "$CORPUS"
  mkdir -p /tmp/corpus_v6
  dd if=/mnt/workspace/corpus_v6_mirror/tokens.bin \
     of="$CORPUS" bs=64M status=progress
fi
if [ "$(stat -c %s "$CORPUS")" != "$CORPUS_BYTES" ]; then
  echo "corpus incomplete: $(stat -c %s "$CORPUS") != $CORPUS_BYTES" >&2
  exit 1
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
