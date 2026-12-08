#!/usr/bin/env bash
# Vast.ai counterpart of nebius/job_runner.sh: run, upload, verify, destroy.
#
# Usage:
#   HF_TOKEN=... VAST_INSTANCE_ID=... VAST_API_KEY=... \
#     bash vast/job_runner.sh /workspace/job.sh
#
# Requires the vastai CLI on the instance (pip install vastai) and an API key
# with destroy permission. The container id is also accepted via CONTAINER_ID.
set -uo pipefail

JOB="${1:?usage: job_runner.sh <job-script>}"
INSTANCE_ID="${VAST_INSTANCE_ID:-${CONTAINER_ID:-}}"
: "${INSTANCE_ID:?set VAST_INSTANCE_ID or CONTAINER_ID}"
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1

STATUS_REPO="${STATUS_REPO:-byjameson/atom-zero-6b-v6-ms-vast}"
LOG=/workspace/job.log
STATUS=/workspace/job_status.json
START="$(date -u +%s)"

echo "job_runner(vast): start $JOB on $INSTANCE_ID"
set +e
bash "$JOB" 2>&1 | tee "$LOG"
RC=${PIPESTATUS[0]}
set -e
END="$(date -u +%s)"

python - "$JOB" "$RC" "$START" "$END" "$INSTANCE_ID" <<'PY'
import json
import sys

job, rc, start, end, instance = sys.argv[1:]
payload = {
    "job": job,
    "returncode": int(rc),
    "started_epoch": int(start),
    "finished_epoch": int(end),
    "duration_s": int(end) - int(start),
    "instance_id": instance,
    "provider": "vast",
    "status": "ok" if int(rc) == 0 else "failed",
}
with open("/workspace/job_status.json", "w", encoding="utf-8") as fh:
    json.dump(payload, fh, indent=2)
print(json.dumps(payload))
PY

UPLOAD_OK=0
for attempt in 1 2 3; do
  echo "job_runner(vast): upload attempt $attempt"
  if timeout 600 python nebius/upload_status.py "$STATUS" "$LOG" "$STATUS_REPO"; then
    UPLOAD_OK=1
    break
  fi
  sleep 30
done
echo "job_runner(vast): upload_ok=$UPLOAD_OK"

if [ -z "${VAST_API_KEY:-}" ]; then
  VAST_API_KEY="$(tr '\0' '\n' < /proc/1/environ 2>/dev/null | sed -n 's/^VAST_API_KEY=//p' | head -1)"
fi
if [ -n "${VAST_API_KEY:-}" ]; then
  if ! command -v vastai >/dev/null 2>&1; then
    python -m pip install -q vastai || true
  fi
  vastai set api-key "$VAST_API_KEY" >/dev/null 2>&1 || true
fi
vastai destroy instance "$INSTANCE_ID" -y --api-key "${VAST_API_KEY:-}" || true

# If destroy failed, stop the container so the external reaper sees it idle.
echo "job_runner(vast): delete requested; stopping"
shutdown -h now || true
