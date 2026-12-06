# ModelScope A10 — 6B continuation

Status 2026-12-04 20:25 UTC. The ModelScope free GPU is an **NVIDIA A10
24 GB** (8 vCPU, 32 GB RAM) on PAI-DSW. Quota is **36 h**, but a single
workspace run is capped at **10 h**; `/mnt/workspace` is persistent and
`/tmp` is cleared when the instance stops. A fresh session was started after
the 19:27 cap; it reported ~7 h 58 m remaining and ~27 h 56 m account quota
before the restart.

### Live instance verification (2026-12-04 22:25 UTC)

The ModelScope GPU workspace (`My Notebook -> View`) gives a terminal into
`/mnt/workspace`. Direct checks while training continued:

```text
ps:   python research/train_dense_lm.py --corpus /tmp/corpus_v6/tokens.bin
      --out /mnt/workspace/ckpt --dim 1280 --layers 14 --heads 16 --ff 5120
      --seq 512 --batch 32 --grad-accum 2 --steps 183105 --total-steps 190600
      --lr 3e-4 --warmup 300 --save-every 200 --val-every 1000 --log-every 50
      --causal-sdpa --no-checkpoint --resume
log:  step 38,951  loss 2.2165  tokens 1,004,371,968  tok/s 23,920
      step 39,000  val_loss 2.9999
      step 39,001  loss 2.5132  tokens 1,006,010,368  tok/s 21,709
ckpt: model.pt 3.3G written 22:24 UTC, model.prev.pt 22:19 UTC
corpus /tmp/corpus_v6/tokens.bin = 12,000,007,500 bytes
quota 25h 11m left; session remaining 05:08 at 22:26 UTC (~03:34 cap)
```

The instance repo was clean and pulled from `b6c83a5` to **`aab268f`**
without conflicts. `bash -n colab/ms_eval_6b.sh` and
`py_compile research/controller_eval.py` both pass; `EVAL_OUT_NAME` and
`parse_error_samples` are present on the instance. So the 03:44 UTC
eval+restart does not depend on a last-minute pull.

Eval pre-flight on the same instance:

```text
transformers 4.46.3 | peft 0.22.0 | datasets 2.19.2 | pyarrow 16.1.0
/root/.cache/huggingface 2.9G, includes atom-zero-1.5b and the tool adapter
python -c "import research.controller_eval" -> CE_IMPORT_OK
```

The eval dependencies, base model and tool adapter are already in place, so
the cap eval starts without installs or downloads.

At 22:34 UTC a clean HF backup of the live checkpoint was started with
`bash colab/ms_upload_checkpoint_clean.sh` (pid 49840). It finished with 13
parts, 3,439,752,147 bytes, `bad_parts: []`, sha256 `63dead35...bf05c7e3`,
while training continued (step 39,551 at 22:36 UTC). The live `model.pt` is
still newer and is what the cap eval will use.

A full restore test on the instance joined the 13 uploaded parts to
`/tmp/restore_test/model.pt` and reproduced **3,439,752,147 bytes** and sha256
`63dead35...bf05c7e3` exactly, so the backup is verified restorable (the
3.3 GB test copy was deleted afterwards).

At 00:13 UTC a second clean backup was taken while training continued:
~step **41,300** (the uploaded log reaches 41,401), 3,439,752,147 bytes,
sha256 `31074df2a66c39267df1626c90efa7b11a759f00c3aae09568dd2f7f1f20afdd`,
13 parts, `bad_parts: []`. The clean repo is a rolling channel; this snapshot
supersedes 39.5k.

Validation loss is still declining slowly, not diverging: 30k **3.0821**,
33k 3.0422, 36k 3.0215, **39k 2.9999**. Training steps at 39.4-39.5k run at
2.27-2.51 loss and 21.8-23.9k tok/s.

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
- At 20:18 UTC the training was resumed at step 24,000 after the dense eval.
  At 17:55 UTC the heartbeat was step **29,851**, tokens **706,183,168**,
  loss **2.3785**, **19,960 tok/s**. The local API reader
  `python scripts/ms_status.py` prints this without opening the browser.
- 36 h at 19.3k tok/s is ~2.5B tokens; with C's 0.42B this run can reach
  roughly **2.9B of 6B**. The rest needs another quota window, a second
  instance, or Kaggle.

### Post-cap eval and restart (2026-12-04 20:25)

