# Modern block + Muon optimizer combination arm

Status: implemented locally on branch `research/modern-muon-combo` (worktree
`C:\Users\biris\AppData\Local\Temp\opencode\modern_muon_wt`), based on
`f2f6c3a2`. It merges the two Architecture Screen 1 winners:

- modern block: `research/modern-block-upgrades`, commit `f6c68778`
  (`docs/MODERN_BLOCK_UPGRADES.md`);
- Muon optimizer: `research/muon-optimizer`, commit `5ae28263`
  (`docs/MUON_OPTIMIZER.md`).

Both source arms branch from `f2f6c3a2`; the only merge conflict was in
`research/train_dense_lm.py` (resume checks and run startup logging) and both
sides were kept. No GPU, Lium, network or push was used.

## Exact flags

Enable the combined arm with both existing opt-in flags:

```bash
--modern-block --optimizer muon
```

(`--arch modern` is the existing alias for `--modern-block`.)

Parameter-matched 63M combined example (proposed; hyperparameters are not yet
tuned for the combination):

```bash
python research/train_dense_lm.py \
  --corpus data/scratch_corpus_v6/tokens.bin \
  --out checkpoints/atom-zero-63m-modern-muon \
  --dim 768 --layers 8 --heads 12 --ff 2048 --seq 512 \
  --batch 32 --grad-accum 8 --steps 45777 --lr 6e-4 --warmup 16 \
  --modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 \
  --muon-ns-steps 5 --save-every 500 --log-every 20 --val-every 500 \
  --resume
```

All existing flags and defaults are preserved: `--optimizer` defaults to
`adamw`, `--arch` to `transformer`, every modern flag to off/0.0, and all
Muon flags keep the values from the Muon arm (`--muon-lr 0.02`,
`--muon-momentum 0.95`, `--muon-ns-steps 5`, `--muon-wd` unset -> `0.1`,
`--muon-scale standard`, Nesterov on).

## Compatibility matrix

| Invocation | Architecture | Optimizer | Params (63M config) | Behavior vs source arm |
| --- | --- | --- | ---: | --- |
| no new flags | legacy dense (`ff=3072`) | AdamW | 63,389,184 | unchanged baseline: same keys, logits, AdamW step |
| `--modern-block` (or `--arch modern`) | modern preset | AdamW | 63,027,047 at `--ff 2048` | unchanged modern-only model/config/AdamW |
| `--optimizer muon` | legacy dense | MuonAdamW | 63,389,184 at `--ff 3072` | unchanged muon-only routing and behavior |
| `--modern-block --optimizer muon` | modern preset | MuonAdamW | 63,027,047 at `--ff 2048` | combined arm |

Resume checks now run both existing guards: the saved architecture config must
match the current modern flags (`architecture_mismatch`), and the saved
`optimizer_name` must match `--optimizer` (`check_resume_optimizer`). The run
startup JSON includes both `"architecture"` and `"optimizer"` (plus the Muon
config when enabled). Checkpoints store `config = model.config_dict()`,
`optimizer_name`, and `optimizer_config`; old checkpoints without
`optimizer_name` still default to AdamW, and old configs without modern keys
still default to the legacy architecture.

## Muon parameter groups with the modern block

Routing still uses the single Muon rule: a parameter goes to Muon iff it is 2D
and its module path is not an embedding/output head (`tok`, `pos`, `head`,
`embed`, `embedding`). For the combined 63M model (`dim=768, layers=8,
heads=12, ff=2048`) this gives:

| Group | Params | Tensors | Parameters |
| --- | ---: | ---: | --- |
| Muon (`use_muon=True`) | 56,696,832 | 48 | per layer: `attn.in_proj_weight`, `attn.out_proj.weight`, `mlp.gate_proj.weight`, `mlp.up_proj.weight`, `mlp.down_proj.weight`, `attn_gate.weight` |
| AdamW (`use_muon=False`) | 6,330,215 | 65 | `tok.weight` (tied with `head.weight`), RMSNorm weights `ln1`, `ln2`, `ln`, QK-norm weights `q_norm`, `k_norm`, all biases, scalar `value_gate` (layers 1..7) |

Notes:
- RoPE removes `pos.weight` from the model entirely.
- QK-norm and value-residual parameters are 1D (or scalar), so they safely
  stay on AdamW.
- `attn_gate.weight` is a 2D hidden `Linear(dim, heads)` projection, so the
  existing rule routes it to Muon; `attn_gate.bias` stays on AdamW. If a later
  ablation wants the gate on AdamW, add it to the non-Muon tokens explicitly.
