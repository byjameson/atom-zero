# Modded-nanogpt style speedrun tricks

Status: implemented on `research/speedrun-tricks` (worktree
`C:\Users\biris\AppData\Local\Temp\opencode\speedrun_tricks_wt`) based on
`f2f6c3a2`, opt-in only, **default off**. Default `TransformerLM` /
`train_dense_lm.py` state-dict keys and logits are unchanged when no speedrun
flag is passed. No GPU or Lium runs were launched for this branch.

## What was added

`src/atomzero/transformer.py` gains three independently toggleable
modded-nanogpt style components and a combined preset:

| Component | Keyword / CLI flag | New state-dict keys | Init | Params at 63M |
| --- | --- | --- | --- | ---: |
| SmearGate | `smear_gate=True` / `--smear-gate` | `smear_gate` `(dim,)` | zeros | +768 |
| U-Net skips | `unet_skips=True` / `--unet-skips` | `skip_weights` `(layers // 2, dim)` | zeros | +3,072 |
| Bigram hash embedding | `bigram_hash=True` / `--bigram-hash` | `bigram_embed.weight` `(buckets, dim)` | normal(0, 0.02) | +1,572,864 at 2048 buckets |
| Preset (all three) | `speedrun_tricks=True` / `--speedrun-tricks` | all of the above | above | +1,576,704 |

`--bigram-buckets N` (default `2048`) sets the hash table size when
`--bigram-hash` / `--speedrun-tricks` is used. `--speedrun-tricks` forces all
three component flags on; use the individual flags for ablations (there is no
"preset minus one" switch).

`config_dict()` serializes all base fields plus:

```json
{
  "causal_sdpa": false,
  "speedrun_tricks": false,
  "smear_gate": false,
  "unet_skips": false,
  "bigram_hash": false,
  "bigram_buckets": 2048
}
```

`transformer_from_config()` rebuilds checkpoints with any combination of these
flags, and also loads legacy configs that lack the new keys (missing keys
default to off / `bigram_buckets=2048`). `research/eval_dense.py`,
`research/eval_pretrain.py` and `research/sample_dense.py` now construct models
through `transformer_from_config()`; `sample_dense.py` also calls
`model(x)` instead of replicating the legacy embedding/mask loop, so it works
with all tricks. `research/train_dense_lm.py` saves `model.config_dict()` and
on `--resume` exits with an explicit mismatch list if the checkpoint's
speedrun flags (or active bigram bucket count) differ from the current CLI
flags.

## Design notes

- **Default path:** with every speedrun flag false,
  `TransformerLM.forward` / `TransformerLM.embed` execute the same operations
  and own the same modules and state-dict key order as before (`tok`, `pos`,
  `blocks.{i}.{ln1,attn,ln2,mlp}`, `ln`, `head`; no extra parameters).
  `forward_checkpointed()` keeps the exact legacy embedding/mask/checkpoint
  loop when `uses_speedrun_tricks` is false. A frozen copy of the old
  `Block`/`TransformerLM` in `tests/test_speedrun_tricks.py` verifies equal
  keys and equal logits (`torch.equal`) with both explicit mask and
  `causal_sdpa=True`.
- **SmearGate:** applied to the token embedding (plus bigram embedding if
  enabled) before positional embeddings:
  `h = h + smear_gate * h_prev`, where `h_prev` is the previous position's
  embedding shifted right with a zeros row at position 0. `smear_gate` is a
  learned per-channel `(dim,)` parameter initialized to zeros, so when the
  flag is enabled the model starts exactly at the dense baseline and the gate
  still receives a nonzero gradient at step 0. Because positional embeddings
  are added *after* the smear step, the trick mixes only token embeddings and
  remains compatible with a RoPE implementation that replaces `pos` (this
  branch itself only changes the base legacy-`pos` model).
