# 6B final gate — not reached yet

Status 2026-12-05 00:18 UTC: the A10 run is at step **41,401** /
**1,084,653,568 tokens** (~21.7% of the 190,600-step schedule). The final gate
must not run until the schedule reaches step **190,600**. Modal is disabled at
the $30 limit; the A10/Colab/Kaggle free capacity is the only compute for the
gate.

An early diagnostic at step **40,800** passed the tool-protocol gate
(fresh clean 6/6, MBPP clean 29/30, fresh/MBPP pass 0/6 and 0/30). That is a
parser/protocol result, **not** a capability claim and not the final gate.

## Preconditions

1. Checkpoint saved at step **190,600**, `seen` ~6.0B tokens.
2. Manifest and all 13 parts present; `bad_parts` empty; sha256 recorded.
3. Finite weights and optimizer state; training log ends with a finite
   validation row.
4. Heartbeat/train log agree on the step and 32,768-token/step schedule.

## Final checkpoint verified (2026-12-07 00:30 UTC)

`-vast-190600` is on HF and was joined/loaded locally:

```text
step           190,600 / 190,600
seen           5,973,606,400
total_steps    190,600
config         14 layers, dim 1280, 16 heads, ff 5120, seq 512
params         297,113,600
state tensors  173
nonfinite      0
bytes          3,439,751,748
sha256         9dcdd178... (manifest match)
Vast instance  NO_INSTANCES (watchdog destroyed it)
```

Preconditions 1-4 for the final gate are satisfied. Gate 1 is next.

## Gate 1 - full dense controller eval

Run `colab/ms_eval_6b.sh` with the GPU to itself (no trainer):

- fresh six tasks and MBPP 30; record fresh/MBPP pass, valid, clean, patch
  counts and the tool gate.
- Compare with the current raw-base baseline: fresh **0/6**, MBPP **0/30**.
- Upload `two_model_eval_6b.json` to the HF status repo.

Gate 1 is diagnostic: passing it is necessary before a capability statement,
not sufficient for a release.

### Gate 1 result (2026-12-07 04:15 UTC) - PASS (protocol only)

Run on Vast 4090 instance 64504437 from the verified `-vast-190600`
checkpoint; JSON is `research/results/two_model_eval_6b_final.json`
(sha256 `30300519...`) and is uploaded as
`two_model_eval_6b_step190600.json` to `byjameson/atom-zero-6b-v6-ms-vast`.

```text
fresh  pass 0/6   valid 6   clean 6   patch 3
mbpp   pass 0/30  valid 30  clean 29  patch 26
tool_gate  fresh_clean 6/5, mbpp_clean 29/24 -> pass
report_6b_eval.py --require-tool-gate exit 0
instance   64504437 destroyed by the script
```

The protocol/tool gate passes, but exact task passes are **0/6 and 0/30**,
identical to the raw-base baseline. This is a parser/protocol result, not a
coding-capability claim; the 6B pretrain did not improve task solving on its
own.

## Gate 2 — real SFT

Only after Gate 1. Use the completed 6B checkpoint, not the 300M released
base:

- build the MBPP code SFT corpus, full fine-tune (or a documented LoRA) for
  a pre-registered step count such as 2,000 steps;
- the committed corpus is `data/mbpp_code_sft/train.jsonl` (**732 rows**) and
  `eval.jsonl` (**82 rows**), `{"user","assistant","task"}` format, built by
  `research/build_mbpp_code_sft.py`;
- the trainer is `research/finetune_copy_control.py` (full fine-tune). On the
  24 GB A10, record the `--freeze` choice (none/embeddings/first-half) and the
  peak VRAM; a partial freeze must be stated in the gate result;
- evaluate the SFT checkpoint on fresh six and MBPP 30 with the same
  controller (`--code-backend dense --code-checkpoint <sft>/model.pt`);
- compare base vs SFT; do not claim coding capability if exact/tool gates do
  not improve;
- upload the SFT JSON and checkpoint metadata under `final_sft/`.