- All other parameters keep AdamW exactly as in the Muon branch; both groups
  keep separate warmup+cosine schedules on the base lr (`--lr`) and Muon lr
  (`--muon-lr`).

## Verification performed (local CPU only)

Commands from the worktree:

```bash
python -m pytest -q tests/test_modern_muon_combo.py \
  tests/test_modern_block.py tests/test_muon_optimizer.py \
  tests/test_transformer_causal.py tests/test_transformer_generate_penalty.py
# 73 passed in 32.54s

python -m py_compile research/train_dense_lm.py research/eval_dense.py \
  research/eval_pretrain.py research/sample_dense.py src/atomzero/muon.py \
  src/atomzero/transformer.py tests/test_modern_muon_combo.py
# passed
```

`tests/test_modern_muon_combo.py` adds focused coverage for:
- parser defaults and combined flags (`--modern-block` + `--optimizer muon`,
  `--arch modern` alias, Muon flags);
- default dense baseline unchanged (keys, config, AdamW bit-identical step,
  63,389,184 params);
- modern-only unchanged (AdamW default, preset config, 63,027,047 params at
  `ff=2048`, architecture mismatch detection);
- muon-only unchanged (legacy keys/config, exact legacy Muon vs AdamW routing,
  legacy checkpointing path);
- combined parameter-group partitioning and per-group optimizer state shapes
  for every modern module (attention, SwiGLU, QK-norm, value residual, gated
  attention, tied embedding);
- combined direct vs gradient-checkpointed forward, backward, optimizer step,
  and save/load checkpoint roundtrip for both `causal_sdpa=False` and `True`,
  including resume architecture/optimizer checks;
- legacy/single-arm checkpoint compatibility;
- a 4-step CPU-only smoke train on synthetic tokens with a tiny modern model
  (`vocab=64, dim=32, layers=2, heads=4, ff=48, seq=16`, batch 2,
  `muon_ns_steps=3`): losses `[4.1552, 4.1707, 4.1572, 4.1349]`, all
  parameters finite, Muon and AdamW parameters both updated.

The trainer entry point still requires CUDA as before; the CPU smoke exercises
the same trainer components (`build_optimizer`, `forward_checkpointed`,
`lr_at`, gradient clipping, backward/step) directly on CPU without adding a
new device flag.

## Limitations and caveats

- No real training or GPU throughput measurement has been run for the
  combined arm; all results above are unit/integration tests plus a tiny CPU
  smoke.
- Combined hyperparameters (especially Muon lr/scale against the modern block)
  are untuned. `ff=2048` is used only to keep SwiGLU parameter-matched at
  63,027,047; `ff=3072` gives 81,901,415 params.
- Resume requires the same modern flags and optimizer name; like the Muon arm,
  Muon hyperparameters are read from the CLI on resume, so pass the same
  `--muon-*`, `--lr`, `--warmup`, and step values.
- `--init` still warm-starts weights with a fresh optimizer and does not run
  the resume architecture mismatch check (existing behavior).
- Muon adds Newton-Schulz work on 48 matrices instead of 32 in the dense arm
  because SwiGLU adds the third MLP projection and gated attention adds
  `attn_gate.weight`; measure `tok_s` before claiming an equal-token win at
  equal wall-clock.

## Recommended next step: multi-seed confirmation package

Before any capability/quality claim, run a frozen, pre-registered
multi-seed confirmation on the target GPU or free compute:

1. **Arms (same frozen corpus, tokenizer, seq 512, batch/accum, token budget,
   warmup, schedule shape, seeds `2026, 2027, 2028`):**
   - dense baseline: `--ff 3072` (AdamW, 63,389,184 params);
   - modern-only: `--modern-block --ff 2048` (AdamW, 63,027,047 params);
   - Muon-only: `--ff 3072 --optimizer muon` (63,389,184 params);
   - combined: `--modern-block --ff 2048 --optimizer muon` (63,027,047
     params).
2. **Small screen first:** short equal-token screen (e.g. 50-200M tokens) for
   combined `--muon-lr` in `{0.01, 0.02, 0.04}` (and optionally `--muon-scale
   rms` at `0.2 * lr`) to avoid freezing an untuned optimizer lr; pre-register
   how the winner is chosen and keep all runs.
3. **Pre-register the gate:** primary metric held-out cross-entropy on the same
   64-chunk `eval_dense.py` split (plus `eval_pretrain.py` bpb) at equal tokens;
   combined must beat both single-arm winners by a pre-declared margin in mean
   val loss across seeds, win on a majority of seeds, and have all runs finite.
   Also run the equal-wall-clock comparison using measured `tok_s` and record
   per-group parameter fractions, config, optimizer metadata, hashes, and
   failures. Only then promote the combination beyond opt-in.
