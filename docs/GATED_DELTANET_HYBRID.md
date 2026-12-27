# Gated DeltaNet hybrid architecture (opt-in)

Status: **research candidate, local-only, default dense path unchanged.**
No training screen has been launched yet. This document records the design,
equations, flags, parameter counts, local microbenchmark numbers and a proposed
63M equal-token dense-vs-hybrid screen.

## Motivation

The dense `TransformerLM` block uses full causal self-attention at every layer.
A Gated DeltaNet layer (Yang et al., "Gated Delta Networks: Improving Mamba2
with the Delta Rule", 2024/2025) keeps a fixed-size per-head matrix memory with
input-dependent decay and a delta-rule write gate. Interleaving it with a few
full-attention layers follows modern long-context hybrid designs (e.g.
Qwen3-Next-style 3:1 linear:full schedules) and reduces the number of
quadratic-attention layers while keeping periodic exact recall layers.

This change is **opt-in**: with no flags, `TransformerLM` builds exactly the
old dense module tree with the same initialization order, state-dict keys and
logits. The historical tiny-model seed-7 reference was checked byte-for-byte
(state hash and output hash matched before/after the change).

## Files

| file | role |
|---|---|
| `src/atomzero/gated_deltanet.py` | new `GatedDeltaNet` module, `RMSNorm`, exact chunkwise and recurrent gated delta-rule kernels |
| `src/atomzero/transformer.py` | `GatedDeltaNetBlock`, `resolve_layer_schedule`, `parse_hybrid_layers`, opt-in `TransformerLM` args, `from_config` / `architecture_config` |
| `research/train_dense_lm.py` | new flags, hybrid model construction, architecture config saved in checkpoints |
| `research/eval_dense.py`, `research/eval_pretrain.py`, `research/sample_dense.py` | load model via `TransformerLM.from_config(cfg)` so hybrid configs roundtrip |
| `research/verify_6b_checkpoint.py`, `research/dense_proposer.py`, `src/atomzero/chat_server.py`, `src/atomzero/chat_human.py`, `research/chat_human.py`, `research/adapter_runtime.py` | checkpoint loaders use `from_config`; old dense configs still load as dense |
| `research/bench_gated_deltanet.py` | reproducible layer throughput benchmark |
| `tests/test_gated_deltanet_hybrid.py` | causality, chunk/recurrent equivalence, gradient/NaN, schedule/params, dense invariance, checkpoint roundtrip/eval loader tests |

## Equations

Per batch item and per head, with memory `H_t in R^{d_k x d_v}`:

```
g_t      = a_proj(x_t) + decay_bias
log a_t  = -softplus(g_t)                    # a_t = sigmoid(-g_t) in (0, 1)
b_t      = sigmoid(b_proj(x_t) + beta_bias)  # beta_t in (0, 1)
q_t      = l2norm(q_raw_t), k_t = l2norm(k_raw_t)

H_t = a_t * (I - b_t * k_t k_t^T) H_{t-1} + b_t * k_t v_t^T
o_t = H_t^T q_t

y_t = RMSNorm(o_t) * SiLU(z_proj(x_t))
out = out_proj(y_t)
```

`q_raw, k_raw, v` come from one `in_proj(x)` followed by a **causal depthwise
convolution** (`kernel_size=4`, left padded) and SiLU. `decay_bias` is a
per-head learnable parameter initialized to `-4.0`, so the initial decay is
`a_t = sigmoid(4) ~= 0.982` per token (a ~55-token memory horizon) rather than
a very short horizon at `a_t = 0.5`. `beta_bias` is initialized to zero.

### Chunkwise-parallel training path

Within a chunk of length `L`, let `G_t = prod_{j<=t} a_j` and
`r_{t,i} = G_t / G_i = exp(logG_t - logG_i)` for `i <= t`. Unrolling the
recurrence gives the unit-lower-triangular system:

```
(I + M) W = diag(b) (V - diag(G) K H_prev)
M_{t,i}   = b_t * r_{t,i} * (k_t . k_i)     for i < t, else 0
O         = diag(G) (Q H_prev) + A W
A_{t,i}   = r_{t,i} * (q_t . k_i)           for i <= t, else 0
H_end     = G_{L-1} H_prev + K^T diag(r_{L-1,i}) W
```

The triangular solve uses `torch.linalg.solve_triangular` in float32. All
pairwise decays are `exp(non-positive) <= 1`, so the chunk path never divides
by a small cumulative product (no `1/G_i` underflow amplification). This path
is exact for any chunk size and works on partial final chunks.

The step-by-step `recurrent` path is kept as a reference/debug kernel. Tests
check output and gradient equivalence between both paths on short sequences.

### Simplifications vs. the paper / Qwen3-Next-style implementations

* `a_t` and `b_t` are scalar per head per token (input-dependent), not
  per-channel vector gates.
* `q` and `k` are L2-normalized per head, as in the paper; no extra
  `1/sqrt(d_k)` scale is applied after normalization.
* No Gated Value Attention / grouped value heads, no attention sink, no fused
  Triton kernels, and no inference state cache.
* Key and value head dimensions are equal (`head_dim = dim // heads`).
* The short causal convolution and SiLU output gate are included; set
  `--linear-attn-conv-kernel 1` to disable the convolution (a depthwise 1x1
  projection remains).
* Linear-attention layers ignore the additive `mask` argument (they are
  causal by construction). Full-attention layers are unchanged.

## Flags

`research/train_dense_lm.py`:

| flag | default | meaning |
|---|---|---|
| `--linear-attn-ratio` / `--hybrid-ratio` | `0.0` | fraction of layers replaced by Gated DeltaNet; `0.0` = unchanged dense, `0.75` = 3:1 hybrid with every 4th layer full attention |
| `--hybrid-layers` | `""` | explicit schedule, e.g. `L,L,L,F`, `LLLF`, or `linear,full`; overrides ratio; must have exactly `--layers` tokens (`L` = linear GDN, `F` = full attention) |
| `--linear-attn-impl` | `chunk` | `chunk` (training path) or `recurrent` (step-by-step reference) |
| `--linear-attn-chunk-size` | `64` | chunk length for the chunkwise path |
| `--linear-attn-conv-kernel` | `4` | causal depthwise short-conv kernel size; `1` disables the conv |

Schedule placement rule for ratios: full-attention layers are spread evenly
with the last layer always full when `0 < n_linear < layers`. For example:

* 8 layers, ratio `0.75` -> `L,L,L,F,L,L,L,F` (full at 0-based indices 3, 7).
* 8 layers, ratio `0.5` -> `L,F,L,F,L,F,L,F`.
* ratio `0` -> all full (dense); ratio `1` -> all linear.

`TransformerLM` accepts the same options as keyword args:
`linear_attn_ratio`, `hybrid_layers`, `linear_attn_impl`,
`linear_attn_chunk_size`, `linear_attn_conv_kernel`.

Checkpoints save config through `model.architecture_config()` including
`linear_attn_ratio`, `hybrid_layers`, `linear_attn_impl`,
`linear_attn_chunk_size`, `linear_attn_conv_kernel`, `layer_types` and
`causal_sdpa`. `TransformerLM.from_config(cfg)` rebuilds the model; old dense
configs without hybrid keys load as all-full dense.

## Parameter counts

63M dense configuration (`vocab=8192, dim=768, layers=8, heads=12, ff=3072,
max_seq=512`, tied embeddings):

| variant | layer types | parameters |
|---|---|---:|
| dense (default) | `F,F,F,F,F,F,F,F` | 63,389,184 |
| hybrid ratio 0.75 | `L,L,L,F,L,L,L,F` | 67,089,936 (+3,700,752 / +5.84%) |
| hybrid ratio 0.5 | `L,F,L,F,L,F,L,F` | 65,856,352 (+2,467,168 / +3.89%) |
| all linear | `L,L,L,L,L,L,L,L` | 68,323,520 (+4,934,336 / +7.78%) |

Per 768-dim layer (MLP + two LayerNorms shared by both block types =
4,725,504 params):

| mixer | params | total block |
|---|---:|---:|
| dense `nn.MultiheadAttention` | 2,362,368 | 7,087,872 |
| Gated DeltaNet (conv k=4) | 2,979,160 | 7,704,664 |

The Gated DeltaNet block has about 617k more parameters per layer than the
dense attention block in this implementation because it adds `z_proj`,
`a_proj`, `b_proj`, the short convolution and both gates on top of `in_proj`
and `out_proj`; the hybrid is therefore ~5.8% larger at ratio 0.75. It still
replaces full attention with a linear-time recurrence, which is the quantity
of interest for long-context compute/memory.

## Throughput notes (local microbenchmark)

Measured with `python research/bench_gated_deltanet.py` at the requested shape
`seq=512, batch=32, dim=768, heads=12` (16,384 tokens per iteration) on the
local RTX 3050 6 GB laptop GPU and CPU. Numbers are median of 3 iterations
(GPU) or 1 iteration (CPU), pure PyTorch, and are sanity checks only:

| device / dtype | mixer | fwd seconds | fwd tok/s | fwd+bwd seconds | fwd+bwd tok/s |
|---|---|---:|---:|---:|---:|
| CUDA fp32 | Gated DeltaNet chunk (C=64) | 0.0720 | 227,714 | 0.2625 | 62,408 |
| CUDA fp16 | Gated DeltaNet chunk (C=64) | 0.0567 | 289,215 | 0.2028 | 80,781 |
| CUDA fp32 | Gated DeltaNet recurrent | 0.5725 | 28,617 | 3.9282 | 4,171 |
| CUDA fp32 | full causal attention (`causal_sdpa`) | 0.0266 | 616,172 | 0.0837 | 195,700 |
| CUDA fp16 | full causal attention (`causal_sdpa`) | 0.0073 | 2,244,384 | 0.0290 | 565,160 |
| CPU fp32 | Gated DeltaNet chunk (C=64) | 4.2472 | 3,858 | 11.1948 | 1,464 |
| CPU fp32 | full causal attention (`causal_sdpa`) | 1.7211 | 9,520 | 4.9738 | 3,294 |

Chunk-size sweep on CUDA fp32 Gated DeltaNet forward at the same shape:
`C=16: 0.1272s`, `C=32: 0.0779s`, `C=64: 0.0724s`, `C=128: 0.0808s`; the
default `C=64` is near the local optimum.

Caveats on speed:

* At short `seq=512`, PyTorch's SDPA path is faster than this unfused
  chunkwise Gated DeltaNet implementation, especially on GPU with fp16 kernels.
  The expected advantage is scaling to longer sequences and fewer full-attn
  layers; it is **not** a claim that this pure-PyTorch kernel is faster at 512.
* The chunk path is `O(T * C)` attention/state work plus an `O(C^3)` batched
  triangular solve per chunk; it upcasts the recurrent core to float32, so
  fp16 training does not get mixed-precision matmul speed inside the kernel.
* A fused/tiled kernel (e.g. Triton/fla-style chunked delta rule) would be
  needed to match SDPA throughput. The recurrent path is ~8x slower on GPU and
  is only for equivalence tests/debugging.
* The model still uses learned absolute position embeddings capped at
  `max_seq` (512), so the hybrid does not by itself extend context beyond 512;
  full-attention layers also remain `O(T^2)` in sequence length.

## Proposed 63M screen (dense vs hybrid at equal tokens)

Pre-registered proposal only; **not run** in this change. Hold corpus, token
budget, optimizer, seed, batch/accumulation, sequence length and evaluation
windows fixed; vary only `--linear-attn-ratio`.

Config: `dim=768, layers=8, heads=12, ff=3072, seq=512`, tied embeddings.
Primary corpus: `data/scratch_corpus_v2/tokens.bin` (200,001,120 tokens).
Token budget: exactly 48,828 optimizer steps x (batch 1 x grad-accum 8) x
seq 512 = **199,999,488 tokens** (~1 epoch), same seed 2026. Add
`--causal-sdpa` to both arms so the dense arm uses the same fast kernel that
exists in the trainer.

```powershell
# Dense control (63,389,184 params)
python research/train_dense_lm.py --corpus data/scratch_corpus_v2/tokens.bin `
  --out checkpoints/screen_63m_dense --dim 768 --layers 8 --heads 12 `
  --ff 3072 --seq 512 --batch 1 --grad-accum 8 --steps 48828 `
  --lr 3e-4 --warmup 20 --seed 2026 --causal-sdpa --val-every 1000

# Hybrid 3:1 (67,089,936 params; schedule L,L,L,F,L,L,L,F)
python research/train_dense_lm.py --corpus data/scratch_corpus_v2/tokens.bin `
  --out checkpoints/screen_63m_hybrid75 --dim 768 --layers 8 --heads 12 `
  --ff 3072 --seq 512 --batch 1 --grad-accum 8 --steps 48828 `
  --lr 3e-4 --warmup 20 --seed 2026 --causal-sdpa --val-every 1000 `
  --linear-attn-ratio 0.75 --linear-attn-impl chunk --linear-attn-chunk-size 64
```

Evaluation commands on the same held-out split for both checkpoints:

```powershell
python research/eval_pretrain.py `
  --checkpoint checkpoints/screen_63m_dense `
  --checkpoint checkpoints/screen_63m_hybrid75 `
  --corpus data/scratch_corpus_v2/tokens.bin --windows 64 --seq 512

python research/eval_dense.py --checkpoint checkpoints/screen_63m_dense/model.pt `
  --corpus data/scratch_corpus_v2/tokens.bin --chunks 64
python research/eval_dense.py --checkpoint checkpoints/screen_63m_hybrid75/model.pt `
  --corpus data/scratch_corpus_v2/tokens.bin --chunks 64
```

Pre-registered readout / decision rule (proposal):

1. Both runs must finish with finite train/val loss and no NaN aborts; record
   exact step/token counts, wall time, tok/s and checkpoint hashes.
2. Primary metric: held-out `val_loss` / bpb at equal seen tokens (and at
   matched wall-clock only as a secondary efficiency readout).
3. Because the hybrid has 5.84% more parameters, also report the ratio-only
   secondary arm `--linear-attn-ratio 0.5` (65.86M, +3.89%) if the primary
   arm shows a signal; do not claim a win from loss alone without the
   held-out split and fixed seeds.
4. A promotion/long-context claim requires held-out loss advantage or
   equal-loss higher throughput on frozen data; otherwise record a negative
   result per the repo evidence discipline. No ASI/capability/release claim
   follows from this screen.
5. Only after a loss/throughput signal: test context beyond 512 by extending
   position handling (RoPE / NoPE) and adding an inference state cache.

## Verification

Local checks run in the research worktree:

* `python -m pytest -q tests/test_gated_deltanet_hybrid.py tests/test_transformer_causal.py tests/test_transformer_generate_penalty.py` -> 25 passed.
* Loader-inclusive targeted suite (new tests plus transformer, upcycle, adapter runtime, dense proposer, verify checkpoint, checkpoint gate and adapter-candidate tests) -> 112 passed.
* `python -m py_compile` on the new/modified modules, trainer, eval loaders and benchmark -> clean.
* Default dense regression: matching state/output SHA-256 on the seed-7 tiny
  model before and after the change.
* Full `python -m pytest -q` in this clean worktree hits 3 pre-existing
  collection errors for JEPA tests that import the untracked
  `research/jepa_text_probe.py` (not present on `agent/dev`). Ignoring those
  three modules: **6997 passed, 1 skipped, 24 failed** in 14m05s; the 24
  failures are pre-existing Windows CRLF/frozen-JSONL hash mismatches in data
  tests (not touched by this change).

## Open questions / caveats

* Should the next iteration use vector decay, GVA/grouped values, or a fused
  chunk kernel? The current implementation prioritizes correctness and
  inspectability.
* Does the ~5.8% parameter increase at ratio 0.75 confound an equal-parameter
  comparison? A ratio-0.5 or reduced-width control could be added if needed.
* The short convolution and output-gate initialization shifts training
  dynamics; learning-rate/warmup sensitivity of the hybrid arm is unknown.
* Position embedding limit (`max_seq=512`) and lack of inference state cache
  remain; hybrid layers alone do not deliver long-context generation yet.