- **U-Net skips:** for `pairs = layers // 2`, the output of encoder layer
  `i` (`i < pairs`) is cached, and before decoder block `j = layers - 1 - i`
  the hidden state gets `h = h + skip_weights[i] * encoder_cache[i]`.
  `skip_weights` has shape `(pairs, dim)` and is initialized to zeros, so with
  the flag enabled and skip weights at init the model is identical to the
  dense baseline. Odd layer counts leave the middle layer unpaired; `layers <
  2` creates no `skip_weights` (no-op). Skips only combine same-position
  causal hidden states, so causality is preserved. Both the direct
  `TransformerLM.forward` and the gradient-checkpointed trainer path implement
  the same skip schedule; encoder activations are retained for the matching
  decoder block (small extra activation memory beyond per-block
  checkpointing).
- **Bigram hash embedding:** position `t` hashes `(x[t-1], x[t])` into a
  bucket id in `[0, bigram_buckets)` with deterministic integer mixing
  `(((prev * 1000003) ^ (x * 1000033)) % bigram_buckets)`; position 0 uses the
  out-of-vocabulary sentinel `vocab` as `prev`. The bucket embedding is added
  to the token embedding before smear and positional embeddings. It uses only
  the previous and current token, so it is causal. The table is initialized
  like other embeddings (`normal(0, 0.02)`), i.e. unlike the zero-init gate and
  skips it perturbs the initial logits when enabled.
- **Gradient checkpointing:** `forward_checkpointed()` handles all three
  tricks (including passing cached encoder states into later checkpointed
  blocks with `use_reentrant=False`) and matches direct `model(x)` logits.
  Tests backpropagate through both paths on CPU and assert nonzero gradients
  on `smear_gate`, `skip_weights`, `bigram_embed.weight` and encoder blocks.
- **Causality:** tests verify for every trick and the preset, with both
  explicit float mask and `causal_sdpa=True`, that changing tokens after
  position `k` does not change logits at positions `<= k`, and that a truncated
  prefix produces the same prefix logits.
- **Padding/packing:** unchanged; no document mask was added.

## Parameter counts at the 63M config

Config: `vocab=8192, dim=768, layers=8, heads=12, ff=3072, max_seq=512`
(counts from `sum(p.numel() for p in model.parameters())`, tied output head
counted once):

| Configuration | Params | Delta vs dense | Delta % |
| --- | ---: | ---: | ---: |
| Dense baseline | 63,389,184 | - | - |
| `--smear-gate` | 63,389,952 | +768 | +0.0012% |
| `--unet-skips` | 63,392,256 | +3,072 | +0.0048% |
| `--bigram-hash` (2048 buckets) | 64,962,048 | +1,572,864 | +2.48% |
| `--bigram-hash --bigram-buckets 4096` | 66,534,912 | +3,145,728 | +4.96% |
| `--speedrun-tricks` (2048 buckets) | 64,965,888 | +1,576,704 | +2.49% |

The smear gate and U-Net skips are essentially parameter-free. Bigram hash
dominates the parameter cost: `bigram_buckets * dim`. For a parameter-matched
bigram/preset control, note that dense `ff=3200` has
`63,389,184 + 8 * 2 * 768 * 128 = 64,962,048` parameters, exactly matching the
2048-bucket bigram arm and within 3,840 parameters (0.006%) of the full
preset.

## Expected benefit

These are the ingredients from the modded-nanogpt speedrun: cheap local
mixing (smear), cheap cross-depth feature reuse (U-Net skip), and a cheap
local n-gram lookup (hashed bigram embedding). In short-token-budget runs they
are intended to improve loss per token and loss per wall-clock second at almost
no parameter/FLOP overhead, with bigram hash potentially helping local
spelling/pattern prediction at the cost of the 2.5% table. This is a hypothesis
for the ablation below, **not a measured win**: no training runs have been
executed for this branch, and no capability/quality claim is made until the
pre-registered gate passes on frozen data.

## 63M ablation protocol (against the current dense baseline)

