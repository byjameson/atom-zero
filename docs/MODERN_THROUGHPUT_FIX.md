# Modern block throughput regression: findings and fix

Date: 2026-12-28. Branch: `research/modern-throughput-fix` (base `f5d8a8cd`).
Status: **local fix validated; 4090 re-benchmark still recommended** (no GPU
pod was launched for this task).

## 1. Problem

The confirmed frozen-recipe measurement on one RTX 4090 (seq 512, batch 32,
grad_accum 8, causal SDPA, no gradient checkpointing, torch 2.12.0+cu130)
reported:

| Arm | Params | Throughput |
| --- | ---: | ---: |
| Dense baseline (`ff=3072`, GELU) | 63,389,184 | ~217.5k tok/s |
| Modern preset (`ff=2048` SwiGLU, param-matched) | 63,027,047 | ~109.1k tok/s |

The modern block was ~1.99x slower. This branch reproduces that ratio on local
GPU (**RTX 3050 6GB Laptop**, torch 2.13.0+cu126, seq 512, causal SDPA,
fp16 autocast, no checkpointing) and isolates the avoidable overhead.

## 2. Root causes

With `--modern-block`, all six features are enabled together. The dense and
modern arms have the same total MLP parameters and matrix-multiply FLOPs
(SwiGLU at `ff=2048` = 3 x 768 x 2048 versus dense 2 x 768 x 3072). Profiling
confirmed the GEMM time is equal (`aten::mm` + `aten::addmm` ~221 ms for both
at batch 16/local). The regression came from non-GEMM paths:

1. **RMSNorm was decomposed into ~10 eager kernels forward+backward and
   promoted fp16 activations to fp32.**
   - `RMSNorm.forward` ran `x.float() -> pow(2) -> mean -> rsqrt -> mul ->
     cast -> * self.weight`. The multiply by the fp32 `weight` parameter
     happened *after* casting back to the input dtype, so under fp16 autocast
     q/k came out **fp32**.
   - Modern blocks call RMSNorm on q and k (`q_norm`, `k_norm`) in addition to
     `ln1`, `ln2` and the final norm: 33 norm calls per forward versus 17
     LayerNorm calls in dense. The decomposed chain dominated step time.
2. **RoPE tables were fp32 and promoted fp16 q/k to fp32, adding casts and
   autograd overhead.**
   - `TransformerLM.forward` built tables with `h.dtype`, but `h` is the fp32
     embedding output under autocast. `_apply_rope` multiplied that fp32 table
     with fp16 q/k, promoting both to **fp32**. `scaled_dot_product_attention`
     then autocast-cast q/k/v back to fp16 inside SDPA, costing extra copies
     (`aten::copy_` +43 ms at batch 16, 412 vs 182 calls).
   - `_apply_rope` also re-cast cos/sin on each q and k call in every layer, and
     the split-half expression created 4 mul + 2 add/sub + `cat` nodes per
     tensor with heavy autograd bookkeeping (`aten::mul` 220 calls).
3. **Value-residual gate promoted `v` to fp32.**
   - `value_gate` is an fp32 scalar parameter. `(1.0 - gate) * v + gate *
     v_first` with an fp16 `v` produced **fp32** `v` on layers 1..7 (verified
     directly), so SDPA received mixed-dtype `(q, k, v)` and cast again.

## 3. Changes

All changes are in `src/atomzero/transformer.py`; no state-dict keys, config
fields, CLI flags or architecture semantics changed.

- `RMSNorm.forward`: use fused `torch.nn.functional.rms_norm` when available
  (torch >= 2.4; manual fallback retained for older torch). For fp32 inputs it
  runs fused fp32 as before. For fp16/bf16 inputs it casts the weight to the
  input dtype and runs the fused kernel with autocast disabled, avoiding both
  fp32 upcasting and the fp16<->fp32 casts; output always preserves input
  dtype. Fallback uses `square()` instead of `pow(2)`.
- `_apply_rope` / `_RoPEFunction`: cast cos/sin to `x.dtype` (never promote
  x), and use a custom autograd Function with an `addcmul` formulation for
  forward and backward. Supports gradients wrt x, cos and sin (including
  broadcast table shapes), and keeps a plain fast path for `no_grad`.
  `_modern_attn` casts cos/sin once per layer before applying to q and k.
- `Block._modern_attn`: cast the scalar `value_gate` to `v.dtype` before the
  convex mix so v stays in the attention compute dtype.
- Added `research/bench_modern_throughput.py` for reproducible before/after
  checks and `tests/test_modern_throughput.py` regression tests.

## 4. Before/after evidence

Method (exact committed harness):

```bash
python research/bench_modern_throughput.py --batch 8 --seq 512 \
  --grad-accum 8 --steps 2 --warmup 1 --trials 2
```

