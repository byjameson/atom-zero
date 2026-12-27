# Modern transformer block upgrades

Status: merged into `agent/dev` (merge `ab431283`), opt-in only. Default
`TransformerLM` / `train_dense_lm.py` behavior, state-dict keys and logits are
unchanged when no modern flag is passed.

Independent 3-seed paired confirmation (2026-12-27, branch
`research/modern-block-confirmation`, fresh seeds 20241230-20241232, same
63M/400M-token recipe): **PASS**. All 6 runs valid, all 3 per-seed deltas
negative, mean delta **-0.258493 nats (-7.691%)**, per-seed
[-0.262305, -0.245793, -0.267380], dz -22.90. Params 63,027,047 (modern) vs
63,389,184 (dense baseline, ff=2048 matched comparison); throughput cost
~1.993x slower (109.1k vs 217.5k tok/s). Full result doc:
`docs/ARCHITECTURE_MODERN_CONFIRMATION.md` on that research branch; the
confirmation remains architecture-only (not a capability/ASI claim) and the
throughput tradeoff must be considered before any default/product promotion.

## What was added

`src/atomzero/transformer.py` gains independently toggleable modern components
and a combined preset:

| Component | Keyword / CLI flag | State-dict effect |
| --- | --- | --- |
| RoPE positional embeddings | `rope=True` / `--rope` | removes `pos.weight`; no new params |
| RMSNorm | `rmsnorm=True` / `--rmsnorm` | replaces LayerNorm (`ln1`, `ln2`, final `ln`) with weight-only RMSNorm |
| SwiGLU MLP | `swiglu=True` / `--swiglu` | replaces `mlp.{0,2}` GELU MLP with bias-free `gate_proj/up_proj/down_proj` |
| QK-norm | `qk_norm=True` / `--qk-norm` | adds per-head RMSNorm `q_norm` and `k_norm` (size `head_dim`) |
| Value residual | `value_residual=True` / `--value-residual` | layer 0 exposes its value; blocks `1..L-1` add `value_gate` (scalar, init 0) |
| Gated attention output | `gated_attn=True` / `--gated-attn` | adds `attn_gate = Linear(dim, heads)`; sigmoid gates each attention head |
| Logit softcap | `logit_softcap=C` / `--logit-softcap C` | no new params; logits `= C * tanh(logits / C)` |
| Preset | `modern_block=True` / `--modern-block` or `--arch modern` | enables RoPE + RMSNorm + SwiGLU + QK-norm + value residual + gated attention |

`logit_softcap` is deliberately **not** included in the `modern_block` preset;
enable it explicitly if desired. `modern_block` forces the six architecture
flags on. For ablations, pass individual flags without the preset. The preset
currently has no "preset minus one" switches; use individual flags for such
arms.

`config_dict()` serializes all base fields plus:

```json
{
  "causal_sdpa": false,
  "modern_block": true,
  "rope": true,
  "rmsnorm": true,
  "swiglu": true,
  "qk_norm": true,
  "value_residual": true,
  "gated_attn": true,
  "logit_softcap": 0.0
}
```

`transformer_from_config()` rebuilds either a modern checkpoint or a legacy
checkpoint whose config lacks the new keys (missing keys default to off/0.0).
`research/eval_dense.py`, `research/eval_pretrain.py` and
`research/sample_dense.py` use it, and `train_dense_lm.py` uses
`model.config_dict()` when saving. `--resume` checks the full saved config
(`vocab`/`dim`/`layers`/`heads`/`ff`/`max_seq`, `causal_sdpa`, all modern flags,
and `logit_softcap`) against the current CLI and aborts with an explicit
mismatch list before loading weights instead of silently resuming with a
different architecture (important because logit softcap and `causal_sdpa`
change no parameter keys, and `--seq`/`max_seq` matters with RoPE).

## Design notes

- **Default path:** when every architecture flag is false,
  `TransformerLM.forward` and `Block.forward` execute the same operations and
  own the same modules as before (LayerNorm, `nn.MultiheadAttention`, GELU MLP,
  learned `pos`). `forward_checkpointed` keeps the exact legacy embedding/mask
  loop when `uses_modern_block` is false. Tests compare default keys and logits
  against a frozen copy of the old block/LM.
