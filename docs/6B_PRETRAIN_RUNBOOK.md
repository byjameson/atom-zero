# 300M @ 6B tokens — pretrain runbook

Status: **C complete; D running (2026-12-04).** Session C finished at
step **12,701 / 416,186,368 tokens** after 10.48 h. The saved **12,600**
checkpoint (3,439,755,922 bytes) verified finite: 286,627,840 unique
parameters (297,113,600 state entries), optimizer and scaler present, no
non-finite tensors; val loss **2.5693** / bpb **3.7067** on the last 16
corpus chunks. Session D resumed from that checkpoint at step 12,600 and is
training with batch 16 / accum 2 and `--no-checkpoint`. This is **6.94% of
the 6B schedule**; the full run still needs roughly 13–14 sessions.

OVH AI Training still returns 402/quota exceeded (ticket `CS17285984`); the
create form accepts `a100-1-gpu` ($3.35/h) but the submit call returned
`Request failed with status code 402`, so the $200 FREETRIAL credit remains
unusable. Session A is invalid (NaN at step 10,000) and is never resumed.
Artifacts: `research/results/v6_c_train_log.jsonl`,
`research/results/v6_c_verify.json`, `research/results/v6_c_handoff.json`.

Checkpoint sync to the private HF repo `byjameson/atom-zero-6b-v6-ckpt` was
verified end-to-end on 2026-12-04 with a tiny 1-step run: `model.pt` and
`train_log.jsonl` uploaded, a fresh output directory downloaded `model.pt`,
and a second run resumed at step 1 and saved step 2. The test artifacts were
deleted from the repo afterward, so the next real run starts clean. Use
`--total-steps` when resuming with a larger target than the checkpoint stores.

## 2x T4 throughput probe (2026-12-04)

30-step probe on Kaggle 2x T4, 286M model, seq 512, 32,768 tokens/step:

| config | steady tok/s | 30-step mean |
|---|---:|---:|
| gradient checkpointing, batch 8 / accum 4 (session C) | ~10.0k | 10.6k |
| no checkpointing, batch 8 / accum 4 | ~12.0k | 11.5k |
| no checkpointing, batch 16 / accum 2 | **~12.3k** | **11.6k** |

All three complete without OOM. Chain sessions D/E therefore use batch 16 /
accum 2 with `--no-checkpoint` (same global 32,768 tokens/step and LR
schedule), for roughly a 10% wall-time reduction over session C.

## Checkpoint verification

`research/verify_6b_checkpoint.py --checkpoint <model.pt> --corpus
data/scratch_corpus_v6/tokens.bin --val-chunks 16` reports config, step,
total steps, seen tokens, parameter count, optimizer/scaler presence,
non-finite tensors, and optional validation loss/bpb on the last corpus
chunks. A checkpoint with a NaN weight exits 1 (tested with session A's
step 12,201 shape). Use it on the downloaded `ckpt/model.pt` before chaining
or promotion. Tests: `tests/test_verify_6b_checkpoint.py` (2 passed); Ubuntu
VM suite **2027 passed, 1 skipped**, benchmark **20/20**.

The hourly chain also pushes `kaggle/v6_verify` once, immediately after the
first completed session (C). That CPU-only kernel mounts C's output,
downloads the 12 GB corpus, and writes `v6_c_verify.json` with the structural
and val-loss checks; no GPU quota is used. Kernel-source outputs mount under
`/kaggle/input/notebooks/<owner>/<slug>/...`, so both the verifier and the D/E
resume notebooks use a recursive `**/ckpt/model.pt` glob. This was validated
on session A's real 3.4 GB checkpoint: the verifier found step 12,200, the
expected NaN in `tok.weight`/`head.weight`, and exited 1 while still writing
the JSON. Artifact: `research/results/v6_verify_session_a.json`.

The D/E resume path was also tested end-to-end with a tiny fixture: a CPU
kernel saved a step-1 checkpoint, then a GPU kernel with `kernel_sources`
found the nested mount, read the source log, copied `model.pt`, resumed at
step 1, trained steps 2–3 and saved step 3 (`rc 0`). Log:
`research/results/v6_chain_resume_test.log`.

