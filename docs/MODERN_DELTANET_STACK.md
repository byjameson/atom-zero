# Modern block + Gated DeltaNet hybrid stack

Status: implemented locally on branch `research/modern-deltanet-stack`
(worktree `C:/Users/biris/AppData/Local/Temp/opencode/modern_deltanet_wt`),
based on `f5d8a8cd` (both source architectures independently confirmed PASS
and merged into mainline). **No GPU/Lium run was launched**; all evidence is
local CPU pytest plus `py_compile`. This is an opt-in experimental architecture
path, not a capability/ASI/RSI/Terminal-Bench or release claim.

The proposed single-seed screen below is now frozen as a fail-closed,
pre-registered package: see `docs/MODERN_DELTANET_SCREEN_PREREG.md` and
`research/modern_deltanet_screen_config.json` (seed `20270101`; arms `dense`
ff=3072, `modern` ff=2048, `deltanet` ff=2771, `modern_deltanet` ff=1870).

Source confirmations:

- Modern block: `docs/MODERN_BLOCK_UPGRADES.md` (3-seed paired PASS, mean
  -0.258493 nats vs dense baseline, 63,027,047 params at `ff=2048`).
- Gated DeltaNet hybrid: `docs/ARCHITECTURE_SCREEN2.md` and
  `docs/ARCHITECTURE_SCREEN2_CONFIRMATION_RESULTS.md` (3-seed paired PASS,
  mean -0.225493 nats vs dense baseline, 63,388,840 params at `ff=2771`,
  schedule `L,L,L,F,L,L,L,F`).

## What was added

A single opt-in preset flag, `modern_deltanet=True` /
`--modern-deltanet` (alias `--arch modern-deltanet`), plus the minimal model
changes needed to apply modern block features where they are valid on hybrid
layers. Defaults, state-dict keys, logits and parameter counts are unchanged
when no flag is passed.

| Feature | Full-attention `Block` | Linear `GatedDeltaNetBlock` | Notes |
| --- | --- | --- | --- |
| RoPE (`rope`) | applied to Q/K per head | not applied | removes learned `pos` table globally; GDN gets order from its causal short conv + recurrence |
| RMSNorm (`rmsnorm`) | `ln1`, `ln2`, final `ln` | `ln1`, `ln2` | GDN internal `o_norm` stays its own RMSNorm (unchanged) |
| SwiGLU (`swiglu`) | `mlp = SwiGLU(dim, ff)` | `mlp = SwiGLU(dim, ff)` | bias-free gate/up/down projections; `ff` must be capacity-matched |
| QK-norm (`qk_norm`) | per-head `q_norm`, `k_norm` | not added | GDN already L2-normalizes q/k per head and applies gated RMSNorm to its output |
| Value residual (`value_residual`) | first full layer captures `v`; later full layers mix with scalar gate init 0 | not applied | only connects full-attention layers; for `L,L,L,F,L,L,L,F` only layer 7 has `value_gate` (+1 param) |
| Gated attention (`gated_attn`) | `attn_gate = Linear(dim, heads)` sigmoid after SDPA | not added | GDN already has its `z_proj` SiLU output gate |
| Logit softcap (`logit_softcap`) | global output head | global output head | optional, **not** part of the preset (`0.0` default) |

`modern_deltanet=True` forces the same six modern flags as `modern_block=True`
and sets `modern_block=True` in the resolved config. If neither
`hybrid_layers` nor a positive `linear_attn_ratio` is supplied, the preset
uses the confirmed 3:1 schedule (`linear_attn_ratio=0.75` ->
`L,L,L,F,L,L,L,F`). Explicit `--hybrid-layers` or `--linear-attn-ratio`
overrides are honored; existing Gated DeltaNet chunk/conv/kernel flags are
unchanged.

### Intentionally NOT combined

- **QK-norm, value residual and gated attention are not added to GDN layers.**
  GDN already normalizes q/k with L2 normalization, applies its own gated RMSNorm
  output, and has no full-attention value tensor shared with the ResFormer value
  residual. Adding duplicate heads/norms to GDN would change the confirmed
  DeltaNet layer semantics.
