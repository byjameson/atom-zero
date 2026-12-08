# Instance lifecycle: upload, verify, delete

Paid GPU instances must not outlive their job by more than the upload window.
The old pattern (train -> `touch DONE` -> wait for a human to notice) is
retired. Every job now follows this contract.

## Rules

1. **Create with a service account.** Nebius instances are created with
   `--service-account-id`. The Nebius CLI is preinstalled on the VM and
   authenticated as that service account, so the VM can delete itself.
2. **Run the job through the runner.**
   - Nebius: `HF_TOKEN=... NEBIUS_INSTANCE_ID=... bash nebius/job_runner.sh /workspace/job.sh`
   - Vast: `HF_TOKEN=... VAST_INSTANCE_ID=... bash vast/job_runner.sh /workspace/job.sh`
3. **Upload before delete.** The runner captures the log and a status JSON,
   uploads both to the HF status repo, and verifies the remote sizes. Upload
   has a 600 s timeout and three attempts.
4. **Delete even on failure.** A failed job or failed upload still deletes the
   instance. The GPU bill is the one thing that cannot be recovered; artifacts
   can be regenerated.
5. **No `DONE` marker without a delete.** A marker file may signal progress to
   a human, but it is not the cleanup mechanism.
6. **External reaper.** `scripts/reap_instances.py` lists Nebius and Vast
   instances and deletes `atom-zero*` instances older than 6 hours (dry-run by
   default; `--apply` to delete). Run it from a 10-minute watcher on the
   workstation as a second layer.
7. **AWS:** the GPU quota request is still pending; no AWS instance has been
   launched. When it is, the same contract applies (user data script uploads,
   verifies, then `shutdown -h now` with an instance-initiated stop, plus the
   reaper).

## Current state (2026-12-08)

```text
Nebius instances   0
Vast instances     0
AWS instances      none launched (GPU quota pending)
```

The last paid Nebius instance (`computeinstance-e00q4a4jhvcj89tx3n`) was
deleted after the seed-13/17/23 evals were uploaded to HF.

## Why this matters

The 1.5B seed run finished at 10:10 UTC but the instance stayed up until the
manual check at ~11:30 UTC. That is roughly 80 minutes of L40S billing for a
finished job. The runner and the reaper exist to make that impossible.

## Verification

```text
python scripts/reap_instances.py
  INSTANCES 0
```

The self-delete path is exercised on the next paid run: the job log ends with
`job_runner: upload_ok=1` and the instance disappears from the provider list
without a manual command.
