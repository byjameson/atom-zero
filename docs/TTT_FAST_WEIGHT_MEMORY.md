# TTT / Fast-Weight Neural Memory (opt-in candidate)

Status: **implemented candidate, not yet trained or validated**. This document
describes the design, API/flags, parameter costs, local microbenchmarks and a
proposed pre-registered 63M ablation. No capability or quality claim is made
until an equal-token ablation passes its frozen gate.

## Files

- `src/atomzero/ttt_memory.py` - `TTTLinearMemory` (alias `TTTMemory`) and
  layer-spec helpers.
- `src/atomzero/transformer.py` - opt-in `TransformerLM` / `Block` wiring,
  `TransformerLM.from_config(config)`.
- `research/train_dense_lm.py` - CLI flags, checkpoint `config["ttt"]` storage,
  resume/init config compatibility checks.
- Eval/load paths switched to `from_config`: `research/eval_dense.py`,
  `research/eval_pretrain.py`, `research/sample_dense.py`,
  `research/verify_6b_checkpoint.py`, `research/dense_proposer.py`,
  `src/atomzero/chat_human.py`, `src/atomzero/chat_server.py`,
  `research/chat_human.py`, `research/adapter_runtime.py`.
- `tests/test_ttt_memory.py` - causality, gradient, parameter count, adaptation,
  checkpoint round-trip and eval-loader tests.

## Design

### Inner loop (fast weights)

Each token is processed by a multi-head linear fast-weight memory. For one head
with hidden width `d_model`, `H` heads and `d_h = d_model / H`:

```text
h_t     = LayerNorm(x_t)
k_t     = L2Norm(h_t W_k; eps)          # W_k in R^{d x d_h}
q_t     = L2Norm(h_t W_q; eps)          # W_q in R^{d x d_h}
v_t     = h_t W_v                       # W_v in R^{d x d_h}, target
beta_t  = sigmoid(h_t w_beta + b_beta)  # per-token, per-head learned step size
S_0     = learned zero-initialised fast weight in R^{d_h x d_h} (optional)

l_t(S)  = 1/2 || S^T k_t - v_t ||_2^2   # self-supervised reconstruction
S_t     = S_{t-1} - beta_t * grad_S l_t(S_{t-1})
        = (I - beta_t k_t k_t^T) S_{t-1} + beta_t k_t v_t^T
o_t     = S_t^T q_t                     # retrieval from updated fast weight

g_t     = sigmoid(h_t W_gate + b_gate)  # per-token, per-channel output gate
y_t     = (LayerNorm(o_t) * g_t) W_out
```

`S_t` is the test-time fast weight: it is recomputed from `S_0` inside every
forward call, updated by gradient descent on the inner objective, and never
written to the outer optimizer state. The outer parameters (`W_q, W_k, W_v,
w_beta, W_gate, W_out`, norms, and optionally `S_0`) receive normal outer
gradients through the unrolled forward computation. Gate biases are initialised
to `-2` (sigmoid ~0.12) so the memory branch starts small but still receives
non-zero first-step gradients; `S_0` is initialised to zero.

Because keys and queries are L2-normalised and `beta_t in (0, 1)`, each fast
update `(I - beta_t k_t k_t^T)` has eigenvalues in `[0, 1]` and keeps the state
bounded.

### Exact causal chunked scan (UT / WY form)

A Python loop over 512 tokens is slow, so the delta rule is evaluated in
chunks using the exact lower-triangular form. For a chunk of `C` tokens with
`K in R^{C x d_h}`, `V in R^{C x d_h}`, `Q in R^{C x d_h}`,
`B = diag(beta_1, ..., beta_C)` and state `S_0` at the chunk boundary:

```text
G = tril(K K^T, -1)              # strictly lower triangular
L = I + B G                      # unit lower triangular
target = B (V - K S_0)           # C x d_h
U = L^{-1} target                # solve_triangular
O = Q S_0 + tril(Q K^T, 0) U     # causal outputs for this chunk
S_C = S_0 + K^T U                # state handed to the next chunk
```