- **No RoPE on GDN layers** (there are no attention queries/keys to rotate);
  the learned positional table is removed only because the preset enables RoPE
  on full-attention layers.
- **TTT memory, speedrun tricks, MTP/other branches are not part of the preset**
  and are not exercised by this branch's screen plan. They remain independently
  selectable via their existing flags (TTT still rejects linear layers as
  before).
- **No Muon coupling.** The optimizer is still separately selected with
  `--optimizer adamw` (default) or `--optimizer muon`; no model or config code
  branches on the optimizer.
- **No per-arm tuning** of lr/momentum/schedule; the proposed screen keeps the
  frozen dense recipe.

## CLI / flags

Combined preset with the capacity-matched 63M shape:

```bash
PYTHONPATH=.:src python research/train_dense_lm.py \
  --corpus data/scratch_corpus_v6/tokens.bin \
  --out checkpoints/atom-zero-63m-modern-deltanet \
  --dim 768 --layers 8 --heads 12 --ff 1870 --seq 512 \
  --batch 32 --grad-accum 8 --steps 3052 --lr 6e-4 --warmup 16 \
  --modern-deltanet --causal-sdpa \
  --save-every 500 --log-every 20 --val-every 500 --resume
```

`--arch modern-deltanet` is an equivalent alias. The explicit long form is
also equivalent at the architecture level:

```bash
--modern-block --linear-attn-ratio 0.75 --linear-attn-impl chunk \
  --linear-attn-chunk-size 64 --linear-attn-conv-kernel 4 --ff 1870
```

(The explicit form records `modern_deltanet: false` in the config while
resolving the same flags and layer schedule; use the preset flag for the frozen
screen so provenance is unambiguous.)

Existing flags are preserved: `--arch` defaults to `transformer` (now also
accepts `modern-deltanet`), `--modern-deltanet` defaults off,
`--modern-block`/`--rope`/`--rmsnorm`/`--swiglu`/`--qk-norm`/
`--value-residual`/`--gated-attn` default off, `--logit-softcap` defaults
`0.0`, `--linear-attn-ratio` defaults `0.0` (but the `modern_deltanet` preset
fills `0.75` when no explicit hybrid schedule/ratio is given), and
`--optimizer` defaults `adamw`.

## Parameter accounting (63M capacity target)

Fixed shape: `vocab=8192, dim=768, layers=8, heads=12, max_seq=512`,
schedule `L,L,L,F,L,L,L,F` (6 linear, 2 full), AdamW/optimizer-independent.

| Configuration | `ff` | Params | Delta vs dense 63,389,184 |
| --- | ---: | ---: | ---: |
| Dense baseline | 3072 | 63,389,184 | 0 |
| Modern dense (confirmed) | 2048 | 63,027,047 | -362,137 (-0.57%) |
| Gated DeltaNet hybrid ff=3072 | 3072 | 67,089,936 | +3,700,752 (+5.84%) |
| Gated DeltaNet hybrid capacity-matched | 2771 | 63,388,840 | -344 (-0.00054%) |
| Modern DeltaNet stack | 2048 | 66,671,657 | +3,282,473 (+5.18%) |
| **Modern DeltaNet stack (primary)** | **1870** | **63,390,761** | **+1,577 (+0.00249%)** |
| Modern DeltaNet stack nearest below | 1869 | 63,372,329 | -16,855 (-0.0266%) |
| Modern DeltaNet stack nearest above | 1871 | 63,409,193 | +20,009 (+0.0316%) |

`ff=1870` is the nearest integer parameter match: with SwiGLU on all 8 layers,
one `ff` step changes `3 * dim * layers = 18,432` params, and `+1,577` is
within half a step of the target. `ff=1870` is not a multiple of 128; this is
the capacity target tradeoff (see risks).

Exact breakdown at `ff=1870`:

- Tied token embedding (`tok.weight`, also `head.weight`): `8192 * 768 =
  6,291,456`