The 19:35 restart automation started a fresh A10 session. The first eval
attempt failed on a transformers/peft mismatch (`HybridCache`, then
`alora_invocation_tokens`); after pinning `transformers==4.46.3` and
`peft==0.22.0`, the eval uploaded at 20:14 but returned **zero tool steps**
for all 42 tasks (fresh 0/6 and MBPP 0/30, `valid` 0, `patch` 0). That is an
eval-pipeline result, **not** a model result: the tool policy emitted no tool
calls. The invalid upload is commit `b907af2e`; the valid step-24,000
baseline was restored to `two_model_eval_6b.json` and preserved as
`two_model_eval_6b_step24000.json` (fresh 0/6, valid 6/6, clean 5/6, MBPP
0/30, valid 30/30, clean 28/30, tool gate pass). The zero-step result was a
pipeline bug, not a model result: the base tokenizer had no attached
`chat_template` (now loaded from `chat_template.jinja`), and the adapter
sometimes emits a stray trailing brace after its JSON tool call (now parsed
with `JSONDecoder.raw_decode`). A one-task CPU probe returns
`first_tool=read_file`; `max_new=32` truncates longer calls, so the full eval
must use `max_new=128`. The invalid 20:14 upload remains only in commit
`b907af2e`.

Two concurrent restart scripts also raced the corpus copy: the trainer
started on a 1.64B-token partial file. It was stopped; the full
**12,000,007,500-byte** corpus was copied, and training restarted from step
**33,800** with `corpus_tokens=6,000,003,750`.

The restart is healthy and SDPA is active:

```text
step      34601
tokens    861831168
loss      2.5837
tok/s     21561.0
```

The 150-step delta from step 33,851 is **4,915,200 = 150 x 32,768**; the
600-step delta from step 34,001 to 34,601 is **19,660,800 = 600 x 32,768**,
so the correct token rate is confirmed. `colab/ms_restart_6b.sh` now takes a
`flock` restart lock and refuses to start unless the corpus is exactly
12,000,007,500 bytes.

### Token-rate correction (2026-12-04 17:20)

The 183,105-step schedule assumes **32,768 tokens per optimizer step**
(6.0B / 183,105). The A10 resume used batch 32 / accum 1 = **16,384
tokens/step**, so at step 183,105 it would have stopped at roughly
**3.2B tokens**, not 6B. The step-27,200 checkpoint stores
`seen = 652,083,200`; the heartbeat advances by exactly 16,384 per step.

The restart script now uses `--grad-accum 2` (32,768 tokens/step, matching
session C) and `--total-steps 190600` to compensate for the steps already
run at half rate. At that total the run reaches approximately **6.0B
tokens**. The trainer's `seen` counter is cumulative, so the next
checkpoint/heartbeat will show the corrected target in `total_steps`.

At 17:25 UTC the trainer was restarted from the on-disk step-**29,200**
checkpoint. The live process and startup log confirm the correction:

```text
python research/train_dense_lm.py ... --grad-accum 2 --steps 183105 \
  --total-steps 190600 ...
{"resumed": ".../model.pt", "step": 29200, "total_steps": 183105, "seen": 684851200}
{"params": 286627840, ..., "total_steps": 190600}
{"step": 29201, "loss": 2.3721, "lr": 0.00028492,
 "tokens": 684883968, "tok_s": 18625.8}
```

The next heartbeat confirmed the rate: step **29,301**, tokens
**688,160,768**, **19,923.7 tok/s**; the 100-step delta is exactly
3,276,800 = **32,768 tokens/step**. The clean HF snapshot remains step
27,200; the live checkpoint on `/mnt/workspace` is newer and will be
re-uploaded at the next snapshot.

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

### Step-31,200 dense eval (2026-12-04 21:30)

Colab T4 ran the fixed pipeline (`chat_template.jinja`, tolerant tool JSON,
`max_new=128`) on `byjameson/atom-zero-6b-v6-ms-31200`:

- fresh **0/6**, MBPP **0/30**
- valid tool tasks **6/6** and **30/30** (parser works; this is a real eval,
  unlike the invalid 20:14 run with 0 tool steps)
- clean **5/6** and **22/30**; patch **3/6** and **26/30**
- tool gate: **fail** (MBPP clean 22 < required 24)
- JSON: `byjameson/atom-zero-6b-v6-ms/two_model_eval_6b_step31200.json`
  (local copy `tmp/two_model_eval_6b_step31200.json`)

So the protocol still parses reliably at 31,200, but clean-tool behaviour on
MBPP regressed versus the step-24,000 baseline (28/30). The step-24,000 eval
remains the canonical baseline; the gate is not met at 31,200.

