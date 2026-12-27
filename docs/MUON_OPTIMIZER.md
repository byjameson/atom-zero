# Opt-in Muon optimizer for dense LM pretraining

Status: implemented on branch `research/muon-optimizer` (module
`src/atomzero/muon.py`, trainer flags in `research/train_dense_lm.py`, tests in
`tests/test_muon_optimizer.py`). **Research-only, opt-in**: the default
`--optimizer adamw` path is unchanged and bit-identical. No GPU/Lium run has
been launched for this change yet; the 63M protocol below is a proposal.

## Why

Muon updates 2D hidden weight matrices with a momentum+Nesterov gradient that
is orthogonalized (its singular values pushed towards 1) by a few
Newton-Schulz iterations. Orthogonalized updates reduce the update
anisotropy/conditioning problem of AdamW on hidden matrices and, per the Muon
/ modded-nanogpt evidence, improve loss at matched tokens (typically reported
as roughly 1.3-2x token-efficiency gains on small/medium transformer
pretraining). Those numbers are prior evidence, not a result of this repo; the
63M ablation protocol below is how we would test it locally on frozen data.

Embeddings, the output head, LayerNorm parameters and all biases/1D parameters
stay on AdamW, where adaptive per-coordinate scaling is still useful.

## Algorithm

Source: `src/atomzero/muon.py`.

### Parameter routing

`is_muon_parameter(name, param)` sends a parameter to Muon iff it is 2D and its
module path does not contain `tok`, `pos`, `head`, `embed` or `embedding`.
For `TransformerLM` this means:

| Muon (2D hidden matrices) | AdamW (everything else) |
|---|---|
| `blocks.*.attn.in_proj_weight` | `tok.weight` (embedding, tied with `head.weight`) |
| `blocks.*.attn.out_proj.weight` | `pos.weight` |
| `blocks.*.mlp.0.weight` | `blocks.*.attn.in_proj_bias`, `out_proj.bias` |
| `blocks.*.mlp.2.weight` | `blocks.*.ln1.*`, `ln2.*`, final `ln.*` |
| | `blocks.*.mlp.0.bias`, `blocks.*.mlp.2.bias` |

With the opt-in modern block (`--modern-block`), the same rule routes the
SwiGLU `gate_proj`/`up_proj`/`down_proj` matrices and the 2D
`attn_gate.weight` projection to Muon (intentional; see
`docs/MODERN_MUON_COMBO.md`), while `tok.weight`, RMSNorm/QK-norm scales, all
biases, and the scalar `value_gate` stay on AdamW.

The trainer builds two param groups via `build_optimizer`: a Muon group
(`use_muon=True`, `lr=--muon-lr`) and an AdamW group (`use_muon=False`,
`lr=--lr`, betas `(0.9, 0.95)`, weight decay `0.1`). Both groups follow the
same warmup+cosine shape: AdamW uses `lr_at(step, total, --lr, warmup)`, Muon
uses `lr_at(step, total, --muon-lr, warmup)`.

### Muon update per 2D parameter

For gradient `g` and momentum buffer `buf` (initialized to zeros, stored in
parameter dtype; one buffer per Muon parameter):

```text
buf <- momentum * buf + (1 - momentum) * g       # torch lerp_
upd  = (1 - momentum) * g + momentum * buf       # Nesterov (default on)
```

If `--muon-no-nesterov`, `upd = buf` instead.

Newton-Schulz orthogonalization (`newton_schulz_orthogonalize`, `ns_steps`
default 5):

```text
X = upd.float()
if rows > cols: X = X.T                           # iterate on the smaller dim
X = X / (||X||_F + 1e-7)
repeat ns_steps times, with A = X @ X.T:
    A <- b*A + c*(A @ A)
    X <- a*X + A @ X
if transposed: X = X.T
return X.to(upd.dtype)
```

with the standard quintic coefficients `a=3.4445`, `b=-4.7750`, `c=2.0315`
(Keller Jordan Muon / modded-nanogpt). Computation is in float32 even when the
gradient/parameters are lower precision.