- Final RMSNorm: `768`
- Each Gated DeltaNet block (6x):
  - `ln1` + `ln2` RMSNorm: `2 * 768 = 1,536`
  - GDN mixer: `in_proj 3*768^2 = 1,769,472`, depthwise `conv` kernel 4
    weight `3*768*4 = 9,216` + bias `2,304`, `z_proj 589,824`,
    `out_proj 589,824`, `a_proj 9,216`, `b_proj 9,216`, `decay_bias 12`,
    `beta_bias 12`, `o_norm 64` -> `2,979,160`
  - SwiGLU `3 * 768 * 1870 = 4,308,480`
  - per-block total `7,289,176`; 6 blocks `43,735,056`
- Each full-attention modern block (2x):
  - `ln1` + `ln2` RMSNorm `1,536`; MHA `in_proj 1,769,472 + 2,304` and
    `out_proj 589,824 + 768` -> `2,362,368`; `q_norm`+`k_norm` `128`;
    `attn_gate 768*12 + 12 = 9,228`; SwiGLU `4,308,480` -> `6,681,740`
  - second full layer also has scalar `value_gate` `1`
  - full-block total `13,363,481`
- Grand total `6,291,456 + 768 + 43,735,056 + 13,363,481 = 63,390,761`
  (`+0.00249%` vs dense; 63,390,761 / 63,389,184).

## Expected config / checkpoint validation

`config_dict()` serializes the resolved fields, including the new
`"modern_deltanet"` preset key (defaults `false` for old configs). Expected
config subset for the primary 63M arm:

```json
{
  "vocab": 8192,
  "dim": 768,
  "layers": 8,
  "heads": 12,
  "ff": 1870,
  "max_seq": 512,
  "causal_sdpa": true,
  "modern_block": true,
  "modern_deltanet": true,
  "rope": true,
  "rmsnorm": true,
  "swiglu": true,
  "qk_norm": true,
  "value_residual": true,
  "gated_attn": true,
  "logit_softcap": 0.0,
  "linear_attn_ratio": 0.75,
  "hybrid_layers": null,
  "linear_attn_impl": "chunk",
  "linear_attn_chunk_size": 64,
  "linear_attn_conv_kernel": 4,
  "layer_types": ["linear", "linear", "linear", "full",
                  "linear", "linear", "linear", "full"]
}
```

- `transformer_from_config` / `transformer_from_config`-based loaders
  (`eval_dense.py`, `eval_pretrain.py`, `sample_dense.py`) rebuild the combo
  from the config, including old configs missing `modern_deltanet` and legacy
  dense configs missing all modern/hybrid keys.
- `architecture_mismatch` / `check_resume_architecture` now compare the full
  saved config including `layer_types` and the linear-attention
  `impl`/`chunk_size`/`conv_kernel` fields when present in the saved config
  (legacy configs without them remain compatible), in addition to size,
  `max_seq`, `causal_sdpa`, all six modern flags and `logit_softcap`.
  `modern_block`/`modern_deltanet` are derived preset aliases and are not
  compared on their own because the six flags + layer schedule determine the
  architecture.
- The trainer also retains its explicit `_hybrid_signature_from_checkpoint`
  check before loading weights for `--resume`/`--init`, and optimizer resume
  validation remains independent (`--optimizer`, lr/warmup/Muon flags).

## Design notes and bugs discovered

- `GatedDeltaNetBlock` previously took no modern flags and always used
  LayerNorm + GELU MLP. It now accepts optional `rmsnorm`/`swiglu` (default
  `False`, preserving all default keys/values) and `TransformerLM` passes its
  resolved `rmsnorm`/`swiglu` into both block types.
- **Latent bug found and fixed:** `forward_checkpointed()`'s legacy dense
  branch was selected whenever a model had no modern flags and no speedrun
  tricks, assuming `model.pos` exists and every block is a dense `Block`.
  Hybrid models without modern flags happened to work only because `rope` is a
  modern flag so `pos` still existed; the branch bypassed `embed()`. A
  `uses_hybrid` property was added and the legacy branch now requires no
  modern flags, no speedrun tricks **and** no linear layers, so hybrid models
  (including `eval_dense.py`, which always calls `forward_checkpointed`) use
  the unified embedding/value-residual/checkpoint path. Tests compare direct
  vs checkpointed forward for hybrid-only and modern-deltanet, both
  `causal_sdpa` false/true.