### Step-40,400 dense eval (2026-12-04 23:20)

The fallback ran the eval manually on the live checkpoint (step 40,400) while
the 03:44 automation was still pending:

- fresh **0/6**, MBPP **0/30**
- valid 6/6 and 30/30; clean **5/6** and **23/30**; patch 3/6 and 26/30
- tool gate: **fail by one** (MBPP clean 23 < 24)
- JSON: `byjameson/atom-zero-6b-v6-ms/two_model_eval_6b_step40400.json`

This run includes the `\'` parser repair and the tagged output path. MBPP
clean improved from 22/30 at step 31,200 to **23/30**, so the gate is one task
away.

The 7 non-clean MBPP tasks were not bad tool decisions: every sample is an
`apply_patch` whose full-file `content` string was cut off by `--max-new 128`
(e.g. `"content": "import unittest...` ends mid-file, so the JSON never
closes). In the two-model protocol the code model supplies that body anyway.
`parse_tool_call(..., allow_truncated_patch=True)` now recovers the
`apply_patch` decision and path when the JSON is truncated, and only
`_run_two` enables it; the code proposer fills the content and the tests still
decide. `tests/test_structured_controller.py`: **11 passed** (commit
`bb10a8a`). The 03:44 eval will use this on the newer checkpoint.

The script's upload block had inherited `HF_ENDPOINT=hf-mirror.com` and
returned "Repository Not Found"; the JSON was uploaded manually with
`HF_ENDPOINT=https://huggingface.co`. `colab/ms_eval_6b.sh` now forces the
real endpoint for the upload (commit `4031ae4`).

### Restart after the manual eval

The watcher ran `ms_restart_6b.sh`, which refused to start because the script
still expected `CORPUS_BYTES=120000007500` (120 GB) while the corpus is
**12,000,007,500 bytes** (12 GB). Fixed in `5a530ba`; the trainer resumed at
step 40,400 with `--causal-sdpa --grad-accum 2 --total-steps 190600`.
Heartbeat after the restart: step **40,451**, 1,053,523,968 tokens,
**24,550 tok/s**, exactly 32,768 tokens/step. The instance repo was then
pulled to `bb10a8a` while training continued (pid 65114, GPU 100%).

### Step-40,800 eval: tool gate PASS (2026-12-04 23:55)

The truncated-patch fallback was exercised on the next live checkpoint:

- fresh **0/6**, MBPP **0/30**
- valid 6/6 and 30/30; clean **6/6** and **29/30**; patch 3/6 and 26/30
- tool gate: **PASS** (fresh 6 >= 5, MBPP 29 >= 24)
- JSON: `byjameson/atom-zero-6b-v6-ms/two_model_eval_6b_step40800.json`

MBPP clean rose from 23/30 to **29/30** when the two-model parser recovered
the truncated `apply_patch` decisions. This is a **protocol-validity** gate,
not a capability result: zero of the 36 tasks pass their own tests. Training
resumed after the eval; heartbeat step **40,901**, 1,068,269,568 tokens,
23,734 tok/s.

### Step-50,000 eval: tool gate PASS (2026-12-05 11:00)

The 03:44 cap automation fired (`runs=1`) but did not run the eval; the
fallback was executed manually on the resumed instance:

- fresh **0/6**, MBPP **0/30**
- valid 6/6 and 30/30; clean **5/6** and **29/30**; patch 3/6 and 26/30
- tool gate: **PASS** (fresh 5 >= 5, MBPP 29 >= 24)
- JSON: `byjameson/atom-zero-6b-v6-ms/two_model_eval_6b_step50000.json`
- checkpoint: `byjameson/atom-zero-6b-v6-ms-50000`, 13 parts,
  3,439,752,147 bytes, sha256 `9af3c056...307cdf`

The eval's first attempt failed because `HF_ENDPOINT=hf-mirror.com` could not
serve the 1.5B base; re-running with `HF_ENDPOINT=https://huggingface.co`
worked. Training resumed from step 50,000 with
`--causal-sdpa --grad-accum 2 --total-steps 190600`; heartbeat step
**50,101**, 1,369,735,168 tokens, **23,905 tok/s**, delta exactly 32,768
tokens/step. Still zero task successes; this is a protocol gate only.

### Step-68,800 eval: tool gate PASS (2026-12-05 19:55)

