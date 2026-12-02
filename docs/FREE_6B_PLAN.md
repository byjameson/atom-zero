# 6B pretrain on free GPUs — feasibility and staged plan

Status 2026-12-02 21:00: **parked.** The Kaggle GPU smoke
(`gkhanava/atom-zero-v6-smoke`) stayed `QUEUED` for ~40 minutes, so 2×T4 could
not be confirmed and the DDP path was not started. The free staged plan is
unproven; 6B remains blocked on OVH quota (ticket CS17285984, jobs 402).

## Compute math

`6 × 286.6M params × 6B tokens ≈ 1.03e19` FLOPs.

| Hardware | Assumed MFU | Tokens/s | 6B wall time |
|---|---:|---:|---:|
| A100-40GB | 30–40% | 31k–42k | 28–33 h |
| 2× T4 (DDP) | 30% | ~23k | ~73 h |
| 1× T4 | 30% | ~11k | ~147 h |

## Free capacity available now

| Source | Capacity | 6B share |
|---|---|---:|
| Modal free credit | ~$19.6 left → ~9 h A100 | ~1.6–1.8B tokens |
| Kaggle GPU | 30 h/week, T4×2 | ~2.4B tokens/week |
| Colab free | a few T4 hours, unreliable | marginal |
| OVH | $200 credit, GPU jobs 402 | blocked |

So: **Modal (~1.8B) + one week of Kaggle (~2.4B) + a second Kaggle week
(~1.8B) ≈ 6B in roughly two weeks of wall clock**, provided Kaggle sessions
run ~10 h and checkpoints survive between sessions.

If Kaggle exposes only one T4, the free path is ~5 weeks and not worth it;
DDP on 2× T4 is the make-or-break detail.

## Why resume works

`research/train_dense_lm.py` checkpoints atomically and stores:

- model state and step;
- optimizer and GradScaler state;
- sampler epoch/index/RNG;
- Torch RNG;
- total schedule length.

`--resume` restores all of it. `--save-every 200` bounds lost work to ~10 min.
The checkpoint is ~3.4 GB (fp32 weights + Adam state), small enough for Kaggle
kernel output (20 GB limit) and HF.

## Staged plan

1. **Kaggle smoke** (`kaggle/smoke`): confirm 2× T4, CUDA, disk, quota.
2. **DDP wrapper**: `CheckpointedLM` + `torchrun --nproc_per_node=2`; rank-0
   saves and logs. Single-GPU trainer stays the reference.
3. **Session 1**: fresh start, 10 h, `--steps 183105`, `--save-every 200`,
   output `/kaggle/working/ckpt/model.pt`. Corpus v6 is now public on HF
   (`byjameson/atom-zero-corpus-v6`, 12 GB), so no token is needed.
4. **Session 2+**: alternate two private Kaggle kernels (A→B→A); each mounts
   the previous kernel's output via `kernel_sources`, copies `model.pt`, and
   resumes. Old versions are pruned if storage becomes a problem.
5. **Modal top-up**: after the v4 gate/evals, spend at most ~$8–10 of the
   remaining credit on a 4 h A100 chunk; keep ~$3 reserve.
6. **Gate at 6B**: validation loss vs 4.1.0, then SFT and the usual
   copy/drift/safety gates. The base run alone is not a release.

## Risks

- T4×2 may not be available or DDP may not initialize; then the free path is
  too slow and OVH remains the answer.
- Kaggle 12 h session cap and 30 h/week quota; schedule two sessions per week.
- Kernel-output chaining must be tested before the first long run; otherwise
  the checkpoint is stranded in a dead session.
- 6B from scratch still needs SFT; budget a few A100 hours for that later.

## Decision

Start the free staged run now; keep the OVH ticket open as the fast path.
Do not claim a 6B model until `model.pt` reaches step 183105 and the SFT gate
passes.

## 2026-12-02 result

- Smoke kernel pushed, status stayed `KernelWorkerStatus.QUEUED` for ~40 min;
  no GPU worker and no `nvidia-smi` output.
- 2×T4 availability is therefore unproven; the DDP wrapper and session 1 were
  **not** started.
- 6B stays blocked on OVH. Revisit the free path only if Kaggle assigns a GPU
  or the quota is confirmed.
