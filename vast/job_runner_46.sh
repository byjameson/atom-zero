#!/usr/bin/env bash
# Vast.ai status/log uploader for one 4.6 seed. Names files by seed so three
# concurrent instances do not overwrite one another, uploads the log, then
# destroys the instance. Mirrors vast/job_runner.sh with per-seed paths.
set -uo pipefail

JOB="${1:?usage: job_runner_46.sh <job-script>}"
: "${SEED:?set SEED}"
: "${HF_TOKEN:?set HF_TOKEN}"
: "${VAST_API_KEY:?set VAST_API_KEY}"
INSTANCE_ID="${VAST_INSTANCE_ID:-${CONTAINER_ID:-}}"
: "${INSTANCE_ID:?set VAST_INSTANCE_ID or CONTAINER_ID}"
export HF_TOKEN HF_HUB_DISABLE_XET=1

STATUS_REPO="${STATUS_REPO:-byjameson/atom-zero-46-results}"
LOG="/workspace/job_s${SEED}.log"
STATUS="/workspace/job_status_s${SEED}.json"
START="$(date -u +%s)"

echo "job_runner_46: start $JOB seed $SEED on $INSTANCE_ID"
set +e
bash "$JOB" 2>&1 | tee "$LOG"
RC=${PIPESTATUS[0]}
set -e
END="$(date -u +%s)"

python - "$JOB" "$RC" "$START" "$END" "$INSTANCE_ID" "$SEED" <<'PY'
import json
import sys

job, rc, start, end, instance, seed = sys.argv[1:]
payload = {
    "job": job,
    "seed": seed,
    "returncode": int(rc),
    "started_epoch": int(start),
    "finished_epoch": int(end),
    "duration_s": int(end) - int(start),
    "instance_id": instance,
    "provider": "vast",
    "status": "ok" if int(rc) == 0 else "failed",
}
with open(f"/workspace/job_status_s{seed}.json", "w", encoding="utf-8") as fh:
    json.dump(payload, fh, indent=2)
print(json.dumps(payload))
PY

for attempt in 1 2 3; do
  echo "job_runner_46: upload attempt $attempt"
  if timeout 600 python nebius/upload_status.py "$STATUS" "$LOG" "$STATUS_REPO"; then
    break
  fi
  sleep 30
done

if ! command -v vastai >/dev/null 2>&1; then
  python -m pip install -q vastai || true
fi
vastai set api-key "$VAST_API_KEY" >/dev/null 2>&1 || true
vastai destroy instance "$INSTANCE_ID" -y --api-key "$VAST_API_KEY" || true

echo "job_runner_46: delete requested; stopping"
shutdown -h now || true