Goal: determine whether `--speedrun-tricks`, and which individual trick, beats
the current dense `TransformerLM` baseline under both **equal training tokens**
and **equal wall-clock** budgets. Freeze the protocol, data, seeds and gate
before launching any run.

1. **Fixed data/tokenizer/sampler:** use the same frozen pretraining corpus as
   the baseline (e.g. `data/scratch_corpus_v2/tokens.bin`, or the corpus of the
   specific baseline checkpoint), same tokenizer, `seq=512`, same
   `ChunkSampler` validation split (`val_chunks=64`). Record corpus path,
   byte size and SHA-256 in each run log. Do not change the corpus or val split
   between arms.
2. **Matched optimization and environment:** same `--dim 768 --layers 8
   --heads 12`, same `--batch`, `--grad-accum`, `--seq`, `--seed`,
   `--warmup`, `--lr`, `--steps`, `--total-steps`, `--save-every`,
   `--val-every`, `--causal-sdpa` choice, AdamW `betas=(0.9, 0.95)`,
   `weight_decay=0.1`, grad clip `1.0`, same GPU model, dtype/autocast and
   `torchrun` world size. Run all arms sequentially or in the same GPU class;
   do not compare a T4 arm to an A100 arm. Log the resolved `architecture`
   JSON from the trainer startup line for every run.
3. **Arms (same token budget, same seeds; primary comparisons):**
   - **A — dense baseline:** `--dim 768 --layers 8 --heads 12 --ff 3072`
     (63,389,184 params).
   - **B — smear only:** A + `--smear-gate`.
   - **C — U-Net skips only:** A + `--unet-skips`.
   - **D — bigram hash only:** A + `--bigram-hash --bigram-buckets 2048`
     (64,962,048 params).
   - **E — speedrun preset (primary):** A + `--speedrun-tricks
     --bigram-buckets 2048` (64,965,888 params).
   - **A' — parameter-matched dense control:** A with `--ff 3200`
     (64,962,048 params), to separate the effect of the extra bigram table from
     the architecture tricks. Compare A' against D and E, not only A against E.
   - Optional ablations if compute allows: `--smear-gate --unet-skips` (preset
     without bigram), `--speedrun-tricks --bigram-buckets 4096`, or preset
     minus one.
4. **Equal-token leg:** use the same scheduled token budget for every arm
   (e.g. `--steps 48828` with `--batch 1 --grad-accum 8 --seq 512` gives the
   same `seen * world >= steps * batch * grad_accum * seq * world` tokens for
   all arms, or stop by `--max-tokens` with an identical pre-declared target).
   Report validation loss on the fixed 64 held-out chunks at 25/50/75/100% of
   tokens and at the final step, using both `research/eval_dense.py`
   (cross-entropy on identical windows) and `research/eval_pretrain.py` (bpb on
   identical windows). Report tokens-to-target-loss (e.g. tokens to reach dense
   baseline final `val_loss` or a pre-declared target) for each arm.
5. **Equal-wall leg:** on the same GPU with the same batch/accum/seq settings,
   give every arm the same pre-declared wall-clock budget (e.g. 30 minutes or
   1 hour of training time after startup); checkpoint/evaluate at the last
   step completed before the cutoff and compare `val_loss` and tokens seen at
   that cutoff. Record throughput (`tok/s`), elapsed seconds, peak GPU memory
   and overhead ratio versus A. A trick that only wins at equal tokens but
   loses at equal wall-clock (for example due to bigram indexing or retained
   skip activations) is not a speedrun win.
6. **Seeds and reporting:** run at least seeds `2026, 2027, 2028` (single seed
   is a smoke test, not evidence). Report every arm/seed, exact param count,
   step, tokens seen, final train/val loss, perplexity, bpb, `tok/s`, peak
   memory, wall time, resolved config and gate logs. Keep failed/non-finite
   runs in the table. Do not drop slow or bad arms.