- `architecture_mismatch` previously omitted hybrid layer/implementation
  fields; the trainer's separate signature check covered resume in `main()`,
  but direct callers of `check_resume_architecture` would not catch a hybrid
  schedule change. Those fields are now included fail-closed.
- GDN's internal `RMSNorm` is left untouched (no float32 cast change) to
  preserve the confirmed DeltaNet numerics; only block-level norms use the
  modern `RMSNorm`.
- Value residual in a 3:1 hybrid has only two full-attention layers, so it
  adds just one scalar gate and only mixes the first full layer's value into
  the second full layer. This preserves the ResFormer rule without inventing a
  GDN value link.

## Risks / open questions

- **No GPU or training run yet.** Throughput of modern block + pure-PyTorch
  chunked GDN is unmeasured; both source arms were slower than dense
  (modern block ~1.99x wall, deltanet ~2.74x wall in their confirmations), so
  the combo may be substantially slower per token. Wall/tok/s must be recorded,
  not assumed.
- **Non-additivity risk:** both source wins are vs the dense baseline and may
  capture overlapping sample-efficiency gains. The combo must be screened
  against both single-arm winners, not only against dense, before any
  "stack wins" claim.
- **`ff=1870` is not a tensor-core-friendly multiple** (e.g. 128/256); chosen
  solely for nearest capacity match (`+0.0025%`). An optional follow-up can
  compare a round `ff` (e.g. 1920, +0.25%) for throughput if needed, but keep
  one pre-registered primary.
- **RoPE/full-only positional design:** removing the learned `pos` table while
  GDN layers have no RoPE relies on the causal short conv + recurrence for
  order on linear layers. That matches hybrid practice but is an assumption to
  inspect if quality regresses; a `rope=false` control retains learned pos for
  all layers (at +393,216 params unless ff re-matched).
- **Value residual/gated attention/QK-norm have tiny or no opportunity on the
  3:1 schedule** (only 2 full layers; 6 linear layers ignore them). They are
  included because the confirmed modern preset includes them, but ablating
  them off for the hybrid is a legitimate follow-up.
- **Hybrid config resume strictness:** saved configs from old branches that
  recorded `layer_types` differently or omitted it are handled
  backwards-compatibly, but a checkpoint trained with a different hybrid
  schedule now explicitly mismatches as intended. Pass the same
  `--modern-deltanet`/`--linear-attn-*`/`--arch` flags on resume.

## Proposed pre-registered single-seed screen / confirmation plan (no GPU run)

Nothing below was executed in this branch. Freeze seeds, corpus SHA and the
gate before launching any pod; destroy any pod after artifact download; no
per-arm tuning.

1. **Fixed recipe/data (same as Screen 2 / arch2 confirmation):**
   - one contiguous 1 GB `atomzero-corpus-v6` `tokens.bin` shard, SHA-256
     recorded per pod; tokenizer `data/chat_en_bpe8k.json`;
   - seq 512, batch 32, grad_accum 8 = 131,072 tokens/step; 3,052 steps =
     400,031,744 tokens;
   - AdamW lr 6e-4 cosine, warmup 16, betas (0.9, 0.95), eps 1e-8, wd 0.1,
     grad clip 1.0, `--causal-sdpa`, gradient checkpointing on;
   - final eval `research/eval_pretrain.py` on the same last 64 windows (and
     `eval_dense.py` for the same 64-chunk loss), fresh seed(s) distinct from
     all prior confirmations (propose `20270101` for the single-seed screen,
     `20270102..20270104` for confirmation).
2. **Arms (same frozen recipe, no tuning):**

   | Arm | Exact extra CLI | Params | Purpose |
   | --- | --- | ---: | --- |
   | `dense` | `--dim 768 --layers 8 --heads 12 --ff 3072` | 63,389,184 | baseline |
   | `modern` | `--modern-block --ff 2048` | 63,027,047 | confirmed modern winner |
   | `deltanet` | `--linear-attn-ratio 0.75 --linear-attn-impl chunk --linear-attn-chunk-size 64 --ff 2771` | 63,388,840 | confirmed hybrid winner |
   | `modern_deltanet` (primary) | `--modern-deltanet --ff 1870` (alias `--arch modern-deltanet`) | 63,390,761 | candidate stack |

   All arms share `--dim 768 --layers 8 --heads 12 --seq 512` and the frozen
   recipe. `logit_softcap` stays 0.0; optimizer stays default AdamW.
