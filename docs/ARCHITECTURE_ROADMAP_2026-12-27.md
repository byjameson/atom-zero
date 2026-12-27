# Architecture Research Roadmap — 2026-12-27

Status: planning snapshot after the Architecture Screen 2 and Modern+Muon
mainline merges. This document updates the roadmap subagent's snapshot with
verified results completed later on 2026-12-27.

## Verified baseline (already merged to `agent/dev`)

| Track | Outcome | Mean eval-loss delta | Notes |
|---|---|---|---|
| Modern block | **CONFIRM PASS** | -0.258493 nats (-7.691%) | 3 paired seeds; params 63,027,047 vs 63,389,184; ~1.993x slower (109.1k vs 217.5k tok/s) |
| Gated DeltaNet hybrid (L,L,L,F,L,L,L,F) | **CONFIRM PASS** | -0.2254926537 nats (-6.6628%) | capacity-matched params 63,388,840 vs 63,389,184 (-344, -0.000543%); dz -8.2384 |
| TTT residual | **CONFIRM PASS** | -0.0821365826 nats (-2.4281%) | capacity-matched params 63,384,464; dz -3.5358; smaller gain, higher complexity |
| Modern + Muon (vs paired modern AdamW) | **CONFIRM PASS** | -0.1544141583 nats (-4.9771%) | 3 paired seeds; dz -23.06; identical 63,027,047 params; confirms optimizer lever on modern block |
| Feature additions (`speedrun`, `ttt_rep_all`) | FAIL | +0.0057 / +0.0743 vs baseline | below gate / worse than baseline |
| Looped transformer ablation | NO-GO | 3.4629 vs 3.3585 baseline | not promoted |

Mainline validation at merge commit `cd2d8ce0`: **511 passed in 225.98s**
(10 test suites). Storage receipts: `docs/STORAGE_2026-12-27.md`
(commit `f5d8a8cd`).

Corrections to the earlier roadmap snapshot:
- Modern 3-seed confirmation and Modern+Muon confirmation are now complete
  PASSes and merged mainline; they are no longer pending.
- DeltaNet and TTT capacity-matched confirmations both completed PASS and are
  archived/merged.
- Roadmap item #1 (`deltanet75+Muon`, i.e. Gated DeltaNet hybrid + Muon) is
  already running in the capacity-matched 3-seed confirmation pod
  `atomzero-deltamuonconf` (watcher PID 96648; last observed progress: run
  2/3 at step 2561/3052, ETA ~22:15Z). It is not a separate unstarted branch.

## Prioritized next branches

### 1. `research/modern-block-ablation` (in preparation)

Goal: identify which components of the 6-component modern preset drive the
-0.2585 nats gain and whether a cheaper subset retains most of it, while
recording throughput/peaks. Config-only screen; no model-code changes in this
branch.

- Design: single-seed screen sharing frozen dense baseline; valid add-one
  arms from current mainline flags (`--rope`, `--rmsnorm`, `--qk-norm`,
  `--value-residual`, `--gated-attn`, `--swiglu --ff 2048`), dense 63,389,184
  and modern preset ff=2048 63,027,047 controls, plus optional
  `--modern-block --ff 2048 --logit-softcap 15` diagnostic. Exact arms and
  configs are frozen by the package pre-registration.
- Gate: candidate vs dense <= -0.01 nats and all seeds < 0 for confirmation;
  logit-softcap diagnostic must beat paired modern preset by >= 0.01 nats
  mean/all-negative to be promoted. Single seed is screen-only; finalist
  requires fresh 3-seed paired confirmation.
- Cost estimate: 0.5-1.0 h/arm; ~7 arms on one RTX 4090 ≈ 3-5 h screen;
  finalist 3-seed confirmation ≈ 5-7 h.
- Owner: subagent `ses_d46bbf848ffeQHrcrPIyqcvxBk`, worktree
  `%TEMP%/opencode/modern_ablation_wt`, branch
  `research/modern-block-ablation` (off `f5d8a8cd`). No GPU launch yet.

### 2. `research/modern-deltanet-stack` (in preparation)

Goal: test whether the two strongest confirmed architecture gains compound
(Modern block + Gated DeltaNet hybrid). Implement an opt-in combo mode,
applying modern features where semantically valid to full-attention layers
while keeping DeltaNet linear layers correct; capacity-match the model and
record exact expected params/config.

- Gate: all runs VALID; compare against both single-stack controls
  (modern+Muon ff=2048 63,027,047 and Gated DeltaNet+Muon ff=2771
  63,388,840, or the best single stack once DeltaNet+Muon confirmation ends);
  paired 3-seed mean delta <= -0.01 nats vs comparator with all seeds < 0.
- Cost estimate: ~45-60k tok/s => ~2.0-2.5 h/run; 1-seed paired screen
  ≈ 3-3.5 h; 3 paired seeds ≈ 9-10 h (~$3 on RTX 4090) plus throughput smoke.
- Owner: subagent `ses_d46bbf844ffewHZzq7bJVw4VQt`, worktree
  `%TEMP%/opencode/modern_deltanet_wt`, branch
  `research/modern-deltanet-stack` (off `f5d8a8cd`). No GPU launch yet.

### 3. `research/modern-throughput-fix` (parallel engineering, separate gate)

Goal: investigate and safely fix the ~2x Modern block throughput regression
(109.1k vs 217.5k tok/s). Focus on dtype/contiguity/casting and redundant
attention/RoPE work; any optimization stays separate from loss-attribution
arms until equal-token confirmation.

- Deliverable: minimal fix + parity tests if safe, or evidence-backed
  bottleneck note with exact next fix.
- Owner: subagent `ses_d46bbf838ffeDq63DBuZnbykz8`, worktree
  `%TEMP%/opencode/modern_throughput_wt`, branch
  `research/modern-throughput-fix` (off `f5d8a8cd`). No GPU launch yet.

## Common protocol for future screens/confirmations

- Frozen 1 GB corpus shard (`sha256 ee24177e...e428e`), 8L/768/12H, seq 512,
  batch 32 x grad_accum 8, 3052 steps = 400,031,744 tokens, AdamW lr 6e-4
  warmup 16 cosine, `--causal-sdpa --no-checkpoint`, final metric
  `research/eval_pretrain.py --windows 64 --seq 512`.
- All runs must be VALID (params/config/CLI/seed match, finite loss);
  missing/corrupt/invalid data is fail-closed (never PASS).
- Promotion gate: fresh paired 3 seeds, every per-seed delta < 0 and mean
  delta <= -0.01 nats; new seeds (e.g. 20261233-35) must be verified unused
  by 63M LM trainer runs across worktrees.
- Do not tune after frozen evaluation; report tok/s, peak memory, and
  per-seed deltas alongside aggregate.
