#!/usr/bin/env bash
# Resume the A10 6B run from a sharded HF checkpoint, e.g. the output of the
# Modal A100 block.  Set REPO=byjameson/atom-zero-6b-v6-modal-<step>.
set -e

REPO="${REPO:-}"
if [ -z "$REPO" ]; then
  echo "REPO is required (e.g. REPO=byjameson/atom-zero-6b-v6-modal-110000)" >&2
  exit 1
fi
if [ -z "${HF_TOKEN:-}" ] && [ -f /mnt/workspace/.hf_token ]; then
  export HF_TOKEN="$(cat /mnt/workspace/.hf_token)"
fi

cd /mnt/workspace/atom-zero
GIT_TERMINAL_PROMPT=0 git pull --rebase || true

echo "joining $REPO -> /mnt/workspace/ckpt/model.pt"
python scripts/join_parts.py \
  --repo "$REPO" \
  --out /mnt/workspace/ckpt/model.pt \
  --token "$HF_TOKEN"

python - <<'PY'
import json
import torch
payload = torch.load("/mnt/workspace/ckpt/model.pt", map_location="cpu",
                     weights_only=False)
print(json.dumps({"step": payload.get("step"),
                  "seen": payload.get("seen"),
                  "total_steps": payload.get("total_steps")}))
PY

bash colab/ms_restart_6b.sh