- **RoPE:** split-half rotary embedding applied to per-head Q and K with
  frequencies `10000^(-2i/head_dim)`, positions `0..T-1`. `head_dim` must be
  even. `pos` is not created when RoPE is on. Causal masking is unchanged
  (explicit additive mask or `is_causal=True` with `--causal-sdpa`); tests
  verify causality for every component and for the preset, plus RoPE's
  relative-position dot-product invariant and norm preservation.
- **RMSNorm:** computes variance-normalized scaling in float32 and casts back,
  weight initialized to ones, no bias, `eps=1e-6`. QK-norm uses the same
  module over `head_dim`, independent of whether block norms use RMSNorm.
- **SwiGLU:** `down_proj(silu(gate_proj(x)) * up_proj(x))`, no biases. At the
  same `ff` it has 3 matrices instead of 2, so it increases parameters and
  FLOPs; use `ff` near 2/3 of the dense value for a parameter-matched arm.
- **Value residual (ResFormer-style):** layer 0's projected value `v_0` is
  passed to later layers. Each later block computes
  `v = (1 - gate) * v + gate * v_0` with scalar `gate` initialized at `0`, so
  at init the model is exactly a plain block (to floating-point tolerance) and
  the gate receives gradient through the convex mix. Layer 0 has no gate.
- **Gated attention:** after SDPA, each head's output is multiplied by
  `sigmoid(attn_gate(h))` where `h` is the post-`ln1` hidden state; this is
  causal (depends only on the current position) and adds `dim * heads + heads`
  parameters per layer.
- **Logit softcap:** optional Gemma-style `C * tanh(logits / C)` applied after
  the tied output head. `C <= 0` disables; negative values raise `ValueError`.
- **Gradient checkpointing:** `forward_checkpointed()` supports every modern
  component, including passing the captured first-layer value through
  non-reentrant checkpointing, and matches direct `model(x)` logits. Tests
  backpropagate through the checkpointed modern path on CPU.
- **Padding/packing:** unchanged; no document mask was added.

## Parameter counts at the 63M config

Config: `vocab=8192, dim=768, layers=8, heads=12, max_seq=512`
(parameter count excludes the tied embedding alias the same way
`sum(p.numel() for p in model.parameters())` does):

| Configuration | Params | Delta vs dense |
| --- | ---: | ---: |
| Dense baseline (`ff=3072`) | 63,389,184 | - |
| Modern preset (`ff=3072`) | 81,901,415 | +29.2% |
| Modern preset (`ff=2048`, param-matched) | 63,027,047 | -0.57% |

Individual component deltas at `dim=768, layers=8, heads=12, ff=3072`, all else
dense:

| Flag | Params | Delta |
| --- | ---: | ---: |
| `--rope` | 62,995,968 | -393,216 (removes `pos` table) |
| `--rmsnorm` | 63,376,128 | -13,056 |
| `--swiglu` | 82,232,832 | +18,843,648 |
| `--qk-norm` | 63,390,208 | +1,024 |
| `--value-residual` | 63,389,191 | +7 (seven gates on layers 1..7) |
| `--gated-attn` | 63,463,008 | +73,824 |
| `--logit-softcap` | 63,389,184 | 0 |

`ff=2048` for SwiGLU gives `3 * 768 * 2048 = 4,718,592` MLP params per layer
versus `4,722,432` for the dense `768->3072->768` MLP, which is why the
param-matched modern arm lands within 0.6% of the dense baseline.

## Suggested 63M ablation protocol

Goal: test whether the modern block fails or passes the dense baseline at
**equal training tokens**, not at equal parameters alone. Do not start runs
until the gate/metrics below are frozen in the run log.

1. **Fixed data and tokenizer:** same `data/scratch_corpus_v2/tokens.bin`
   (or whichever frozen corpus the baseline uses), same tokenizer, same `seq
   512`, same seed(s), same `ChunkSampler` validation split. Confirm corpus
   size/hash and document them in the run JSON.
2. **Matched optimization:** identical `--steps`, `--batch`, `--grad-accum`,
   `--seq`, `--seed`, `--warmup`, `--lr`, `--logit-softcap` (0 unless the arm
   explicitly tests it), AdamW `betas=(0.9,0.95)`, `weight_decay=0.1`,
   grad clip 1.0, and save/val cadence. With the existing example
   (`--steps 48828`, 8 accumulation steps of 512 tokens, batch 1) all arms see
   the same `seen * world` tokens; stop by tokens, not wall-clock. If the
   budget allows, state the token target up front and use the same target for
   every arm.
