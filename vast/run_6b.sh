#!/usr/bin/env bash
# Resume the 6B run on a Vast 24GB GPU. Run inside the instance.
# Required env: HF_TOKEN, CKPT_REPO (e.g. byjameson/atom-zero-6b-v6-ms-87000)
set -euo pipefail

: "${HF_TOKEN:?set HF_TOKEN}"
: "${CKPT_REPO:?set CKPT_REPO to the latest -ms-<step> repo}"
: "${TOTAL_STEPS:=190600}"
: "${UPLOAD_EVERY:=10000}"
: "${STATUS_REPO:=byjameson/atom-zero-6b-v6-ms-vast}"

export HF_TOKEN
export HF_HUB_DISABLE_XET=1
export PYTHONPATH=/workspace/atom-zero:/workspace/atom-zero/src

cd /workspace
rm -rf atom-zero ckpt corpus parts
git clone --depth 1 https://github.com/byjameson/atom-zero.git
cd atom-zero

pip install -q -U "huggingface_hub>=0.23" "numpy<2"

python scripts/join_parts.py --repo "$CKPT_REPO" \
  --out /workspace/ckpt/model.pt

python -c "from huggingface_hub import hf_hub_download; hf_hub_download('byjameson/atom-zero-corpus-v6','tokens.bin',repo_type='dataset',local_dir='/workspace/corpus')"

# Live status log for remote monitoring (does not touch the checkpoint).
cat > /workspace/status_upload.py <<'PY'
import os, time
from pathlib import Path
from huggingface_hub import HfApi
api = HfApi(token=os.environ["HF_TOKEN"])
repo = os.environ.get("STATUS_REPO", "byjameson/atom-zero-6b-v6-ms-vast")
api.create_repo(repo_id=repo, repo_type="model", private=True, exist_ok=True)
log = Path("/workspace/ckpt/train_log.jsonl")
while True:
    if log.is_file():
        try:
            api.upload_file(
                path_or_fileobj=str(log),
                path_in_repo="train_log.jsonl",
                repo_id=repo,
                repo_type="model",
                commit_message=f"log {time.strftime('%Y-%m-%d %H:%M:%S')}",
            )
        except Exception as exc:  # noqa: BLE001 - keep running
            print("status upload failed", type(exc).__name__, flush=True)
    time.sleep(1800)
PY
nohup python /workspace/status_upload.py > /workspace/status_upload.log 2>&1 &

# Periodic checkpoint safety upload: a unique repo every UPLOAD_EVERY steps.
cat > /workspace/ckpt_upload.py <<'PY'
import json, os, subprocess, sys, time
from pathlib import Path

repo_root = "/workspace/atom-zero"
log = Path("/workspace/ckpt/train_log.jsonl")
state = Path("/workspace/last_uploaded_step")
upload_every = int(os.environ.get("UPLOAD_EVERY", "10000"))
last = None
if state.is_file():
    try:
        last = int(state.read_text().strip())
    except Exception:
        last = None

while True:
    time.sleep(600)
    if not log.is_file():
        continue
    step = 0
    try:
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines()[-50:]:
            try:
                row = json.loads(line)
            except Exception:
                continue
            if "step" in row and "loss" in row:
                step = int(row["step"])
        if last is None:
            # Do not re-upload the starting checkpoint; wait for the next
            # multiple of upload_every.
            last = (step // upload_every) * upload_every
            state.write_text(str(last))
            continue
        if step < last + upload_every:
            continue
        repo = f"byjameson/atom-zero-6b-v6-ms-vast-{step}"
        print(f"uploading step {step} -> {repo}", flush=True)
        # A fresh parts dir is required: _split() reuses same-size parts.
        subprocess.run(["rm", "-rf", "/workspace/parts"], check=False)
        rc = subprocess.run(
            [sys.executable, "scripts/split_upload_6b_checkpoint.py",
             "--checkpoint", "/workspace/ckpt/model.pt",
             "--repo", repo,
             "--parts-dir", "/workspace/parts",
             "--train-log", str(log)],
            cwd=repo_root,
        ).returncode
        if rc == 0:
            state.write_text(str(step))
            last = step
            print(f"uploaded {repo}", flush=True)
    except Exception as exc:  # noqa: BLE001 - keep running
        print("checkpoint upload failed", type(exc).__name__, exc, flush=True)
PY
nohup python /workspace/ckpt_upload.py > /workspace/ckpt_upload.log 2>&1 &

# Train in the foreground. Do not pass --hf-ckpt-repo: that would upload a
# 3.4GB checkpoint on every 200-step save. The uploader above does it safely.
set +e
python research/train_dense_lm.py \
  --corpus /workspace/corpus/tokens.bin \
  --out /workspace/ckpt \
  --dim 1280 --layers 14 --heads 16 --ff 5120 --seq 512 \
  --batch 32 --grad-accum 2 \
  --steps "$TOTAL_STEPS" --total-steps "$TOTAL_STEPS" \
  --lr 3e-4 --warmup 300 \
  --save-every 200 --val-every 1000 --log-every 50 \
  --causal-sdpa --no-checkpoint --resume \
  2>&1 | tee -a /workspace/train_vast.log
rc=${PIPESTATUS[0]}
set -e

# Final safety upload, regardless of how training exited.
STEP=$(python - <<'PY' 2>/dev/null || true
import torch
d = torch.load('/workspace/ckpt/model.pt', map_location='cpu', weights_only=False)
print(d.get('step'))
PY
)
if ! [[ "${STEP:-}" =~ ^[0-9]+$ ]]; then
  STEP="final"
fi
REPO="byjameson/atom-zero-6b-v6-ms-vast-$STEP"
echo "final checkpoint step $STEP -> $REPO (train rc=$rc)"
rm -rf /workspace/parts
python scripts/split_upload_6b_checkpoint.py \
  --checkpoint /workspace/ckpt/model.pt \
  --repo "$REPO" \
  --parts-dir /workspace/parts \
  --train-log /workspace/ckpt/train_log.jsonl || true

# Leave a short window for inspection, then stop the GPU billing. The local
# controller destroys the instance after verifying the HF manifest.
echo "training finished rc=$rc; shutting down in 10 minutes"
sleep 600
shutdown -h now || true
