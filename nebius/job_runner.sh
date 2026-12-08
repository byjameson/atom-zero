#!/usr/bin/env bash
# Run one job on a Nebius instance, upload its status, then delete the instance.
#
# Contract:
#   - the VM was created with --service-account-id, so `nebius` CLI is
#     preinstalled and authenticated;
#   - NEBIUS_INSTANCE_ID is exported by the launcher;
#   - HF_TOKEN is present for artifact upload.
#
# Usage:
#   HF_TOKEN=... NEBIUS_INSTANCE_ID=... bash nebius/job_runner.sh /workspace/job.sh
#
# The job script must write its artifacts under /workspace. The runner captures
# stdout/stderr, uploads status.json + job.log, verifies the remote sizes, and
# deletes the instance even when the job or upload fails. Billing stops first;
# artifacts can be regenerated, a running GPU cannot be un-billed.
set -uo pipefail

JOB="${1:?usage: job_runner.sh <job-script>}"
: "${NEBIUS_INSTANCE_ID:?set NEBIUS_INSTANCE_ID}"
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1

STATUS_REPO="${STATUS_REPO:-byjameson/atom-zero-6b-v6-ms-vast}"
LOG=/workspace/job.log
STATUS=/workspace/job_status.json
START="$(date -u +%s)"

echo "job_runner: start $JOB on $NEBIUS_INSTANCE_ID"
set +e
bash "$JOB" 2>&1 | tee "$LOG"
RC=${PIPESTATUS[0]}
set -e
END="$(date -u +%s)"

python - "$JOB" "$RC" "$START" "$END" "$NEBIUS_INSTANCE_ID" <<'PY'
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
    "status": "ok" if int(rc) == 0 else "failed",
}
with open("/workspace/job_status.json", "w", encoding="utf-8") as fh:
    json.dump(payload, fh, indent=2)
print(json.dumps(payload))
PY

UPLOAD_OK=0
for attempt in 1 2 3; do
  echo "job_runner: upload attempt $attempt"
  if timeout 600 python nebius/upload_status.py "$STATUS" "$LOG" "$STATUS_REPO"; then
    UPLOAD_OK=1
    break
  fi
  sleep 30
done
echo "job_runner: upload_ok=$UPLOAD_OK"

# Self-delete. Try the CLI first (preinstalled, SA-authenticated), then the SDK.
if command -v nebius >/dev/null 2>&1; then
  nebius compute instance delete --id "$NEBIUS_INSTANCE_ID" --yes \
    || nebius compute instance delete --id "$NEBIUS_INSTANCE_ID" \
    || true
fi
if [ -f /workspace/nebius_self_delete.py ]; then
  python /workspace/nebius_self_delete.py "$NEBIUS_INSTANCE_ID" || true
fi

# If the delete call failed, stop the workload so the external reaper can see a
# dead instance; the reaper deletes it on its next pass.
echo "job_runner: delete requested; stopping"
shutdown -h now || true