Update scaling (`--muon-scale`, documented in `muon_update_scale`):

- `standard` (default): multiply by `max(1, rows / cols) ** 0.5`, the Keller
  Jordan Muon shape scaling. For a 768-dim matrix the orthogonalized update has
  per-element RMS around `1/sqrt(cols) ~ 0.02-0.036`, so `--muon-lr 0.02` gives
  an elementwise step size comparable to AdamW at `--lr 3e-4..6e-4`.
- `rms`: multiply by `0.2 * max(rows, cols) ** 0.5` (Moonshot AI /
  modded-nanogpt RMS-matched scaling). The orthogonalized update then has
  per-element RMS about `0.2` independent of shape, so `--muon-lr` can be
  picked on the AdamW learning-rate scale (e.g. `0.2 * adamw_lr` as a starting
  point).

Decoupled weight decay, then the step:

```text
p <- p * (1 - lr * weight_decay) - lr * upd
```

Muon weight decay defaults to the AdamW `weight_decay=0.1`; override with
`--muon-wd` (e.g. `0.0` to match modded-nanogpt's zero-decay recipes).

### AdamW for all other parameters

`MuonAdamW` implements standard decoupled AdamW internally for its AdamW group
(identical equations to `torch.optim.AdamW`: `p *= 1 - lr*wd`, EMA of gradient
and squared gradient with bias correction, `eps=1e-8`). A 1D parameter placed
into a Muon group by hand falls back to this AdamW rule; parameters with
`grad is None` are skipped without touching state. Sparse gradients are not
supported by the Muon path.

## CLI flags

`research/train_dense_lm.py`:

| flag | default | meaning |
|---|---|---|
| `--optimizer adamw\|muon` | `adamw` | optimizer selection; `adamw` keeps the exact old path |
| `--muon-lr` | `0.02` | Muon base learning rate (schedule-shaped, before shape scaling) |
| `--muon-momentum` | `0.95` | Muon momentum coefficient (must be in `[0, 1)`) |
| `--muon-ns-steps` | `5` | Newton-Schulz iterations (`>= 1`) |
| `--muon-wd` | unset -> `0.1` | decoupled weight decay for Muon params |
| `--muon-scale standard\|rms` | `standard` | shape scaling convention (see above) |
| `--muon-no-nesterov` | off | disable Nesterov momentum |

Example opt-in 63M run (same architecture/batch/tokens as the AdamW arm).
Run from the repo root with `PYTHONPATH=src` (bash) or
`$env:PYTHONPATH="$PWD\src"` (PowerShell), or `python -m pip install -e .`,
because a stale site-packages `atomzero` may not contain `atomzero.muon`:

```bash
PYTHONPATH=src python research/train_dense_lm.py \
  --corpus data/scratch_corpus_v6/tokens.bin \
  --out checkpoints/atom-zero-63m-muon \
  --dim 768 --layers 8 --heads 12 --ff 3072 --seq 512 \
  --batch 32 --grad-accum 8 --steps 45777 --lr 6e-4 --warmup 16 \
  --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 \
  --save-every 500 --log-every 20 --val-every 500 --resume
```

### Checkpoints and resume

Saved `model.pt` also carries `optimizer_name` (`"adamw"` or `"muon"`) and
`optimizer_config` with the actual live optimizer param-group hyperparameters
(Muon flags plus AdamW betas/eps/weight decay; for Muon, `muon_wd` is the
effective value, `0.1` when `--muon-wd` is unset). The optimizer state is the
usual `state_dict` (Muon params have one `momentum_buffer`; AdamW params have
`exp_avg`/`exp_avg_sq`), so a Muon checkpoint round-trips through
`torch.save`/`load` and `--resume` restores buffers and param-group
hyperparameters.

`--resume` validates before loading any state and aborts on mismatch of:
- the full model config (size, `max_seq`/`--seq`, `--causal-sdpa`, modern
  flags, logit softcap);
- `optimizer_name` vs `--optimizer`;
- saved `base_lr`, `warmup`, and `optimizer_config` (`muon_lr`, momentum,
  NS steps, Nesterov, `muon_wd`, scale, betas, eps, weight decay) vs the
  current CLI;
- the saved optimizer param-group hyperparameters (what `load_state_dict`
  would restore) vs the current CLI.

Pass the same model, `--optimizer`, `--lr`, `--warmup`, and `--muon-*` flags
on resume. Old checkpoints without `optimizer_name` are treated as legacy
AdamW, old configs without modern keys default to the legacy architecture, and
old Muon metadata with `muon_wd=null` normalizes to `0.1` (missing metadata
fields are skipped for backward compatibility). `--init` (fresh optimizer from
a weight checkpoint) is allowed across optimizers for warm-start comparisons;
it checks the path exists and logs an `init_architecture_mismatch` warning if
configs differ. `--resume` on an empty output directory logs
`no_checkpoint` and starts fresh as before.

## Expected convergence benefit

Prior Muon/modded-nanogpt reports on small-to-medium dense transformers show
equal-token validation loss lower than tuned AdamW, often equivalent to
~1.3-2x more tokens, with the largest gains on hidden matrix quality and
sometimes a smaller effect at very small scale or after cosine decay. This is
not guaranteed for the 63M Atom Zero corpus; the point of the ablation is to
measure it against the existing AdamW baseline. The equal-token and
equal-wall-clock arms are separated below because Muon's extra optimizer work
could trade some throughput for token efficiency.

## Memory and compute overhead

At the 63M configuration (8 layers, dim 768, 12 heads, FF 3072, vocab 8192,
seq 512; ~63.4M params):

- **Optimizer memory/checkpoint size drops.** ~56.6M params (~89%) are Muon
  and keep one fp32 momentum buffer instead of AdamW's two (`exp_avg`,
  `exp_avg_sq`): ~226 MB vs ~453 MB. The remaining ~6.8M AdamW params keep
  two buffers (~54 MB). Optimizer state is ~280 MB vs ~507 MB, so total fp32
  checkpoint size drops from ~760 MB to ~530 MB (roughly -30%). Peak VRAM
  drops by a similar amount because optimizer state is per-parameter and does
  not depend on batch/seq.
