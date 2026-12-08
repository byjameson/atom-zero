#!/usr/bin/env bash
# Vast onstart wrapper: clone the repo and run the v2 seed-17 job through the
# upload-verify-destroy runner.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN

mkdir -p /workspace
cd /workspace
if [ -d /workspace/atom-zero/.git ]; then
  cd /workspace/atom-zero
  git pull -q --ff-only || true
else
  git clone --depth 1 https://github.com/byjameson/atom-zero.git /workspace/atom-zero
  cd /workspace/atom-zero
fi

export VAST_INSTANCE_ID="${VAST_INSTANCE_ID:-${CONTAINER_ID:-}}"
: "${VAST_INSTANCE_ID:?set VAST_INSTANCE_ID or CONTAINER_ID}"
bash vast/job_runner.sh vast/run_v2_s17.sh
