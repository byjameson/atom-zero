# Job specs and verification receipts

`src/atomzero/jobs.py` is the second slice of the decentralized compute plan.
It defines what a job is, what a provider returns, and how anyone can check it.

## JobSpec

```python
JobSpec(
    job_id="eval-1",
    command=[sys.executable, "research/controller_eval.py", "..."],
    image="python:3.11",
    inputs={"train.jsonl": "<sha256>"},
    outputs=["pipeline_ood_b.json"],
    timeout_s=3600,
    redundancy=2,
)
```

- `command` is a list (no shell interpolation),
- inputs and outputs are content-addressed,
- `redundancy` is a policy hint, not an executor feature yet,
- `digest()` is a canonical SHA-256 of the spec.

## JobReceipt

A provider returns:

```json
{
  "job_id": "eval-1",
  "spec_digest": "<64 hex>",
  "provider": "provider-x",
  "status": "ok",
  "returncode": 0,
  "outputs": {"pipeline_ood_b.json": "<64 hex>"},
  "started_at": "...",
  "finished_at": "...",
  "signature": ""
}
```

`verify_receipt(spec, receipt, files)` checks:

1. spec and receipt schema,
2. `job_id`,
3. `spec_digest`,
4. `status == ok`,
5. every expected output exists and its hash matches.

## Local runner

`run_job(spec, workdir, provider="local")` executes the command, hashes the
outputs and returns a receipt. It is a reference implementation for tests and
local jobs, not a GPU scheduler.

## Tests

`tests/test_jobs.py` — 7 tests: validation, digest, run + verify, tampered
output, missing output, spec mismatch, failed command.

## Limits

- `signature` is a placeholder; provider identity and key management are a
  later slice.
- No redundant execution or challenge sampling yet; the receipt only describes
  one run.
- No payments, scheduling or container isolation; those belong to the compute
  market layer.
