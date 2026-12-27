# Architecture Screen 1 (63M multi-arm screen, pre-registered)

Date: 2026-12-27. Status: frozen before launch. No result is claimed here.

## Motivation

Three completed opt-in research branches (Muon optimizer, modern block
upgrades, multi-token prediction heads) were each implemented and unit-tested
on CPU but have not been compared against the established ~63M dense baseline
on frozen data. Instead of launching separate pods with drifting recipes, this
screen runs all three candidate arms **sequentially on one Lium pod** against
one shared corpus shard, one seed, one token budget, one tokenizer and one
held-out evaluation protocol.

This is a single-seed screening gate only. A WIN promotes an arm to a longer,
multi-seed confirmation run; it is not a release, capability or ASI/RSI claim.

## Pre-registered config

Frozen config: `research/architecture_screen1_config.json`
(name `architecture_screen1_63m_20261227`, seed `20261226`).
The config format is extensible: runner and aggregate iterate `cfg.arms`.
`speedrun_tricks` is recorded under `deferred_arms` and excluded from this
first screen; adding it later only requires adding an arm entry with the same
schema (source/model/expected_params/cli_args/caveats).

### Frozen dense baseline and provenance

- Baseline arm: `dense63m` (8 layers, dim 768, 12 heads, ff 3072;
  **63,389,184 parameters**), standard AdamW path.
- Reference final eval loss: **3.3584678508341312** (nats/token, lower is
  better) on the fixed 64-window held-out split, seq 512.
- Provenance: dense control of the looped-vs-dense 63M ablation (worktree
  `looped_transformer_wt`, branch `research/looped-transformer-ablation`,
  runner commit `723e5af4`), not rerun in this screen.
- **Reconstruction caveat:** the baseline final validation point was
  reconstructed from the final-checkpoint `eval.json`
  (`reconstructed_from_checkpoint_eval=true` in the looped ablation runner
  after a resume path), rather than read from a raw periodic
  `train_log.jsonl` validation row. The evaluation itself used the fixed
  `research/eval_pretrain.py` 64-window protocol on the shared 1 GB shard.
  Hardware/software nondeterminism between separate pods is a residual caveat;
  the screen mitigates it by running all candidate arms sequentially on the
  same pod with the same shard and code bundle.

### Shared data and recipe

- Corpus: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file SHA-256
  `76503c41...bb7b0e`), fetched once per pod via HTTP Range and verified
  (size, token id range, shard SHA-256 recorded). All arms share the same file.
- Data order: seed 20261226; train sampler uses the first 781,312
  non-overlapping 513-token chunks; validation is the last 64 chunks. Same
  split as `train_dense_lm.py` and `eval_pretrain.py`.
- Recipe: `seq 512`, `batch 32`, `grad_accum 8`, effective 131,072 tokens per
  optimizer step, **3052 steps = 400,031,744 tokens**, AdamW cosine schedule
  `lr 6e-4`, `warmup 16`, log every 20, val every 100, save every 500,
  `causal_sdpa=true`, `gradient_checkpointing=false`. No per-arm tuning.
- Periodic in-training validation at `val_every=100` uses each candidate
  trainer's built-in limit (16 windows in the candidate branches, which do not
  expose `--val-chunks`); the gate metric is the final 64-window
  `research/eval_pretrain.py` loss below.

### Evaluation spec

`research/eval_pretrain.py --checkpoint <arm_artifacts>/ckpt/model.pt
--corpus <shared shard> --tokenizer data/chat_en_bpe8k.json --seq 512
--windows 64 --device cuda --out <arm_artifacts>/eval.json`.
Metric: main next-token `loss` on the last 64 held-out windows. MTP auxiliary
heads are ignored by evaluation (main LM loss only).

## Arms (exact flags; documented defaults only)

All arms use the frozen recipe above and the same model dimensions
(8 layers, dim 768, 12 heads) except where noted.