`U = L^{-1} target` solves the row recurrence
`u_i = beta_i (v_i - S_0^T k_i) - beta_i sum_{j<i} (k_i . k_j) u_j`, which is
identical to unrolling the per-token delta update. `O_i` uses only `k_j, v_j`
for `j <= i` and the previous-chunk state, so the layer is **strictly causal**
(verified in tests by mutating future tokens). Chunks are padded on the right
with zero keys/values and `beta=0`; padded rows cannot affect real tokens.
All chunk operations are batched over `(batch, heads)` and differentiable in
pure PyTorch (`torch.linalg.solve_triangular` in float32; float64 is preserved
for gradcheck-style tests).

Cost per token is dominated by the projections (`O(T d_model^2)`) plus the
per-chunk scan (`O(T C d_model + T d_model * d_h)`); the scan has only
`ceil(T / C)` sequential Python iterations (16 for `T=512, C=32`) instead of
`T`. Inner state size per sequence item is `H * d_h^2 = d_model^2 / H` floats
(49,152 floats = 192 KiB fp32 at `d=768, H=12`; ~6.3 MiB for batch 32 per
selected layer). Autograd stores per-chunk `C x C` intermediates, so activation
memory scales as `O(B * H * T * C)` plus saved projections; block-level
gradient checkpointing (`--no-checkpoint` controls it) works and recomputes
the TTT scan on backward at extra compute cost.

### Integration into `TransformerLM`

- Default (`memory_module="none"` / no TTT flags): `Block` and `TransformerLM`
  create exactly the original modules and state-dict keys; forward is
  bit-identical to the dense path.
- `ttt_mode="residual"` (default): selected `Block`s keep their existing FFN
  and add `x = x + ttt(x)` after it. The TTT layer contains its own input and
  output LayerNorms and a sigmoid output gate.
- `ttt_mode="replace_ffn"`: selected `Block`s omit `ln2` and `mlp` and use
  `x = x + ttt(x)` in their place.
- Layer selection is 0-indexed: a comma/range spec (`"all"`, `"none"`,
  `"0,2,4-5"`) or `ttt_every=N` selecting `i % N == 0` (mutually exclusive
  with an explicit spec). `memory_module="ttt"` without a layer spec selects
  all layers.
- `TransformerLM.ttt_config` stores the normalised config; the trainer writes
  it to `checkpoint["config"]["ttt"]` (plus `causal_sdpa`), and
  `TransformerLM.from_config(config)` rebuilds dense or TTT checkpoints.
  Resuming/`--init` auto-adopts TTT settings from the checkpoint when no TTT
  CLI flags are given and rejects mismatched TTT configs.

## Flags

`research/train_dense_lm.py`:

| flag | default | meaning |
|---|---|---|
| `--memory-module {none,ttt}` | `none` | enable the TTT memory module |
| `--ttt-layers SPEC` | `""` | `all`, `none`, or comma ranges e.g. `0,2,4-5` (0-indexed) |
| `--ttt-every N` | `0` | select 0-indexed layers with `i % N == 0` |
| `--ttt-mode {residual,replace_ffn}` | `residual` | gated residual branch, or replace FFN (+`ln2`) |
| `--ttt-chunk C` | `32` | exact chunked scan length |
| `--ttt-heads H` | `0` (= model `--heads`) | TTT memory heads; `dim % H == 0` |
| `--ttt-eps EPS` | `1e-6` | key/query L2-normalisation epsilon |
| `--ttt-no-learnable-init` | off | fix fast-weight `S_0 = 0` (remove `init_state`) |

`TTTLinearMemory` / `TransformerLM` expose the same options as Python keyword
arguments (`ttt_layers`, `ttt_every`, `ttt_mode`, `ttt_chunk`, `ttt_heads`,
`ttt_eps`, `ttt_learnable_init`, `memory_module`). Enabling via
`--ttt-layers`/`--ttt-every` also works without `--memory-module ttt`;
`--memory-module ttt` alone selects all layers.