The verifier's full-size path was tested on a random 286M checkpoint on CPU:
286.6M unique parameters (297.1M state total), finite weights, val loss
9.2441 / bpb 13.3364 over 2 chunks, `rc 0`. This confirms the auto-verify
kernel can run the same forward on C's real checkpoint without a GPU. Artifact:
`research/results/v6_verify_scale_random.json`.

## Live trajectory check (2026-12-04)

At step 5,000 / **163.9M tokens**, session C has val loss **3.5145**. The
validated 4.2.0 300M v6 base (1.5B tokens) had val loss **3.5026** at
step 5,000 / 163.8M tokens and finished at **2.8331** at 1.46B tokens. The
two curves match at the same token count, so C is following the validated
recipe rather than diverging. This is a trajectory check, not a release gate.
Artifact: `research/results/v6_c_trajectory_check.json`.

## Post-6B controller eval (ready)

`research/dense_proposer.py` lets the two-model controller use an
`atomzero.transformer` checkpoint as the code model:

```powershell
python research/controller_eval.py --policy two `
  --base byjameson/atom-zero-1.5b --tool-adapter <tool-sft> `
  --code-backend dense --code-checkpoint <ckpt/model.pt> `
  --code-tokenizer <chat_en_bpe8k.json> `
  --fresh-root examples/agent_loop_fresh --mbpp-count 30 --max-new 128 `
  --out research/results/two_model_eval_6b_base.json