Run on local NVIDIA GeForce RTX 3050 6GB Laptop, torch 2.13.0+cu126, fp16
autocast, causal SDPA, no gradient checkpointing, AdamW. "Before" was the same
script run against unmodified `HEAD` `src/atomzero/transformer.py`.

| Arm | Before tok/s | After tok/s | Speedup |
| --- | ---: | ---: | ---: |
| Dense baseline | 21,457.3 | 21,443.3 | ~1.00x (unchanged) |
| Modern preset | 11,375.2 | 16,698.6 | **1.47x** |
| Modern / dense | 0.530 | 0.779 | — |
| Modern peak allocated | 3.57 GB | 3.05 GB | -0.52 GB |

The pre-fix local ratio (0.530 at batch 8; 0.508 at batch 16 in the fwd+bwd
harness) matches the frozen RTX 4090 measurement (109.1k / 217.5k = 0.502),
so the same ~1.5x modern speedup is expected there. Applying the after-fix
ratio to the confirmed 4090 dense baseline predicts roughly
`0.779 * 217.5k ~= 169k tok/s` (versus 109.1k before). **This is a projection,
not a 4090 measurement**; the 4090 run should be re-measured before any
throughput claim.

Remaining gap decomposition (post-fix single-component ablation added to the
dense baseline, local batch 8, same harness, dense normalized to 1.0):

| Configuration | ratio vs dense |
| --- | ---: |
| dense | 1.000 |
| dense + `rope` | 0.927 |
| dense + `rmsnorm` | 0.999 |
| dense + `qk_norm` | 0.909 |
| dense + `value_residual` | 0.955 |
| dense + `gated_attn` | 0.943 |
| `swiglu` at `ff=2048` | 0.957 |
| full modern preset | 0.775 |

The remaining ~22-29% gap is now spread across the modern operations
themselves (QK-norm, RoPE, gated attention, value residual, SwiGLU's three
smaller GEMMs) rather than one dtype/casting mistake.

## 5. Risks and numerical checks

- **FP32 CPU path:** bitwise identical to the old forward in local parity
  checks (captured pre-fix reference outputs across all modern feature flags).
- **GPU fp32:** max logits difference 1.0e-7 (fused reduction order only).
- **GPU fp16 autocast:** max logits difference 4.9e-4 on the tiny parity
  models; RMSNorm/QK-norm component difference ~2 fp16 ulp. Value residual and
  q/k norm now stay fp16; SDPA previously cast to fp16 anyway.
- **RoPE gradients:** match the reference formula (CPU fp32 forward exact;
  grad wrt x exact, grad wrt cos/sin <=~1e-6). Custom Function implements
  first-order backward only (no double-backward use exists in the repo).
- **Torch version:** fused `F.rms_norm` requires torch >= 2.4; the manual
  fallback is retained and preserves input dtype, but was not GPU-benchmarked.
  The frozen 4090 environment used torch 2.12.0, so it has the fused path.
- **Default/dense behavior:** flag-off model path is untouched; existing
  legacy-reference tests and modern-block checkpoint/config tests pass.

## 6. Tests run

```bash
python -m pytest tests/test_modern_block.py -q      # 39 passed
python -m pytest tests/test_modern_throughput.py -q # 29 passed
python -m pytest -q                                 # full suite: see below
```

Full-suite result: plain `pytest -q` first hits three pre-existing collection
errors because `research/jepa_text_probe.py` is not present in this worktree
(`test_jepa_eval_helpers.py`, `test_jepa_retrieval_train.py`,
`test_jepa_text_probe.py`). Excluding those three modules:

```text
7524 passed, 1 skipped, 24 failed in 1103.69s
```

All 24 failures are pre-existing Windows checkout/data-hash tests unrelated to
the transformer (CRLF vs LF byte comparisons and frozen SHA/manifest checks in
`*domain_data`, `*domain_promotion`, `instruction_v12_v16_data`,
`skill_v24_gate`, `terminal_tool_v33_v39_gate`). No modern/transformer test
failed. The branch changes only `transformer.py`, two new files and this doc;
default dense paths are unchanged.

## 7. Recommended next action

1. Re-run the frozen 4090 recipe (or
   `research/bench_modern_throughput.py --batch 32 --seq 512 --grad-accum 8`)
   on the next available 4090 pod to confirm the expected ~1.5x modern
   speedup. Do not change training recipe or architecture flags for this.
2. Only if the remaining ~1.28x gap matters: the largest residual pieces are
   QK-norm and RoPE per-layer elementwise work. The smallest follow-up is a
   fused RoPE+QK-norm kernel (or `torch.compile` on `_modern_attn`), not an
   architecture rewrite. Sharing the fp16 hidden-state cast across
   qkv/attn_gate and SwiGLU gate/up projections could recover a few more
   percent, but was left out to avoid changing fp16 gradient accumulation.