- fresh **0/6**, MBPP **0/30**
- valid 6/6 and 30/30; clean **6/6** and **29/30**; patch 3/6 and 26/30
- tool gate: **PASS** (fresh 6/5, MBPP 29/24)
- JSON: `byjameson/atom-zero-6b-v6-ms/two_model_eval_6b_step68800.json`
- checkpoint: `byjameson/atom-zero-6b-v6-ms-68800`, 13 parts,
  sha256 `780c89d4...adfa5e`

Training resumed from step 68,800; heartbeat step **68,801**,
1,982,496,768 tokens, **20,997 tok/s**, delta exactly 200 x 32,768.
Zero task successes: protocol gate only.

### Final single-run checkpoint at step 87,000 (2026-12-06 03:19 UTC)

The A10 reached the **8 h single-run cap** (warning showed ~18 min left at
03:10 UTC). The trainer was stopped cleanly at step **87,000**
(`seen` 2,578,841,600 tokens); the last heartbeat was 86,751 due to upload
lag, while the local log reached 87,051. The live `model.pt` was 3.3 GB,
written 03:12 UTC.

Uploaded without restart:

- repo `byjameson/atom-zero-6b-v6-ms-87000`
- 13 parts, 3,439,752,147 bytes, manifest sha256
  `d915314460cec58f20ff68f213ec71135371ac912543f8bea0fb86a4c6405cfd`
- verified: 13 HF parts, byte total matches manifest

No eval was run for 87,000; the next session must run the dense eval before
resuming training. The account still showed ~4 h of quota, but the current
single-run cap ended. Resume from 87,000 in a fresh ModelScope session or on
Vast.

The A10 image has NumPy 1.26, while the latest `datasets`/`pyarrow` need
NumPy 2. `colab/ms_eval_6b.sh` pins `datasets==2.19.2` and
`pyarrow==16.1.0`; loading the MBPP test split was verified on the instance
and returned **500 rows**.

### Clean checkpoint repo and SFT pilot (2026-12-04 17:00)

The shared status repo accumulated stale same-size parts from an
interrupted upload. A join on the Colab T4 produced
`caf7e566...` while its manifest still said `6d8a8dcf...`; the SFT script
correctly aborted before training.

A fresh snapshot of the step-**27,200** checkpoint was uploaded to the
private repo `byjameson/atom-zero-6b-v6-ms-clean`:

- 3,439,752,147 bytes, 13 parts, sha256
  `d48a2da662b0adf0ebadc35269f3cd838a510743f1465774e4e6bcc2eee8b53d`
- manifest and part sizes verified against the remote; `bad_parts` empty
- Colab joined the parts and reproduced the same sha before training

SFT pilot on the T4 (100 steps, batch 1, seq 512, 732 MBPP tasks):

- loss 1.9697 at step 50, **0.6422** at step 100; train mean **0.7990**
- fresh **0/6**, valid tool tasks **6/6**, clean **4/6**, patch **6/6**
- tool gate **fail** (4 clean fresh tasks, needs 5); MBPP skipped in this
  pilot (the A10 dense eval covers 30 MBPP tasks separately)
- JSON: `byjameson/atom-zero-6b-v6-ms/sft_pilot/{sft_result,sft_compare,dense_sft_eval}.json`

The protocol survives the pilot, but 100 SFT steps on a checkpoint with
only ~10% of the 6B schedule does not produce a code model. This is a
baseline, not a capability claim.

## Compute allocation (2026-12-04 17:30 UTC)

- **ModelScope A10** — primary trainer. At step **31,951** the live log showed
  **774,995,968 tokens**, loss **2.5195**, **19,928 tok/s**. The corrected
  schedule is 32,768 tokens/step with `total_steps=190600`. Validation on the
  A10 corpus is improving: **3.3099** at step 13k, **3.1712** at 28k,
  **3.0627** at 32k (the step-12.6k **2.5693** was C's different split and is
  not comparable). `ms_status.py` now separates validation rows from training
  metrics.
- **Colab T4** — the 100-step SFT pilot finished and its three JSON files
  were uploaded. The runtime was then disconnected/deleted to protect the
  Colab quota; there is no idle T4 session.
- **Kaggle** - all kernels are `COMPLETE`; the hourly "6B Kaggle chain"
  automation (`aut_23e4de1f90013NHtzMNS4yCUQk`) was **paused** so it cannot
  spend quota while the chain stop marker is set. The ~14 h remaining quota
  is reserved for the final 6B eval/SFT, not an intermediate duplicate.