3. **Arms (all evaluated on identical held-out windows):**
   - **A — dense baseline:** `--dim 768 --layers 8 --heads 12 --ff 3072`
     (63.39M).
   - **B — modern preset, capacity-matched:** same plus `--modern-block`
     at `--ff 3072` (81.90M). This measures the improvement as implemented,
     but is not parameter-matched.
   - **C — modern preset, parameter-matched (primary):** same plus
     `--modern-block --ff 2048` (63.03M, -0.57% params). This is the primary
     architecture comparison.
   - **Optional ablations:** dense plus one flag at a time (`--rope`,
     `--rmsnorm`, `--swiglu` with `--ff 2048` to stay near equal params,
     `--qk-norm`, `--value-residual`, `--gated-attn`), or modern minus one
     (individual-flag arm). Keep the same token budget and seed.
4. **Seeds and reporting:** run at least seeds `2026, 2027, 2028` if compute
   permits (a single seed is a smoke test, not evidence). Report every arm,
   every seed, exact param count, step, tokens seen, final train/val loss,
   perplexity, bpb, tok/s, peak memory, and the resolved `config` block. Keep
   failed/non-finite runs in the table rather than dropping them.
5. **Pre-registered gate (suggested):**
   - Primary metric: held-out cross-entropy `val_loss` on the same 64-chunk
     `eval_dense.py` split (and the same windows via `eval_pretrain.py` for
     bpb), at equal tokens.
   - Pass if mean `val_loss` of arm C is lower than arm A across the
     pre-registered seeds, with no seed non-finite and no seed worse by more
     than a small pre-declared tolerance (e.g. 0.01 nats). Record the exact
     threshold before launching; do not move it afterwards.
   - Secondary diagnostics: `val_loss` curve at 25/50/75/100% of tokens,
     tokens-to-target-loss, throughput and memory ratio (B/C vs A), and
     learned `value_gate` magnitudes (expected to move away from 0 if value
     residual is used; a stuck-at-zero gate is a useful failure diagnostic).
   - Only claim a capability/quality win if the gate passes on frozen data;
     otherwise keep the branch as an opt-in experimental path and document
     the negative result.

Commands (CPU/tiny smoke check only; training requires CUDA as before). Run
from the repo root with the repo on `PYTHONPATH` (`PYTHONPATH=.:src` in bash,
`$env:PYTHONPATH="$PWD;$PWD\src"` in PowerShell, or `python -m pip install
-e .`); a stale installed site-packages `atomzero` lacks the modern block:

```bash
PYTHONPATH=.:src python -m pytest tests/test_modern_block.py -q
PYTHONPATH=.:src python research/eval_dense.py --checkpoint <ckpt>/model.pt \
  --corpus data/scratch_corpus_v2/tokens.bin
PYTHONPATH=.:src python research/eval_pretrain.py --checkpoint <ckpt> \
  --corpus data/scratch_corpus_v3/tokens.bin
```

## Caveats / open questions

- SwiGLU at the existing `ff=3072` is materially larger (81.9M vs 63.4M); the
  documented param-matched arm uses `ff=2048`. Do not compare B against A and
  call it a pure architecture win without also reporting C.
- Value residual gate init 0 with convex mixing gives gradient to `v_0` and to
  the gate at step 0; whether a multiplicative (e.g. sigmoid/tanh-bounded) or
  additive residual works better is left to the ablation.
- Gated attention uses a per-head sigmoid gate from the normalized hidden
  state; no bias initialization trick is applied (normal init from `_init`).
- RoPE can compute tables for `T > max_seq` mathematically, but generation and
  the trainers still truncate windows to `max_seq` as before; long-context
  extrapolation is not claimed or tested beyond the test suite's tiny models.
- Only `eval_dense.py`, `eval_pretrain.py`, `sample_dense.py` and
  `train_dense_lm.py` were taught to load/save modern configs. Other research
  scripts that manually replicate `forward` (`model.tok + model.pos`) or build
  `TransformerLM` from a legacy config dict still assume the dense default;
  they were not changed to keep this branch scoped. In particular, SFT/chat
  runtime loaders would need `transformer_from_config()` before serving a
  modern checkpoint in the product path.
- No GPU/Lium runs were launched; all test evidence is CPU pytest plus
  py_compile.