```

The 8k tokenizer is private Kaggle dataset `gkhanava/atom-zero-tokenizer-v6`.
`kaggle/two_model_eval_6b_base` is a ready GPU kernel with
`kernel_sources: atom-zero-v6-6b-c`; the hourly chain pushes it once after C
completes (alongside `v6_verify` and D). The raw base is **zero-shot** (not
SFT'd), so its score is a baseline, not a capability claim; the meaningful
eval is after SFT.

Eval v1 (2026-12-04) failed with `missing tokenizer or dense checkpoint`.
The log showed both the C checkpoint and the tool adapter mounted, but the
tokenizer glob `/kaggle/input/atom-zero-tokenizer-v6/...` was empty because
Kaggle mounts the dataset under `/kaggle/input/datasets/...`. Eval v2 uses
`glob('/kaggle/input/**/chat_en_bpe8k.json', recursive=True)` and remains
queued in the global T4 pool.

The full dense eval ran on the ModelScope A10 with the GPU to itself on the
step-24,000 checkpoint (600.5M tokens): fresh **0/6**, MBPP **0/30**; valid
6/6 and 30/30; clean 5/6 and 28/30; patch 6/6 and 30/30; tool gate pass.
JSON: `byjameson/atom-zero-6b-v6-ms/two_model_eval_6b.json`. The raw base at
~10% of the 6B schedule is not a code model; this is a baseline, not a
capability claim.

**SFT data:** `data/agent_code_sft/train.jsonl` is only a 3-task smoke set.
A real pilot corpus is now built at `data/mbpp_code_sft` from MBPP train
601–974, validation 511–540 and test 101–510: **814 tasks** (732 train / 82
eval), excluding the controller eval 11–40, tool-SFT 41–70, generalization
71–100 and portfolio 541–600. This is enough for a 6B code SFT pilot, not for
a final coding claim. Builder: `research/build_mbpp_code_sft.py`; tests 2
passed.

### Dense SFT pilot (2026-12-04)

300M v6 base, 404-task corpus, 100 full-fine-tune steps, batch 1, seq 512:

| metric | base | SFT |
|---|---:|---:|
| eval loss | 1.909 | **1.026** |
| eval ppl | 6.744 | **2.790** |
| syntax loss | 1.867 | **0.816** |
| content ppl | 5.362 | 5.314 |
| exact match (41) | 0 | **0** |
| dense controller fresh | 0/6 | **0/6** |

The pipeline works end-to-end, but 404 tasks / 100 steps only learns surface
syntax; it does not synthesize passing programs. The 6B line needs a much
larger teacher/code corpus and more steps before any coding-capability claim.
Artifacts: `research/results/dense_sft_pilot_result.json`,
`dense_sft_pilot_compare.json`, `dense_sft_pilot_eval.json`.

**Extended 814-task pilot (2026-12-04):** 732 train / 82 eval, same 100 full
fine-tune steps: eval loss 1.915→**1.073**, syntax loss 1.881→**0.879**,
exact match **0/82**, dense controller fresh **0/6**. Doubling the MBPP corpus
still does not produce passing programs; the bottleneck is data
scale/quality and the training objective, not just 404 vs 814 tasks. Artifacts:
`research/results/dense_sft_pilot_814_result.json`,
`dense_sft_pilot_814_compare.json`, `dense_sft_pilot_814_eval.json`.

### Dense backend smoke test (2026-12-04)

The dense backend was run end-to-end on the completed 4.2.0 300M v6 base
checkpoint (zero-shot, 6 fresh tasks, 64 new tokens): **0/6 success**,
4/6 clean tool tasks (2 parse errors), 6/6 tasks patched. The tool protocol
works and the dense code model is wired correctly, but the un-SFT'd base is
not a code model. This sets the baseline for the 6B raw base; do not claim
coding capability from it. Artifact:
`research/results/two_model_eval_300m_dense.json`.

## Why this run

The 4.1.0 300M model was pretrained on **1.5B tokens** (5.2 tokens/parameter).
Corpus v6 is **6,000,003,750 tokens** (21 tokens/parameter) and is already
built and validated. This is the highest expected capability gain per dollar
before changing model size.

## Assets

- Corpus: `data/scratch_corpus_v6/tokens.bin` — **12,000,007,500 bytes**,
  **6,000,003,750 uint16 tokens**, EOF = VDL = path size, manifest consistent,
  tail sample 0 invalid tokens.
- **HF dataset upload complete:** `byjameson/atom-zero-corpus-v6`
  (`tokens.bin` **12,000,007,500 bytes**, `manifest.json` 1,743 bytes,
  dataset sha `b3a510beb6cc4fdc99064fee20680ca2733b37c1`). Use
  `--hf-corpus-repo byjameson/atom-zero-corpus-v6` so the instance downloads
  instead of uploading.
- Training script: `scripts/vastai/pretrain_300m.sh`.
- Model: dim 1280, 14 layers, 16 heads, ff 5120, seq 512.

## Run

```bash
# 6B / (batch 8 * grad_accum 4 * seq 512 * 2 GPUs) = 183,105 steps
STEPS=183105 \
BATCH=8 GRAD_ACCUM=4 SEQ=512 LR=3e-4 \
RUN_NAME=atom-zero-300m-v6 \
bash scripts/vastai/pretrain_300m.sh
```

For a Vast launch, use `scripts/vastai/launch_pretrain.py` with
`--hf-corpus-repo`, `--steps 183105`, `--max-hours 42` and the current
`--dph`. For OVH AI Training, run the same shell script in the job container
with the corpus on a mounted volume; `a100-1-gpu` is $3.35/h.

## Cost

- Vast 24 GB class: ~40.6 h, ~**$27.5** at the current rate.
- OVH A100-40GB: ~40.6 h, **~$136** at $3.35/h (inside $200, but less
  efficient than Vast).
- Check the budget before launch; keep a reserve for download/destroy.

## Gate

Do not promote on loss alone. Require:

- held-out raw loss better than 4.1.0;
- copy exact and multi-turn drift not worse than 4.1.0;
- safety 40/40 and self-harm 16/16;
- a clean product-suite pass.

If any bar regresses, keep 4.1.0 and record the negative branch.

## Risks

- 40 h job: checkpoint every 500 steps; auto-destroy; monitor the log.
- The 6B corpus is natural-text-heavy (FineWeb-Edu 62.8%, code 20%); it is a
  base-capability run, not a chat SFT.
- Do not mix this run with the coding-controller experiments; they are separate
  branches.
