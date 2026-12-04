# 6B pretrain on free GPUs — feasibility and staged plan

Status 2026-12-03 02:00: **overnight shutdown.** The 1.5B v6 pretrain was
stopped cleanly at step 25,851 / 45,777; the last committed checkpoint is
`/models/atom-zero-300m-v6-1p5b/model.pt` (save at 25,500). Resume with
`research/modal_pretrain_v6.py --gpu a100` (the script uses `--resume`).
The 6B Kaggle session `atom-zero-v6-6b-a` is **RUNNING in the cloud** and
continues after the PC shutdown; it writes `ckpt/model.pt` every 200 steps.
Session B is prepared at `kaggle/v6_6b_b`. Colab Pro (`gokhancava@gmail.com`)
has a verified **Tesla T4 15 GB** runtime; A100 falls back to T4 when busy.

At ~73 h on 2×T4, 6B needs about **two 45 h cycles**; it cannot finish in one
week on this quota.

## 2026-12-04 — can the 6B run be parallelized?

Not the same sequential run. The chain is one cosine-schedule trajectory:
two disconnected Kaggle kernels either duplicate the same steps or diverge
into branches that must be averaged (a different model), and this account
currently runs one GPU session at a time — the dense eval sits `QUEUED`
behind session D. A second Kaggle account can run evals/SFT in parallel,
but it cannot merge into the main 6B trajectory.

What actually shortens wall-clock:

- **Faster GPU per step.** The Modal 1.5B run measured **126,207 tok/s** on
  one A100. The remaining 5.58B tokens would take **~12.3 h ≈ $27** at
  $2.19/h (A100-40GB). Modal's Dec 1–31 cycle is **97% used** ($29.04 of
  $30.00; $0.96 left), so this needs the next monthly credit (2027-01-01)
  or a fresh workspace. It is the single biggest lever.
- **OVH A100.** The $200 credit is still blocked by **402 Payment Required**
  (ticket `CS17285984`). If support unblocks it, the same 12–14 h at
  $3.35/h (~$40) fits easily inside the credit.
- **Vast.** $2.89 buys ~2 h of A100 (~0.7B tokens), and the 3.4GB checkpoint
  transfer each way eats into that. Keep it for short evals, not the chain.
- **Host / Colab.** The host is an RTX 3050 6GB laptop (slower than 2×T4);
  Colab Pro A100 is demand-based and currently falls back to T4. Neither is
  a pretrain speedup.
- **Throughput.** 2×T4 batch 16 / accum 2 measures ~12.3k steady (~15% MFU).
  `colab/speed_probe_t4.py` tests batch 32 / accum 1 and causal SDPA on a T4;
  apply a change to session E only if it wins at the same 32,768
  tokens/step.

The C checkpoint upload to `byjameson/atom-zero-6b-v6-ckpt` first failed with
a Rust `MemoryError` under Xet. Disabling Xet makes the legacy LFS uploader
stream the 3.4GB file (measured ~2.4MB/s) instead of buffering it; the fix is
in `scripts/hf_upload_6b_checkpoint.py`. That checkpoint is the transfer
point for any faster GPU.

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
| Colab Pro (active) | T4 15 GB verified; A100 demand-based | a few T4 hours/day |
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

## OVH status 2026-12-03 (updated)

- Ticket **CS17285984** (`AI Training GPU quota: 402 Payment Required`) was
  the original blocker.
- **Quota now appears open:** the AI Notebooks create page lists the GPU
  flavors and selecting **a100-1-gpu ($3.35/h)** no longer shows the
  “quota exceeded” alert. The user confirmed OVH may be used when needed.
  No OVH instance has been created yet; creation is the remaining check.
- **6B cost math on one A100-40GB:** 183,105 steps × 32,768 tokens; at the
  measured Modal 56k tok/s this is ~29.8 h. At $3.35/h that is **~$100**
  (33 h / $111 if it holds 50k tok/s; 37 h / $124 at 45k). Setup/restart
  overhead of 10% keeps it **under $150**, i.e. inside the $200 credit.
- **Persistence requirement:** use an OVH block volume (or equivalent) for
  `ckpt/model.pt`; do not rely on the notebook disk. The 6B job should resume
  from the last committed checkpoint after any restart.
- **Launch gate:** start the 6B OVH run only after the 1.5B final bpb clears
  **1.4738**; the 1.5B run is the recipe de-risk, so a failed final eval must
  not burn $100 of OVH credit.
- **Launch script:** `scripts/ovh_v6_6b.sh` (bash syntax checked on the VM).
  Set `CKPT_DIR` to the mounted persistent volume and run it inside an
  A100-40GB OVH notebook/job; it downloads the 12 GB corpus, verifies its
  size, and resumes from `$CKPT_DIR/model.pt`.
- **Colab Pro is active on `gokhancava@gmail.com`** (corrected 2026-12-03).
  The earlier CPU-only check was made on the wrong Google account. The
  current runtime is a **Tesla T4 15 GB** (`nvidia-smi` verified, CUDA 13.0).
  Requesting A100 shows “The selected GPU type was not available. You are now
  connected to a T4.” A100 is demand-based on Pro; keep T4 as the reliable
  fallback.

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

## 2026-12-03 Kaggle 6B session A result — invalid (NaN)

- `gkhanava/atom-zero-v6-6b-a` finished **COMPLETE** after **37,928.6 s**
  (10.5 h) on **2×T4**, output 6.9 GB.
- It reached **step 11,651** (382M tokens, ~10.4k tok/s) but **diverged at
  step 10,000**: `{"step": 10000, "val_loss": NaN}` and every logged loss
  after that is `NaN`. The saved checkpoint is unusable.
- Likely cause: the manual-gradient DDP path averaged gradients **after**
  `scaler.unscale_`, so one rank could skip an inf step while the other
  stepped, diverging the shards. Fixed in `research/train_dense_lm.py` by
  averaging the **scaled** gradients before unscaling.
- Session B stays unpushed until the fix is validated; do not resume from
  A's checkpoint. The 6B path remains ~179 h on 2×T4 even without NaN.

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
  `nvidia-smi`) on the wrong Google account; the runtime dialog had no GPU
  accelerator. (Corrected 2026-12-03: Pro is active on `gokhancava@gmail.com`;
  **Tesla T4 15 GB verified**.) That session was terminated; no long job runs.
- Kaggle home showed no active events after the smoke kernel was deleted.
- Adapters are staged privately in
  `byjameson/atom-zero-coding-portfolio` (private HF, 14 files).
- **Session B prepared:** `kaggle/v6_6b_b` mirrors A with
  `kernel_sources: ["gkhanava/atom-zero-v6-6b-a"]`; it will mount A's output
  checkpoint and resume. Push it only after A completes and its checkpoint is
  verified.
- 6B stays blocked until a GPU worker is assigned. Revisit when a Kaggle
  GPU session or the OVH quota is available.