- **Compute overhead is small.** Each Newton-Schulz iteration does
  `X @ X.T`, `A @ A`, and `(bA + cA^2) @ X` on the smaller-dimension square.
  For the 63M model, 5 NS steps across all 8 layers' four hidden matrices cost
  roughly ~1 TFLOP per optimizer step (dominated by the 768x3072 MLP and
  768x2304 QKV matrices). At 131,072 tokens/step the training forward+backward
  is ~50 TFLOP (`6*N*tokens`), so Muon adds on the order of ~2% FLOPs.
  Expect a small single-digit percent throughput cost on a 4090/A100-class
  GPU (measure it; the ablation records `tok_s`), and proportionally more if
  NS runs on a CPU/slow-matrix path.
- **Numerics.** NS runs in float32; updates are applied in parameter dtype.
  Gradient clipping and `GradScaler` are unchanged and still run before the
  optimizer step; overflow skips still skip the whole step. Under DDP every
  rank sees the averaged gradient and applies the same deterministic update.

## Proposed 63M ablation protocol

Architecture fixed to the existing 63M dense config: `TransformerLM(8192,
dim=768, layers=8, heads=12, ff=3072, max_seq=512)`, batch 32 x grad-accum 8 x
seq 512 = **131,072 tokens/optimizer step**, gradient checkpointing as in
`scripts/vastai/vast_run_63m.sh`, same corpus and held-out 64 validation
chunks (`--val-every`), same tokenizer/vocab. Keep seeds, sampler order, data,
init, schedule shape and total tokens identical within each pair; the only
difference is `--optimizer` and its hyperparameters. Log and archive
checkpoints/hashes and the `train_log.jsonl` rows for every arm.