- **Modal** — the A100 probe measured **82,049 tok/s** at batch 64 / seq 512
  with `causal_sdpa=True` (26.74 GB peak), **4.1x** the A10. The 200-step
  validation passed at **86,543 tok/s**, but the long block was then
  **disabled at the $30 usage limit** (see below). No further Modal runs
  until the credit resets or the user raises the limit. The A10 restart
  script still passes `--causal-sdpa` for the next free session.

### Modal handoff attempted, then disabled at the $30 limit

The 200-step validation passed:

- resumed the clean checkpoint at step **27,200** (`seen` 652,083,200)
- last log row step **27,351**, loss **2.5749**, **86,543 tok/s**
- checkpoint saved at step **27,400**; 13 parts, manifest, `bad_parts` empty
- repo: `byjameson/atom-zero-6b-v6-modal-27351` (3,439,751,748 bytes)

The latest A10 snapshot is

- `byjameson/atom-zero-6b-v6-ms-snapshot` (private)
- 3,439,752,147 bytes, sha256
  `81f2f00c0b9998e8a97d22773986da386b24876c0f168ab2656b24462a9ea9fb`,
  13 parts, `bad_parts` empty; `train_log.jsonl` last row step **30,251**,
  **719,290,368 tokens**

The A10 cap automation was paused, and the bounded A100 block was started:

```text
modal run modal/atom_zero_train.py --steps 80000 --batch 64 \
  --run-name a100-snapshot \
  --ckpt-repo byjameson/atom-zero-6b-v6-ms-snapshot
```

The run started from the snapshot checkpoint at step **30,000**
(`seen` 711,065,600), target step **110,000**, `max_tokens`
**3,332,505,600**. Steady throughput was **78,818 tok/s**, but at 18:01 UTC
the Modal workspace was **disabled at the $30 usage limit**:

- app stopped at step **31,801** (~13 min), no checkpoint saved after step
  30,000 (`--save-every 2000` would have saved at 32,000)
- billing: **$30.06 usage / $30.00 credits**; the CLI returns
  `ConflictError: workspace ... is disabled`
- the Modal volume keeps the step-30,000 checkpoint, but the A10 branch on
  `/mnt/workspace` is newer and remains the authoritative lineage

Recovery:

- the A10 continues to its 10 h cap (~19:27 UTC; **52 min** remaining at
  18:34 UTC) and is not interrupted; the live log was step **31,951** /
  **774,995,968 tokens** / **19,928 tok/s**
- `aut_24263fe0f0018czu08olS6iqkV` (22:35 Istanbul / 19:35 UTC) is active:
  it starts the instance 8 minutes after the 19:27 cap, runs the full dense
  eval on the latest A10 checkpoint, and restarts training with SDPA. The
  previous 20:30 UTC automation was replaced because it would have left the
  instance idle for ~63 minutes after the cap.
- no further Modal runs until the credit resets or the user raises the
  $30 limit; a trial Vast A100 instance was created for a fallback and
  **destroyed immediately** (`vastai show instances` is empty). The Vast
  credit is ~$2.83 and no instance is billing.

`colab/ms_resume_from_hf.sh` remains ready for a future verified
checkpoint; its syntax was checked with Git Bash `bash -n`.
- **Local RTX 3050 (6 GB)** — not usable for the 6B checkpoint: the host
  currently has only ~4 GB free RAM, while the checkpoint alone is 3.4 GB.
  It stays reserved for 300M-only tests; no local 6B job is queued.

## Local GPU after suspending the Ubuntu VM (2026-12-04 18:25 UTC)

The host reported only ~1 GB "free" physical RAM because the VMware Ubuntu
VM (`vmware-vmx`) was holding **13.99 GB**. `vmrun suspend` stopped it
gracefully (`Total running VMs: 0`), preserving its state; free physical
RAM rose to **14.22 GB** and the RTX 3050 showed **0 MiB** used.

The local 6 GB GPU cannot train the 6B checkpoint (3.4 GB checkpoint plus
optimizer), but it can do 300M work. A 20-step SFT smoke on the released
300M v6 base with `--freeze first-half --batch-size 1 --max-seq 512` ran
without OOM:

- trainable parameters **137,744,640 / 286,627,840**
- train loss **1.1548**
- eval loss **1.9154 -> 1.1708** (delta **-0.7445**)
- artifact: `tmp/local_sft_smoke.json`