| Arm | Branch / worktree / commit | Model | Expected params | `cli_args` appended to common recipe |
| --- | --- | --- | ---: | --- |
| `muon` | `research/muon-optimizer` / `muon_optimizer_wt` / `5ae28263` | ff 3072 | 63,389,184 (0%) | `--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` |
| `modern` | `research/modern-block-upgrades` / `modern_block_wt` / `f6c68778` | ff 2048, modern preset | 63,027,047 (-0.57%) | `--modern-block` (preset: RoPE + RMSNorm + SwiGLU + QK-norm + value residual + gated attention) |
| `mtp2` | `research/mtp-heads` / `mtp_heads_wt` / `54d2c89c` | ff 3072, `mtp_k=2` | 75,972,096 (+19.85%) | `--mtp-k 2 --mtp-weight 0.3` |

- `muon`: optimizer change only. Embeddings/head/norms/biases stay on AdamW
  (`--lr 6e-4`); Muon uses documented defaults, Nesterov on. Reports wall time
  and `tok_s` because Newton-Schulz adds compute.
- `modern`: **parameter-matched primary architecture arm** (`ff=2048` with
  SwiGLU gives 63,027,047 vs baseline 63,389,184, -0.57%). Logit softcap is
  off as documented for the preset.
- `mtp2`: adds two untied linear future-token heads (12,582,912 parameters,
  **+19.85%**). Evaluation scores only the main LM loss. A win cannot be
  attributed purely to the auxiliary objective without a capacity-matched
  follow-up.
- `speedrun_tricks`: deferred from this screen (see `deferred_arms`).

Exact commit SHAs: muon `5ae28263a808308b7d408f93a0aed2d47b27206c`, modern
`f6c68778dc62d5f5c85cb633975633116ea7c7f1`, mtp2
`54d2c89c6aaab7bafe936268495fa7da4e1fb22f`. Bundle builder validates worktree
HEAD and branch against these values and pins SHA-256 of every copied file.

## Decision gate (frozen)

- `VALID`: arm has parseable `artifacts/<arm>/run.json` and `eval.json`
  matching schema: expected name/arm, tokens 400,031,744, steps 3052, seed
  20261226, finite eval loss, windows 64, seq 512, expected params. Missing,
  corrupt or schema-invalid artifacts are `NO-DATA`.
- **WIN / aggregate `PASS`**: final eval loss
  `<= baseline.eval_loss - 0.01` nats (i.e. `<= 3.3484678508341312`).
  Otherwise `FAIL` (valid data, threshold not met).
- Per-arm reporting: final eval loss, delta vs baseline (nats), training wall
  time, `tok_s`, parameter count, and contract params. Both the frozen
  baseline and every arm use the same seed, tokens, shard, tokenizer, eval
  script, windows and seq; no per-arm hyperparameter tuning.
- Overall verdict: `ARMS_WIN` if any arm PASS and none NO-DATA,
  `NO_WIN` if all valid arms FAIL, `INCOMPLETE` if any arm is NO-DATA.

## Resume and robustness protocol

- Pod-side runner: `research/architecture_screen1_runner.py`; workspace
  `/workspace/arch1`; arms at `arms/<arm>/{src,research}`; shared data at
  `data/`; artifacts at `artifacts/<arm>/{run.json,eval.json,ckpt/,logs}`;
  durable status at `/workspace/arch1/status.json` (state, arm, step, tokens,
  val/val_loss, tok_s, elapsed, completed_arms, failed).
- Each arm runs with `cwd=arms/<arm>` and `PYTHONPATH=arms/<arm>:arms/<arm>/src`
  so that branch's `atomzero` and `research.*` are imported.
- **Skip arm** if valid final `run.json` + `eval.json` already exist (resume
  after interruption). If the final checkpoint exists (step 3052, tokens
  400,031,744), reuse it and only evaluate. Partial checkpoints resume with
  `--resume`. Training is retried (max 2 attempts) and evaluation retried
  (max 3 attempts) on transient failure; failed arms are recorded and do not
  block later arms.