## Parameter counts

Per TTT layer (`d = dim`, `H = ttt_heads`, `d_h = d/H`):

```text
5 d^2 + 5 d + d H + H + d^2 / H        # with learnable init_state
5 d^2 + 5 d + d H + H                  # with --ttt-no-learnable-init
```

For the 63M architecture (`d=768, layers=8, heads=12, ff=3072`, vocab 8192,
`max_seq=512`):

| model | params | delta vs dense |
|---|---:|---:|
| dense `TransformerLM` | 63,389,184 | 0 |
| `--ttt-mode residual --ttt-every 2` (4 TTT layers) | 75,434,544 | +12,045,360 (+19.0%) |
| `--ttt-mode replace_ffn --ttt-layers all` (8 TTT layers) | 49,688,160 | -13,701,024 (-21.6%) |
| one TTT layer (`d=768, H=12`) | 3,011,340 | - |
| one FFN (`768 -> 3072 -> 768`) + `ln2` | 4,723,968 | - |

`replace_ffn` removes `mlp` (4,722,432 params) and `ln2` (1,536 params) per
selected layer and adds one TTT layer (3,011,340). `residual` adds one TTT
layer per selected layer. `--ttt-no-learnable-init` subtracts `d^2/H`
(49,152 at `d=768, H=12`) per TTT layer.

## Local throughput notes (microbenchmark, not a training run)

Measured on the local laptop (13th Gen Intel i5-13420H, 8 PyTorch CPU threads;
NVIDIA RTX 3050 6GB Laptop GPU; Windows; PyTorch 2.13.0+cu126), single
`TTTLinearMemory(dim=768, heads=12)`, `batch=32, seq=512`, one forward and one
forward+backward (squared-output loss) per timed iteration, min of a few
iterations:

| device | chunk | forward | forward+backward |
|---|---:|---:|---:|
| CPU | 16 | 2.11 s | 8.22 s |
| CPU | 32 | 2.03 s | 10.59 s |
| CPU | 64 | 2.70 s | 11.85 s |
| CUDA (RTX 3050) | 16 | 85.1 ms | 436.1 ms |
| CUDA (RTX 3050) | 32 | 62.1 ms | 269.5 ms |
| CUDA (RTX 3050) | 64 | 57.1 ms | 214.0 ms |

Single-layer `TransformerLM` (`dim=768, layers=1, heads=12, ff=3072`,
`batch=4, seq=128`, forward+backward): CPU dense 995 ms vs TTT-residual
1,509 ms (1.52x); RTX 3050 dense 23.2 ms vs TTT-residual 59.0 ms (2.55x).
These are noisy single-machine timings; they show the chunked scan is usable
on GPU (tens of ms per layer forward at `B=32, T=512`) but CPU pretraining at
full batch is slow, so actual ablations should use CUDA. Chunk 32 is the
default; chunk 64 was faster on the RTX 3050 but uses more `C x C` activation
memory. Expect TTT layers to add noticeable step time and activation memory,
especially in `residual` mode where the FFN is retained.

## Proposed 63M ablation protocol (equal tokens vs dense)

**Status: proposal only; no GPU/Lium run has been launched.**

Goal: test whether TTT memory improves validation loss over the dense 63M
baseline at the same token budget, under the repository evidence discipline.
No claim is made unless the pre-registered gate passes on frozen data.

### Fixed setup

- Base config: `vocab=8192, dim=768, layers=8, heads=12, ff=3072, seq=512`
  (dense baseline = 63,389,184 params, matching the 63M-v2 line).
- Corpus: `data/scratch_corpus_v2/tokens.bin` (or a frozen shard with recorded
  SHA-256), tokenizer `data/chat_en_bpe8k.json`. Validation is the last 64
  non-overlapping chunks from `ChunkSampler(seed=2026)`, identical for all arms.
