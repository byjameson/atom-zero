# ModelScope A10 — 6B continuation

Status 2026-12-04 16:10 UTC. The ModelScope free GPU is an **NVIDIA A10
24 GB** (8 vCPU, 32 GB RAM) on PAI-DSW. Quota is **36 h**, but a single
workspace run is capped at **10 h**; `/mnt/workspace` is persistent and
`/tmp` is cleared when the instance stops.

## Current run

- Corpus: `/mnt/workspace/corpus_v6_mirror/tokens.bin`, exactly
  **12,000,007,500 bytes** (6B uint16 tokens).
- Local copy: `/tmp/corpus_v6/tokens.bin` (12 GB). Reading the corpus from
  the NAS volume capped training at **~12.3k tok/s**; the local disk copy
  (87 MB/s) restores **~19.3k tok/s**.
- Checkpoint: C, 3,439,755,922 bytes, sha256
  `8096b8cb6dfbfae5ee4c7d9ea84b2882fa137613f2ce7be7735537c0a4e78ea2`,
  resumed at step **12,600** / 183,105.
- Config: `--batch 32 --grad-accum 1 --no-checkpoint`, local corpus.
- At 20:18 UTC the training was resumed at step 24,000 after the dense eval;
  the HF heartbeat was step **24,601**, tokens **609,501,184**, loss
  **2.5786**, steady **~19.3k tok/s**. The local API reader
  `python scripts/ms_status.py` prints this without opening the browser.
- 36 h at 19.3k tok/s is ~2.5B tokens; with C's 0.42B this run can reach
  roughly **2.9B of 6B**. The rest needs another quota window, a second
  instance, or Kaggle.

### Concurrent eval attempt (2026-12-04 18:00)

`colab/ms_eval_6b.sh` was started on the A10 while training continued. It
loaded the 1.5B tool policy and the dense checkpoint, but the two processes
used **22,664 of 24,576 MiB**, leaving **51 MiB** free. It was stopped
before the step-21,000 validation could OOM the trainer. Partial result:
`fresh balanced_brackets false`, `dedupe_preserve false`,
`matrix_transpose false`; the raw base is not a code model. A full eval was
then run with the GPU to itself on the step-24,000 checkpoint and the
training resumed.

### Full dense eval (2026-12-04 20:00)

The full two-model controller evaluation ran on the step-24,000 checkpoint
(600.5M tokens):

- fresh **0/6**, MBPP **0/30**
- valid 6/6 and 30/30; clean 5/6 and 28/30; patch 6/6 and 30/30
- tool gate: **pass**
- JSON: `byjameson/atom-zero-6b-v6-ms/two_model_eval_6b.json`

The raw base at ~10% of the 6B schedule is not a code model; this is a
baseline, not a capability claim.

The A10 image has NumPy 1.26, while the latest `datasets`/`pyarrow` need
NumPy 2. `colab/ms_eval_6b.sh` pins `datasets==2.19.2` and
`pyarrow==16.1.0`; loading the MBPP test split was verified on the instance
and returned **500 rows**.

## Scripts

- `colab/ms_train_6b.sh` — resume training (local corpus, b32/a1).
- `colab/ms_restart_6b.sh` — idempotent restart: copies the corpus to
  `/tmp` if missing, starts training and the status heartbeat.
- `colab/ms_status_upload.sh` — uploads only `train_log.jsonl` to HF every
  5 minutes (the lightweight status API).
- `colab/ms_upload_checkpoint.sh` - snapshot, split into 13 parts, and
  upload the checkpoint to HF.
- `colab/colab_sft_6b.sh` - 100-step SFT pilot on the 6B status
  checkpoint + 814-task corpus and fresh-six eval; uploads
  `sft_pilot/*.json` to HF. Needs a GPU-visible Colab T4 or the A10 after
  the cap.
- `scripts/ms_status.py` - reads the latest HF heartbeat and prints
  step/loss/tokens/tok_s/checkpoint manifest without browser screenshots.

## HF checkpoint and status repo

- `byjameson/atom-zero-6b-v6-ms` (private): 13 parts, `manifest.json`,
  `join_parts.py`, `train_log.jsonl`.
- Latest backed-up checkpoint: step **~23,400**, 3,439,752,147 bytes,
  sha256 `6d8a8dcf6641c8e78f552938bd8f0fb5ba7c93182739ab7b379dbb2f34eb81bf`.
- Restore on another GPU:
  `python scripts/join_parts.py --repo byjameson/atom-zero-6b-v6-ms
  --out ckpt/model.pt --token "$HF_TOKEN"`.

## Restart after the 10 h cap

The workspace session duration was 06:18 at 16:00 UTC, so the current
process will stop before the 36 h quota is exhausted. After restarting
the instance:

```bash
cd /mnt/workspace/atom-zero
git pull
bash colab/ms_restart_6b.sh
```

`/mnt/workspace/.hf_token` (mode 600) supplies `HF_TOKEN` for the
heartbeat and uploads. The corpus in `/tmp` is re-copied automatically
from the persistent NAS copy.

A one-off automation `aut_241cab67d001QewmUDI39WU7Sy` is scheduled for
2026-12-04 22:40 Europe/Istanbul. It reads `scripts/ms_status.py`, starts
the instance if needed, stops the trainer if it is still running, runs
`colab/ms_eval_6b.sh` with the GPU to itself, uploads the dense controller
JSON to the HF status repo, then runs `colab/ms_restart_6b.sh` and verifies
the resumed log and heartbeat.

## Checks

- Local status: `python scripts/ms_status.py`
- Dense eval: `two_model_eval_6b.json` on HF; fresh 0/6, MBPP 0/30;
  raw-base baseline, not a capability result.
- Kaggle eval v2: queued in the global T4 pool (D was deleted).

No ASI or recursive-self-improvement claim: this is a 300M-parameter
model at roughly 1.4B of its 6B-token schedule (C + this run), still a
base checkpoint, not a released model.