### Stage 0 — smoke and throughput (must pass first)

1. Local: `python -m pytest -q tests/test_muon_optimizer.py` plus a short
   save/resume round-trip on the target GPU with `--optimizer muon`, verifying
   optimizer metadata and bitwise-identical continuation for AdamW.
2. 63M smoke on one GPU: ~50-100 steps each for AdamW and Muon at the 63M
   config, confirm finite losses, no OOM, `tok_s` in the log, and `--resume`
   from a Muon checkpoint continues at the same step/buffers.
3. Measure steady-state `tok_s` for both arms at the same batch/accum; this is
   the conversion factor for the equal-wall-clock arm.

### Stage 1 — small-budget learning-rate screen (optional but recommended)

Use `data/scratch_corpus_v2` or a fixed 200M-token slice of v6, 1,526 steps =
200M tokens (about the 22-minute 4090 Pass in `SCALING_PLAN.md`), 1 seed:

- AdamW: `--lr` in `{3e-4, 6e-4}`.
- Muon: `--muon-lr` in `{0.01, 0.02, 0.04}` with `--muon-scale standard`
  (optionally `rms` with `--muon-lr` near `0.2 * lr`), `--muon-momentum 0.95`,
  `--muon-ns-steps 5`, `--muon-wd 0.1`.
- Pick the best validation loss in each family at the fixed 200M-token budget
  and freeze those hyperparameters for Stage 2. Record all runs, not only the
  winners.

### Stage 2 — equal-token primary comparison

- Full 63M scale on `data/scratch_corpus_v6/tokens.bin` (6B tokens): 45,777
  steps x 131,072 = **6.0B tokens** per run, or the same protocol at a smaller
  frozen budget (e.g. 1,526 steps = 200M tokens) if GPU time is limited.
- Arms: frozen best AdamW vs frozen best Muon, same seed(s), same
  `--steps`, `--warmup`, schedule, and corpus chunk stream. Run 3 seeds
  (e.g. `2026, 2027, 2028`) if budget allows; 2 seeds is the minimum for a
  directional screen.
- Primary metric: validation loss (64 held-out chunks) at equal tokens,
  compared at intermediate checkpoints (e.g. 25/50/75/100% of budget) and at
  the final step. Pre-register the gate before launching, e.g. Muon must have
  lower mean final val loss than AdamW by at least **0.02 nats** at equal
  tokens and win on at least 2 of 3 seeds with all runs finite and no
  non-finite train/val abort. Also report per-seed deltas, train loss, and the
  fraction of parameters in each optimizer group.

### Stage 3 — equal-wall-clock comparison

The equal-token win only matters if it survives the optimizer overhead.

- Convert Stage 0/2 measured steady `tok_s`: if AdamW runs `S_adam` steps in
  wall time `T` and Muon sustains `tok_s_muon`, set Muon's budget to
  `S_muon = floor(S_adam * tok_s_muon / tok_s_adam)` steps for the same GPU
  wall-clock `T` (equivalently, run each arm for the same fixed hours and
  record the tokens each reached). Use the same corpus/seed/init and the same
  validation chunks.
- Compare final validation loss **and** tokens seen at equal wall-clock. Gate:
  Muon must not be worse than AdamW at equal wall-clock beyond seed noise
  (suggested: mean Muon val loss <= AdamW + 0.005 nats), and its equal-token
  gain must exceed any measured throughput penalty. Report the measured
  tokens/s ratio so the trade-off is explicit.

### Reporting and decision

Record a result doc (e.g. `docs/RESULT_MUON_63M.md`) with commit hash,
architecture/config, corpus hash and size, seeds, exact commands, optimizer
metadata from each checkpoint, `tok_s` and elapsed seconds, val loss at each
checkpoint/token milestone, and pass/fail against the pre-registered gates.
Until those gates pass on frozen data, make no token-efficiency or release
claim; do not replace the AdamW 63M base. If Muon passes, the follow-up is a
fresh SFT/eval of a Muon-pretrained base before any product change.