3. **Single-seed screen (cheap go/no-go, all arms kept even on failure):**
   - run all four arms at one fresh seed on one pod (or a shorter pre-declared
     token budget, e.g. 100-200M tokens, if spend/time constrained; document
     the exact budget before launch);
   - fail-closed validation: `params == expected_params`, config matches the
     expected subset above, 40-hex source commit, corpus hash, optimizer
     metadata, no non-finite loss; any mismatch is `NO-DATA`, never a win;
   - **screen gate:** `modern_deltanet` must be finite/valid and its final eval
     loss must beat `dense` by the pre-declared margin (suggest `<= dense -
     0.01` nats, same as Screen 2) and be no worse than the better of
     `modern`/`deltanet` by a pre-declared small tolerance (suggest `<=
     min(modern, deltanet) + 0.01` nats). If it loses to a single-arm winner,
     record the negative/non-additive result and do not launch confirmation.
4. **3-seed paired confirmation (only if single-seed screen passes):**
   - fresh pre-registered seeds `20270102`, `20270103`, `20270104`, same
     frozen 400M-token recipe, one pod sequential all arms per seed (or at
     minimum paired `dense` + `modern_deltanet`, with `modern` + `deltanet`
     kept as reference arms in the same run to test additivity);
   - **primary gate (same fail-closed style as arch2):** all runs VALID and
     config/param matched; all 3 per-seed `modern_deltanet - dense` eval-loss
     deltas `< 0`; mean delta `<= -0.01` nats; capacity match exact params and
     within 0.5% of dense baseline;
   - **secondary/additivity diagnostics:** per-seed delta vs `modern` and vs
     `deltanet`, 25/50/75/100% loss curves, tokens-to-target-loss, tok/s and
     wall ratio (report, not gate), peak memory, learned `value_gate` value
     (expected non-zero), all failures/non-finite runs in the table;
   - only a passed frozen gate supports promoting this stack beyond opt-in;
     no release/capability/ASI/RSI/Terminal-Bench claim follows.

## Verification performed (local CPU only)

```bash
PYTHONPATH=.:src python -m pytest \
  tests/test_modern_deltanet_stack.py tests/test_gated_deltanet_hybrid.py \
  tests/test_modern_block.py tests/test_modern_muon_combo.py \
  tests/test_transformer_causal.py tests/test_transformer_generate_penalty.py \
  tests/test_speedrun_tricks.py tests/test_ttt_memory.py \
  tests/test_muon_optimizer.py tests/test_architecture_screen2.py \
  tests/test_arch2_confirmation.py -q
# 491 passed

PYTHONPATH=.:src python -m py_compile research/train_dense_lm.py \
  research/eval_dense.py research/eval_pretrain.py research/sample_dense.py \
  src/atomzero/transformer.py src/atomzero/gated_deltanet.py \
  tests/test_modern_deltanet_stack.py
# passed
```

A bare `python -m pytest -q` full-suite collection currently stops on 3
pre-existing JEPA test files whose imports reference the absent
`research/jepa_text_probe.py` (unrelated to these files; the worktree was
clean at `f5d8a8cd` before this branch's changes). The focused architecture
suite above is the verification evidence for this change.

Focused tests in `tests/test_modern_deltanet_stack.py` cover CLI defaults/flags,
preset composition on both layer types, defaults preserved, forward/backward
shapes and finite gradients for chunk/recurrent and `causal_sdpa` variants,
causality, direct vs gradient-checkpointed forward, exact 63M parameter count
and nearest-`ff` arithmetic, config save/load/eval-loader roundtrip,
architecture/hybrid/checkpoint resume mismatch validation, AdamW checkpoint
save/load/resume continuation, optional Muon selectability, and a 4-step CPU
smoke train.
