#!/usr/bin/env bash
# Vast.ai authored-only job for the three 4.6 adapters.
#
# The first 4.6 run passed `--split holdout`, but the 24 authored code tasks
# have no split field, so the evaluator returned 0/0. This job reruns the
# authored holdout without the split filter and uploads each result.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

cd /workspace/atom-zero
python -m pip install -q --upgrade pip
python -m pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.13" "numpy<2" pytest
python -m pip uninstall -y torchvision >/dev/null 2>&1 || true

for SEED in 13 23 17; do
  ADAPTER="/workspace/adapter_s${SEED}"
  echo "=== seed $SEED adapter ==="
  READY=0
  for attempt in $(seq 1 40); do
    if python - "$SEED" "$ADAPTER" <<'PY'
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

seed, dest = sys.argv[1], sys.argv[2]
path = Path(snapshot_download(
    repo_id=f"byjameson/atom-zero-1.5b-code-lora-v3-s{seed}",
    local_dir=dest))
ok = ((path / "adapter_config.json").is_file()
      and any(path.glob("adapter_model.*")))
print("adapter ready", ok, flush=True)
raise SystemExit(0 if ok else 1)
PY
    then READY=1; break; fi
    echo "waiting for seed $SEED adapter ($attempt/40)"
    sleep 30
  done
  test "$READY" = "1"

  python research/eval_authored_code.py \
    --family code \
    --base byjameson/atom-zero-1.5b \
    --adapter "$ADAPTER" --max-new 512 \
    --out "/workspace/authored_s${SEED}.json"

  python - "$SEED" <<'PY'
import os
import sys

from huggingface_hub import HfApi

seed = sys.argv[1]
api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj=f"/workspace/authored_s{seed}.json",
    path_in_repo=f"authored_s{seed}.json",
    repo_id="byjameson/atom-zero-46-results",
    commit_message=f"authored seed {seed} (no split filter)",
)
print("uploaded authored", seed, flush=True)
PY
done
echo "DONE authored-all"