The local 500-step 300M run (`tmp/local_sft_500.json`, eval loss
1.9154 -> 0.7877, exact match 0/82) is a capacity baseline only and does not
satisfy this gate.

### Gate 2 checkpoint verified (2026-12-07 06:10 UTC)

The 2,000-step SFT finished on Vast 4090 instance 64512675 and was uploaded
to `byjameson/atom-zero-6b-v6-ms-vast-sft-2000`:

```text
model.pt       1,188,495,487 bytes
sha256         e408318c... (local download)
tensors        173
params         297,113,600 (286,627,840 trainable; tied embedding excluded)
nonfinite      0
config         14 layers, dim 1280, 16 heads, ff 5120, seq 512
freeze         none (full fine-tune)
steps          2,000, seed 13, lr 2e-6, batch 1, max-seq 256
train loss     0.4681
eval loss      1.723819 -> 0.572330 (base -> SFT)
eval ppl       5.6059 -> 1.7724
exact match    0/82 -> 0/82 (max-new 64)
```

The loss/ppl improve but exact match does not; the dense controller eval is
running to record fresh/MBPP pass and the tool gate.

### Gate 2 result (2026-12-07 06:36 UTC) - PASS (protocol only)

The controller eval ran on Vast instance 64512675 from the verified SFT
checkpoint and uploaded `two_model_eval_6b_sft.json`; the instance then
destroyed itself (`vastai show instances` -> `NO_INSTANCES`).

```text
sft fresh  pass 0/6   valid 6   clean 6   patch 3
sft mbpp   pass 0/30  valid 30  clean 29  patch 26
sft tool_gate  fresh_clean 6/5, mbpp_clean 29/24 -> pass
report_6b_eval.py --require-tool-gate exit 0
local evidence  research/results/two_model_eval_6b_sft.json
sha256          9bd7b4dc...
```

The SFT counts are **identical to Gate 1** (0/6, 0/30; same valid/clean/patch).
`release_6b_gate.py` therefore reports:

```text
tool_gate_pass True True
task_pass base 0 sft 0 delta 0
coding_capability_claim: NOT SUPPORTED (no task-pass improvement)
CANDIDATE ONLY: human release decision required; no ASI/RSI claim
```

The 2-of-3 seed rule is also unmet (one SFT seed). 4.3.0 is **not** released;
the SFT is a protocol/data-pipeline result, not a coding-capability gain.

### 256-token recheck (2026-12-07 11:49 UTC)

The 64-token exact-match cap was a possible confounder: the eval answers have
median 90 and p75 152 tokens. Re-running the SFT checkpoint locally on the
RTX 3050 with `--exact-match-max-new 256` gives:

```text
loss 0.5723   ppl 1.7724
exact match 0/82
evidence research/results/sft_6b_exact256.json (sha256 8a075c4d...)
```

So 0/82 is **not** a truncation artifact; the SFT checkpoint does not produce
an exact solution on any of the 82 eval rows. The Gate 2 verdict stands:
protocol pass, no task-solving improvement, no coding-capability claim.

## Gate 3 — claim/release discipline

- Apply the existing **2-of-3 seed** rule to any capability claim.
- No ASI or recursive-self-improvement claim; the model is a dense 300M
  transformer trained on a fixed token schedule.
- Release only if Gate 1 and Gate 2 are recorded, with model cards and
  reproducible commands; update PyPI/HF/GitHub/ModelScope/Medium/dev.to/
  LinkedIn/X only then, and keep claims limited to measured results.
- Record the compute used and any failed/negative results.

`scripts/release_6b_gate.py` implements this checklist. It was tested on the
68.8k JSON: tool gates pass, task pass **0 → 0**, and it prints
**CANDIDATE ONLY** with “coding_capability_claim: NOT SUPPORTED” and the
2-of-3 seed rule unmet. It is not an automatic release.

## Gate 2 pipeline smoke (2026-12-06)

The SFT data/trainer path was smoke-tested on the public 63M balanced model
with the MBPP code corpus (`data/mbpp_code_sft/train.jsonl`, 732 rows; two
held-out eval rows):