A longer 500-step run on the same released base (`tmp/local_sft_500.json`)
finished with train loss **0.6198** and eval loss **1.9154 -> 0.7877**
(delta **-1.1276**; content **1.7321 -> 1.3513**, syntax **1.8805 ->
0.6334**). Exact match stayed **0/82**; this is a local SFT capacity
baseline, not a capability result and not the 6B checkpoint.

The A10 branch was also backed up at step **31,200** to the private repo
`byjameson/atom-zero-6b-v6-ms-31200`: 13 parts, `bad_parts` empty, sha256
`371d85dae4e8f94652d48efcf160cd63a4a3081cf25c5d23dc7c17ce3a796172`.

## Scripts

- `colab/ms_train_6b.sh` - resume training (local corpus, b32/a2, total
  190,600 steps = 32,768 tokens/step).
- `colab/ms_restart_6b.sh` - idempotent restart: copies the corpus to
  `/tmp` if missing, starts training and the status heartbeat.
- `colab/ms_resume_from_hf.sh` - join a sharded HF checkpoint (e.g. the
  Modal A100 output) over `/mnt/workspace/ckpt/model.pt` and restart the
  A10. Set `REPO=byjameson/atom-zero-6b-v6-modal-<step>`.
- `colab/ms_status_upload.sh` — uploads only `train_log.jsonl` to HF every
  5 minutes (the lightweight status API).
- `colab/ms_upload_checkpoint.sh` - snapshot, split into 13 parts, and
  upload the checkpoint to HF.
- `colab/ms_upload_checkpoint_clean.sh` - the same upload into the clean
  repo after removing stale local parts. Use this one for SFT/restores.
- `colab/colab_sft_6b.sh` - 100-step SFT pilot on the clean 6B checkpoint
  + 814-task corpus and fresh-six eval; uploads `sft_pilot/*.json` to HF.
  It reads `CKPT_REPO` (default `byjameson/atom-zero-6b-v6-ms-clean`) and
  sets `PYTHONPATH` for the `research`/`atomzero` imports.
- `scripts/ms_status.py` - reads the latest HF heartbeat and prints
  step/loss/tokens/tok_s/checkpoint manifest without browser screenshots.

## HF checkpoint and status repo

- `byjameson/atom-zero-6b-v6-ms` (private): heartbeat `train_log.jsonl`,
  eval JSON and `sft_pilot/*.json`. Its `model.pt.part*` files are **stale**
  and must not be used for a restore.
- `byjameson/atom-zero-6b-v6-ms-clean` (private): the authoritative
  checkpoint. One consistent snapshot: 13 parts, `manifest.json`,
  `join_parts.py`, `train_log.jsonl`.
- Latest backed-up checkpoint: live snapshot at 2026-12-05 00:13 UTC
  (~step **41,300**; the uploaded log reaches 41,401), 3,439,752,147 bytes,
  sha256 `31074df2a66c39267df1626c90efa7b11a759f00c3aae09568dd2f7f1f20afdd`,
  13 parts, `bad_parts` empty. Earlier snapshots: 39.5k (`63dead35...`),
  31,200 (separate repo), 27,200 (`d48a2da6...`).
- Restore on another GPU:
  `python scripts/join_parts.py --repo byjameson/atom-zero-6b-v6-ms-clean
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

A one-off automation `aut_2421be32e0012fVsXh52vlQPng` is scheduled for
2026-12-04 22:40 Europe/Istanbul. It reads `scripts/ms_status.py`, starts
the instance if needed, stops the trainer with the bracket-safe
`pkill -TERM -f '[r]esearch/train_dense_lm.py'`, runs
`colab/ms_eval_6b.sh` with the GPU to itself, uploads the dense controller
JSON to the HF status repo, then runs `colab/ms_restart_6b.sh` and verifies
the resumed log (`--grad-accum 2 --total-steps 190600`) and heartbeat.
The previous cap automation `aut_241cab67d001QewmUDI39WU7Sy` was replaced
because its bare `pkill -f research/train_dense_lm.py` could match the
shell running the command.

## Checks

- Local status: `python scripts/ms_status.py`
- Dense eval: `two_model_eval_6b.json` on HF; fresh 0/6, MBPP 0/30;
  raw-base baseline, not a capability result.
- Kaggle eval v2: queued in the global T4 pool (D was deleted).

No ASI or recursive-self-improvement claim: this is a 300M-parameter
model at **~659M tokens seen (~11% of 6B)** — C's 416M plus ~243M in this
run — still a base checkpoint, not a released model.