- Pod bundle builder: `research/build_architecture_screen1_bundle.py` copies
  only needed `src/`/`research/` files per arm plus the shared tokenizer (no
  corpora), writes frozen `pins.json`, pod-side `check_env.py`,
  `status_arch1.py`, `start_arch1.sh` (nohup runner + `driver.pid`), and a tar
  whose layout matches `/workspace/arch1`.
- Local watcher: `research/architecture_screen1_watch.py` polls status over
  ssh, downloads artifacts tar when `state=done`, destroys the pod with
  `lium rm`, extracts artifacts, runs
  `research/architecture_screen1_aggregate.py`, and writes
  `arch1_watch_done.json` / `arch1_watch_failed.json` and a log.

Invocation examples (local machine; adjust paths/names as needed):

```bash
# Build bundle dir + tar from the frozen config and candidate worktrees:
python research/build_architecture_screen1_bundle.py \
  --out "$TEMP/opencode/arch1_bundle" --tar "$TEMP/opencode/arch1.tar"

# Pod (after upload/extract to /workspace/arch1):
bash /workspace/arch1/start_arch1.sh

# Local watcher (pod info JSON written from `lium ps --json`):
python research/architecture_screen1_watch.py \
  --pod-info "$TEMP/opencode/lium_arch1.json" \
  --out-dir "$TEMP/opencode"

# Standalone aggregation (also run automatically by the watcher):
python research/architecture_screen1_aggregate.py \
  --artifacts "$TEMP/opencode/arch1_artifacts/artifacts" \
  --out "$TEMP/opencode/arch1_summary.json"
```

## Runtime and budget estimate (not results)

Reference observations on the running looped ablation pod (1x RTX 4090):
the dense 63M arm completed 400M tokens in ~1766 s (`~226k tok/s`) per the
loop1 resume metadata, while the looped arm ran around `~150k tok/s` in the
watch log. Using those as rough throughput anchors:

- `muon`: roughly 30-40 min training (documented small single-digit percent
  optimizer overhead vs dense, but unmeasured here).
- `modern`: roughly 30-45 min training (parameter-matched; unmeasured).
- `mtp2`: roughly 35-55 min training (+19.85% params, extra head projections
  and logits; unmeasured).
- Plus one 1 GB shard download (a few minutes depending on HF throughput) and
  three 64-window evaluations (roughly a few minutes total).

Estimated pod wall-clock: **~2-3 hours** for all three arms sequentially on a
single RTX 4090. At the $0.25/h observed loop1 RTX 4090 node price, estimated
compute cost is **~$0.50-$0.75**. These are estimates only; actual wall time
and cost are reported from artifacts after the run.

## Cost controls

- One pod, arms run sequentially; one shared shard download; no sweeps or
  per-arm tuning; no checkpoint upload during training.
- Planned pod TTL 6 h and spend cap $2.00; if an arm fails the runner records
  the failure and continues, and the watcher leaves the pod for inspection on
  failure instead of silently retrying. A technical retry is documented, never
  tuned on outcomes.
- Watcher destroys the pod with `lium rm` immediately after artifacts are
  downloaded; `lium ps` is logged after removal. Local-only project: no
  publishing, no GPU runs launched by this change, no training run as part of
  building the harness.

## What promotes an arm to a longer run

A `PASS` on this frozen single-seed gate promotes **that arm only** to a
longer confirmation run with the same frozen flags and eval protocol:

1. Re-run the arm with at least 2-3 matched seeds (no outcome-driven tuning)
   and/or a larger token budget; require the mean final eval loss to beat the
   matched dense control by at least the pre-registered margin with all runs
   finite and no severe per-seed regression.
2. Report per-seed deltas, wall time and `tok_s` at each checkpoint/token
   milestone; for `muon`, equal-wall-clock trade-off must be explicit; for
   `modern`, the parameter-matched arm is the primary attribution; for `mtp2`,
   a capacity-matched follow-up (e.g. `mtp_k=1` or reduced width) is required
   before claiming an auxiliary-objective benefit.
3. Only after a multi-seed confirmation on frozen data may an arm be proposed
   for the 150M/300M design line or default path. Negative results and failed
   runs are kept and reported.
