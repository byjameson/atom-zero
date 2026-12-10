#!/usr/bin/env bash
# Vast onstart for one instruction-rejection v2 seed.
set -euo pipefail
: "${SEED:?set SEED}"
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
JOB_SCRIPT="${JOB_SCRIPT:-vast/run_instruction_rejection_v2_seed.sh}"
bash vast/job_runner_46.sh "$JOB_SCRIPT"
