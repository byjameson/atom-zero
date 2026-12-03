# 6B pretrain on free GPUs — feasibility and staged plan

Status 2026-12-03 02:00: **overnight shutdown.** The 1.5B v6 pretrain was
stopped cleanly at step 25,851 / 45,777; the last committed checkpoint is
`/models/atom-zero-300m-v6-1p5b/model.pt` (save at 25,500). Resume with
`research/modal_pretrain_v6.py --gpu a100` (the script uses `--resume`).
The 6B Kaggle session `atom-zero-v6-6b-a` is **RUNNING in the cloud** and
continues after the PC shutdown; it writes `ckpt/model.pt` every 200 steps.
Session B is prepared at `kaggle/v6_6b_b`. No Colab sessions.

At ~73 h on 2×T4, 6B needs about **two 45 h cycles**; it cannot finish in one
week on this quota.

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

## OVH status 2026-12-03

- Ticket **CS17285984** (`AI Training GPU quota: 402 Payment Required`,
  created 02/12/2026) is still **Open** in the account's recent-tickets
  widget; no reply.
- AI Notebooks → Create a notebook with **ai1-1-gpu** selected shows the
  alert **“quota exceeded, please contact us”**. The GPU flavors are listed
  (a100-1-gpu $3.35/h, ai1-1-gpu $2.16/h, l4-1-gpu $0.91/h, …) but creation
  is still quota-blocked.
- No instance was created, so no OVH charge. CPU notebooks remain available;
  GPU waits on OVH support/quota.
- **Colab (same check):** Runtime → Change runtime type still offers only
  Python 3 / R / Julia + High-RAM; there is **no T4/A100 accelerator**. A100
  is behind the paid “Upgrade to Google AI Ultra”. No Colab session was left
  running.

## 2026-12-03 status

- 1.5B v6 at **step 18,801 / 45,777** (616.1M tokens, 41.1%); loss 2.40–2.55,
  ~56.3k tok/s; ETA ~4.2 h.
- Modal credit remaining: **$11.12**; the rest of the run needs ~$9.4. **No
  more interim evals**; only the final eval after completion.
- 6B Kaggle session still **RUNNING**; checkpoint verification at completion.
- One-step v6 SFT smoke passed; full SFT waits for the final base. The full
  1000-step SFT may need the next Modal credit cycle or a free Kaggle session
  because the remaining credit is reserved for the base run + final eval.
- 4.1.0 general path bpb reference remains 1.4738; latest interim v6 bpb
  1.3099 at 491.5M tokens (11.1% better).

## 2026-12-02 Kaggle 2×T4 path

- The Kaggle GPU smoke completed on **2× Tesla T4** (`cuda True count 2`).
- A 20-step DDP smoke trained the 300M model with `torchrun --nproc_per_node=2`,
  saved a **3.44 GB** checkpoint, and measured **9,343 tok/s**.
- The first **6B staged session** `gkhanava/atom-zero-v6-6b-a` left
  `QUEUED` and is **RUNNING** on 2×T4: 10.5 h, batch 8 / accum 4 per rank,
  save every 200 steps, DDP, resume. Checkpoints are written to
  `/kaggle/working/ckpt/model.pt`; the output is committed when the version
  completes.
- At 9.3k tok/s, 6B is ~179 h, so the 45 h/week quota needs ~4 sessions. The
  checkpoint is the unit of progress.

## 2026-12-02 1.5B v6 de-risk run (running)

- **Interim eval:** at 114.7M tokens the v6 base bpb was **1.5126**; at
  **163.8M tokens it crossed below the 4.1.0 general path**; at **491.5M
  tokens (32.8% of budget) it is 1.30986, 11.1% better than 1.4738** on the
  same 64 v6 held-out chunks. The 4.1.0 general path is an SFT path, not a
  clean base; the final 1.5B checkpoint is the real gate.
- Reference repo: `byjameson/atom-zero-300m-base-ref` (public; the 4.1.0
  general path, an SFT path rather than a clean base).
- Eval app: `research/modal_eval_v6.py` (tokenizers + HF reference).
- GPU: Modal **A100-40GB**, batch 32 / grad-accum 2, gradient checkpointing
  off.
- Benchmark: **59,014 tok/s** (10 optimizer steps); the run is holding
  ~53–54k tok/s.
- Schedule: **45,777 steps × 32,768 tokens = 1.500B tokens** with a cosine
  schedule ending at the budget.
- ETA ~7.7 h; estimated cost ~**$17.0** of the $18.24 Modal credit.
- Checkpoint: `/models/atom-zero-300m-v6-1p5b`; log `train_log.jsonl`.
- This is the corpus de-risking run, not the 6B run. 6B remains pending on OVH
  quota or a Kaggle GPU worker.

## 2026-12-02 result

- Kaggle quota confirmed: **45 h** GPU + Colab, **0 used**, phone verified.
- Batch smoke kernel (version 2) stayed `QUEUED`; no GPU worker.
- Interactive Kaggle notebook had **GPU T4 x2 selected**, but the session
  stayed “Starting”; the smoke kernel was then deleted and the tab closed.
- Colab browser runtime connected **CPU only** (`cuda False`, no
  `nvidia-smi`); the runtime dialog has no GPU accelerator. The Colab session
  was terminated from “Manage sessions”; no active Colab sessions remain.
- Kaggle home showed no active events after the smoke kernel was deleted.
- Adapters are staged privately in
  `byjameson/atom-zero-coding-portfolio` (private HF, 14 files).
- **Session B prepared:** `kaggle/v6_6b_b` mirrors A with
  `kernel_sources: ["gkhanava/atom-zero-v6-6b-a"]`; it will mount A's output
  checkpoint and resume. Push it only after A completes and its checkpoint is
  verified.
- 6B stays blocked until a GPU worker is assigned. Revisit when a Kaggle
  GPU session or the OVH quota is available.