- Optimization: `batch=32, grad_accum=8` -> 131,072 tokens/step; AdamW
  `lr=6e-4, betas=(0.9,0.95), weight_decay=0.1`, warmup 16 steps, cosine to
  10%, clip 1.0, fp16 AMP + GradScaler, gradient checkpointing on, periodic
  val every 100 steps (same as the existing trainer). Same seed, data order,
  and step count per paired comparison.
- Arms (same data order and token budget; identical other hyperparameters):
  1. `dense` - no TTT flags (63.39M, control).
  2. `ttt_res_e2` - `--memory-module ttt --ttt-every 2 --ttt-mode residual
     --ttt-chunk 32` (75.43M, 4 layers add memory).
  3. `ttt_rep_all` - `--memory-module ttt --ttt-layers all --ttt-mode
     replace_ffn --ttt-chunk 32` (49.69M, replaces every FFN).
- Token budgets (equal tokens across arms):
  - Stage 1 screen: 0.5B tokens = 3,815 steps, 1 seed (`2026`), diagnose
    loss curve/finite/throughput.
  - Stage 2 pre-registered gate: 2.0B tokens = 15,259 steps, 3 paired seeds
    (`2026`, `2027`, `2028`). Primary endpoint: final frozen last-64-chunk
    `val_loss` / `bpb` from `research/eval_dense.py` (or `eval_pretrain.py`).
    Pass criterion (pre-registered): candidate mean `val_loss` is lower than
    dense by at least 0.01 nats AND candidate beats dense on at least 2 of 3
    paired seeds, with all final losses finite and no config mismatch. Also
    report perplexity (`exp(loss)`), params, tokens, step time/tok/s, peak
    memory, and whether the gain is concentrated in early vs late training.
  - Stage 3 confirmation (only if Stage 2 passes): extend the winning arm and
    dense control to the existing 63M recipe budget of 6.4B tokens = 48,828
    steps, 1 seed, same frozen validation windows; report both outcomes
    regardless of direction.
- Example commands (one arm shown; run in separate output dirs, same flags):

```bash
python research/train_dense_lm.py \
  --corpus data/scratch_corpus_v2/tokens.bin \
  --out checkpoints/ttt-63m-res-e2-s2026 \
  --dim 768 --layers 8 --heads 12 --ff 3072 \
  --seq 512 --batch 32 --grad-accum 8 --steps 15259 \
  --lr 6e-4 --warmup 16 --seed 2026 \
  --save-every 1000 --log-every 20 --val-every 100 \
  --memory-module ttt --ttt-every 2 --ttt-mode residual --ttt-chunk 32
```

### Controls, diagnostics and caveats

- Parameter counts differ between arms (75.43M / 63.39M / 49.69M). If a TTT
  arm wins, add optional param-matched dense controls before any stronger
  claim: dense with `ff≈4052` (~75.43M, matching `ttt_res_e2`) and dense with
  `ff≈1957` (~49.69M, matching `ttt_rep_all`), same token budget. The primary
  protocol requested here is equal-token; equal-parameter controls separate
  memory effects from raw parameter count.
- Initialisation RNG: TTT layers create extra parameters during model
  construction, so with the same seed the base dense weights can differ
  between dense and TTT arms. For a strict paired-init control, save the dense
  init checkpoint and extend the trainer's `--init` path to allow missing TTT
  keys (partial `strict=False` load of only dense keys); record which init
  protocol was used. Until then, report the same-seed protocol as-is.
- Diagnostics to log alongside loss: fast-weight state norm / delta per layer
  (via `TTTLinearMemory.forward_with_state` on a fixed probe batch), gradient
  norm of TTT vs dense params, non-finite abort events, and a held-out
  copy/recall probe at `seq=512` (if available) to check whether any gain is
  consistent with memory use rather than generic regularisation.
- Failed or inconclusive runs are kept; record exact step counts, hashes,
  pass/fail counts, and mark NO-GO if the Stage 2 gate misses. Do not publish
  checkpoints or posts as part of this local-only branch.