```text
base loss      8.2358
control loss   8.0400  (1 step, lr 1e-5, batch 1, seq 128, CPU)
checkpoint     tmp/sft_smoke_63m/model.pt  253,581,027 bytes
```

This validates loading, training, checkpointing and the compare path; it is
**not** a capability result. The eval subset must be UTF-8 **without BOM**;
`read_rows` rejects a BOM (`Unexpected UTF-8 BOM`). Use Python
`Path.write_text(..., encoding="utf-8")`, not PowerShell
`Set-Content -Encoding utf8`.

The first Kaggle T4 SFT smoke failed because `data/mbpp_code_sft` was excluded
by the repository's `data/` gitignore rule; the cloned kernel had no rows. The
446KB train/eval/manifest/README set is now force-added (commit `1e82ce6`), so
Kaggle and Vast clones have the data. A fresh `git clone` of the repo contains
all four files; a 1-step 63M CPU SFT from that clone completed:
base loss **7.5330**, control **7.2371**, exact 0/82; the checkpoint was
written. This exercises the exact path the Kaggle/Vast clones use. A CUDA
smoke on the local RTX 3050 6GB also completed 1 step (`device: cuda`):
base loss **8.235844**, control **8.040035**, exact 0/2, checkpoint
278,746,975 bytes. The CUDA trainer path works; the T4 has 16GB. The corrected
T4 smoke stayed queued for >45 minutes and was deleted together with its
private dataset so it could not block the 03:00 Gate 1 T4 queue. The 06:00
final SFT is the first full T4 SFT attempt; `vast/run_sft_6b.sh` is the
fallback.

`vast/run_sft_6b.sh` is prepared for the final 6B checkpoint: join, 1-step
smoke, 2,000-step full fine-tune, upload the SFT checkpoint/results, run the
Gate 2 controller eval, then destroy. It must not run until Gate 1 is
recorded.

## Kaggle T4 pipeline validation (2026-12-06)

The earlier 6B-base controller eval kernel completed on a Kaggle T4:
fresh **0/6**, MBPP **0/30**, valid 6/30, clean **5/28**, patch 6/30, tool
gate **pass**. This validates the free-first T4 eval path; it is a mid-run
protocol check, not the final checkpoint result.

## Checkpoint restore test (2026-12-06)

The sharded `-vast-163951` backup was downloaded, joined and loaded on the PC:
3,439,751,748 bytes, sha256 `4556b9c2...` (manifest match), internal step
**163,800**, seen **5,095,424,000**, params **297,113,600**, 173 state
tensors, first tensor finite. This satisfies the manifest/restore precondition
for the final `-vast-190600` gate.

## Version decision (2026-12-06)

The 6B run finishing is **not** a release. By the 0.1 cadence the next
candidate is **4.3.0**, but it ships only after Gate 1 and Gate 2 are recorded
and the 2-of-3 seed rule passes. If the 6B base is promoted as a new base
line, a major version (5.0.0) is also defensible; decide at the gate. 4.2.0
remains public until then. The current release plan lists the 1.5B coding
controller as the next batch; the 6B base is the intended lever for that code
model, so 4.3.0 can carry it only if the code gate improves.

## Current next action (2026-12-07 04:20 UTC)

Gate 1 is recorded (protocol pass, 0/6 and 0/30 exact). The final
`-vast-190600` checkpoint and the Gate 1 JSON are on HF. Gate 2 is running:

- **now** — Gate 2 SFT + eval on Vast instance **64509291**
  (`vast/run_sft_6b.sh`, known-good 4090 host): 1-step smoke, 2,000-step
  full fine-tune, upload to `atom-zero-6b-v6-ms-vast-sft-2000`, controller
  eval, JSON upload, self-destroy.
- **05:30 UTC** — automation `aut_24eb74ac40012pYKesU3mLLkqj` checks the SFT
  checkpoint/JSON and runs `scripts/release_6b_gate.py` if both gates exist.
- Kaggle T4 kernels are still QUEUED; they remain the free fallback and were
  not duplicated.
- No release until Gate 1 and Gate 2 are recorded; no ASI/RSI claim.