7. **Pre-registered gate (suggested; freeze exact thresholds before launch):**
   - Primary: mean held-out `val_loss` (same 64-chunk split, equal tokens) of E
     is lower than A across the pre-registered seeds, with no non-finite run
     and no seed worse than A by more than a small pre-declared tolerance
     (e.g. 0.01 nats). Secondary: E beats A' (parameter-matched dense) and
     improves equal-wall `val_loss` / tokens-to-target-loss.
   - Component gate: an individual flag is only promoted if it passes the same
     check against A on its own; a preset win driven only by the bigram table
     must be reported as such via the A' comparison.
   - Record the result, including negative results, in a run log/commit before
     changing any flag; only claim a speedrun/quality win if the gate passes on
     frozen data.
8. **Commands (tiny CPU smoke tests only; training requires CUDA as before):**

```bash
python -m pytest tests/test_speedrun_tricks.py tests/test_transformer_causal.py -q

# Example 63M arm flags (append to the standard train_dense_lm invocation):
python research/train_dense_lm.py --corpus data/scratch_corpus_v2/tokens.bin \
  --out checkpoints/speedrun-<arm>-s2026 --dim 768 --layers 8 --heads 12 \
  --ff 3072 --steps 48828 --batch 1 --grad-accum 8 --seq 512 --seed 2026 \
  --speedrun-tricks --bigram-buckets 2048 --save-every 500 --val-every 500
python research/eval_dense.py --checkpoint <ckpt>/model.pt \
  --corpus data/scratch_corpus_v2/tokens.bin
python research/eval_pretrain.py --checkpoint <ckpt> \
  --corpus data/scratch_corpus_v3/tokens.bin
```

## Caveats / open questions

- Bigram hash adds `buckets * dim` parameters; default 2048 buckets costs
  +2.48% params at 63M. Use `--bigram-buckets` to trade parameter/FLOP cost
  against hash collisions, and always include the `ff=3200` parameter-matched
  dense control when interpreting a bigram/preset win.
- SmearGate mixes the previous position's embedding from the current input
  window. During generation with `generate()`, windows are truncated to
  `max_seq`; at position 0 of a truncated window there is no previous token, so
  the gate sees the zero shift instead of the true preceding context (same
  pre-existing boundary behavior as absolute position embeddings).
- U-Net skips retain encoder hidden states until their mirrored decoder block;
  per-block gradient checkpointing recomputes blocks but these cached encoder
  activations still add some peak activation memory. Measure peak memory in
  the protocol.
- The U-Net implementation adds the encoder layer output to the hidden state
  *before* the paired decoder block, with per-channel vector skip weights
  (`layers // 2` pairs, middle layer unpaired for odd depth); other skip
  placement variants are not implemented.
- This branch only changes the base legacy-position-embedding `TransformerLM`
  (the base has no RoPE). Smear/bigram are applied to token embeddings before
  `pos`, so merging with a RoPE branch only needs `pos` removal in `embed()`;
  no speedrun code assumes learned positions.
- `train_dense_lm.py --resume` validates only the speedrun-trick fields
  (`smear_gate`, `unet_skips`, `bigram_hash`, active `bigram_buckets`) and not
  base shape fields or `causal_sdpa`; resume with mismatched base architecture
  still fails on `load_state_dict`. `--init` from a checkpoint with different
  speedrun features requires matching state-dict keys.
- Only `research/eval_dense.py`, `research/eval_pretrain.py`,
  `research/sample_dense.py` and `research/train_dense_lm.py` were taught to
  load/save speedrun configs. Other research/product scripts that construct
  `TransformerLM` directly from `cfg` (e.g. `adapter_runtime.py`,
  `dense_proposer.py`, `upcycle_model.py`, chat server/human loaders) would
  need to switch to `transformer_from_config()` before serving a speedrun
  checkpoint.
- No GPU/Lium runs were launched; all test evidence is CPU pytest plus
  `py_compile`.
