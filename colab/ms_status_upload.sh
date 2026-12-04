#!/usr/bin/env bash
# Lightweight status heartbeat: upload only train_log.jsonl every 5 minutes.
set -e

cd /mnt/workspace/atom-zero
while true; do
  cp /mnt/workspace/ckpt/train_log.jsonl /tmp/train_log_snapshot.jsonl \
    2>/dev/null || true
  python - <<'PY'
import json
import os
from pathlib import Path

from huggingface_hub import HfApi

log = Path("/tmp/train_log_snapshot.jsonl")
rows = []
if log.is_file():
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
if rows:
    api = HfApi(token=os.environ["HF_TOKEN"])
    api.upload_file(
        path_or_fileobj=str(log),
        path_in_repo="train_log.jsonl",
        repo_id="byjameson/atom-zero-6b-v6-ms",
        repo_type="model",
        commit_message=f"status step {rows[-1].get('step')}",
    )
PY
  sleep 300
done
