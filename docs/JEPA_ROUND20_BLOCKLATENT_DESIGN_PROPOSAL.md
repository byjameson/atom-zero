# JEPA Round20 Design Proposal — BlockLatent-JEPA (BLJ)

**Status: DESIGN PROPOSAL — FROZEN FOR STAGE 0 PREREG; NOT RUN, NO RESULT,
NO CLAIM.** No Stage 0 pilot, GPU/Lium pod, tuning grid or frozen-eval scoring
was launched for this document. Only the local Stage 0 package, CPU contract
tests and a tiny 2-step CPU smoke (explicitly not gate evidence; see the
Round20 prereg) are part of this branch. This is a local research screen, not
a capability, release, ASI/RSI or Terminal-Bench claim.

- **Date:** 2026-12-29
- **Branch:** `research/jepa-round20-blocklatent`
- **Worktree:** `C:\Users\biris\AppData\Local\Temp\opencode\jepa_blocklatent_wt`
- **Base (main `agent/dev`):** `9d6b2fde6b755a630f082eeaea6748fef6977f05`
  (contains merged Round19 fix `44e972c5` and the frozen Round19 package)
- **Independent design report followed:** `Design next JEPA branch`
  (session `ses_d3dc75dc0ffe3EvgzAtfnbZyGr`), **Rank 1 recommendation:
  BlockLatent-JEPA (BLJ)** — block-pooled future-latent prediction from
  block-causal history with an EMA target projector and SIGReg.
- **Round19 reference (frozen, unmodified):** `docs/JEPA_ROUND19_STAGE0_RESULT.md`,
  `research/jepa_round19_stage0_config.json`,
  `research/jepa_newdirection_slices_manifest.json`.
- **Companion Stage 0 prereg:** `docs/JEPA_ROUND20_STAGE0_PREREG.md` (frozen
  before launch).

---

## 1. Executive summary

Round19 Stage 0 (LM-Latent-JEPA / LLJ) was a valid **NO-GO**
(`integrity_ok = true`, 9/9 runs, 1526 steps / 50,003,968 tokens each). Its
auxiliary head learned a real predictive objective (probe prediction gain
~0.51 over copy, high latent rank) and beat its permuted-target control
(mean `latent_dyn - latent_perm = -0.030674` nats, 3/3 seeds negative), but it
**degraded held-out LM NLL on all 3 seeds**: mean `latent_dyn - base` on D0 =
**+0.069744 nats** (threshold `<= -0.005`; per-seed deltas +0.066352,
+0.062740, +0.080140). The frozen rule therefore stopped Stage 1; no tuning,
rerun, extra seed or Lium spend followed.

Read-only diagnosis in the design report identified the mechanism: Round19's
per-token final-hidden next-latent pressure compressed the exact 384-d final
hidden state fed to the tied LM head. On the 64 D0 windows, base final-hidden
effective rank was **179.9 / 180.2 / 181.3** (energy fraction ~0.938, adjacent
`cos(h_t, h_{t+1})` ~0.329); `latent_dyn` compressed it to **61.5 / 60.4 /
60.8** (~0.34x base; energy ~0.887; adjacent cosine ~0.474), and
`latent_perm` to **50.7 / 49.8 / 50.4** (~0.28x base). The auxiliary gradient
mildly opposed CE (global cosine -0.059; final `ln` cosine -0.278), and the
R19 health gate (effective rank >= 3.0) could not detect a 3x compression of
the trunk representation. The head also conditioned directly on the tied
token embedding `e(x_{t+1})`, sending auxiliary gradient into that embedding.

**Round20 hypothesis (BLJ).** Replacing per-token next-hidden pressure with a
**coarse 32-token block-level masked-future objective** changes the objective
geometry: only one 64-d prediction per block is trained from block-causal
history (15 next-block pairs per 512-token window), using an online projector
and a detached EMA target projector, with SIGReg on valid predicted block
latents. The predictor receives **no future token ids or token embeddings**
and the head never touches the tied token embedding. The auxiliary pressure
is much lower dimensional and cannot directly require token-to-token hidden
smoothness; the primary risk targeted is therefore the Round19 compression
failure. The predicted outcome is preserved trunk hidden rank and directional
held-out LM NLL improvement on a fresh FineWeb-Edu slice versus the exact
CE-only base, with a paired permuted-block-target control (`block_perm`)
isolating genuine block-transition prediction from generic extra-parameter
regularization.

Stage 0 is a local **screen only** on the RTX 3050 6GB at $0. It is not a
capability claim; a PASS only says the frozen local 9-run pilot warrants a
separate, newly preregistered confirmation (and never authorizes a Lium pod or
frozen-eval tuning by itself).

---

## 2. Provenance and mechanistic motivation

### 2.1 What Round19 showed (frozen artifacts, read-only)

| Arm (3 seeds) | D0 NLL mean | delta vs base | final hidden eff. rank on D0 | energy frac. | adjacent h cosine |
|---|---:|---:|---:|---:|---:|
| `base` | 3.593488 | 0.000000 | 179.9 / 180.2 / 181.3 | .938 / .937 / .939 | .328 / .330 / .329 |
| `latent_dyn` | 3.663232 | **+0.069744** | 61.5 / 60.4 / 60.8 | .889 / .885 / .887 | .477 / .474 / .474 |
| `latent_perm` | 3.693906 | +0.100418 | 50.7 / 49.8 / 50.4 | .882 / .879 / .884 | .388 / .385 / .386 |

The degradation was present early and persistent (e.g. seed 20261251 step 101:
base CE 5.6126 vs `latent_dyn` 5.7420; final CE 3.61 vs 3.6866); the harder the
auxiliary target was to fit (`perm`), the worse the LM CE. The R19 frozen
`S0-G1` probe only required effective rank >= 3.0 / energy >= 0.05 and passed
even though the base representation had ~180 effective dimensions. This is
why Round20 adds an explicit **trunk hidden-rank preservation** gate on both
the fixed E0 probe batch and the fresh eval slice.

### 2.2 What BLJ changes relative to Round19 H1

| Dimension | Round19 H1 (`latent_dyn`) | Round20 BLJ (`block_dyn`) |
|---|---|---|
| Pressure geometry | every token transition (511/window) on final hidden `h_t` | 15 block pairs/window on mean-pooled block summaries `m_k` (32 tokens) |
| Head input | `[h_t ; e(x_{t+1})]` (uses tied token embedding) | pooled hidden `m_k` only; 64-d latent; **no future token ids/embeddings** |
| Predictor | residual MLP `h_t + MLP(LN([h_t;e]))` (121,920 params) | causal GRU(64->64) over block latents + Linear(64->64) (29,120 params) |
| Target | stop-grad `h_{t+1}` | stop-grad EMA-projected next block `E_ema(m_{k+1})` (decay 0.996, frozen) |
| Anti-collapse | optional/not in gate | SIGReg on valid predicted block latents, weight 0.1 (in primary objective) |
| Mask | transitions touching EOS | pair `(k,k+1)` valid iff both 32-token blocks are EOS-free |
| Failure seen | final hidden rank 180 -> 61; NLL +0.069744 | test whether coarse block pressure preserves trunk rank and helps NLL |

The design is directly rooted in the H2 Block-JEPA sketch in
`docs/JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md` (H2 lines ~223-241: block
pooling, block-causal predictor, EMA target encoder, SIGReg, mask/EOS
handling) and in the independent ranked design report; it replaces H2's
multi-slot `StepEncoder`/MSE sketch with the report's frozen Rank 1 exact
specification (32-token mean-pooled summary, 64-d projector, GRU predictor,
EMA target projector, SmoothL1 beta 1.0 + SIGReg, three arms x three fresh
seeds).

### 2.3 Dead ends / consumed evidence not repeated

- Applied JEPA synthetic `skills_v24` loop R1-R18 / E1-E14 / seeds 0-69 is
  consumed; retired mechanisms (same-step dense-teacher hidden MSE, R15 OLR,
  R16 soft-outcome top-k, R17 EMA multi-target/shuffled, R18 FSV
  gold/masked teacher, looped transformer, TTT residual as primary, dense
  retrieval JEPA reranker) are not repeated.
- Round19 H1 per-token next-latent SmoothL1 (`latent_dyn`, `latent_perm`,
  `sigreg_only`) is consumed evidence; its frozen package is not modified.
- Adjacent non-JEPA branches `research/mtp-heads` and
  `research/tied-future-head` already own future-token / MTP supervision;
  BLJ does not use future token ids/embeddings as predictor input.

---

## 3. Exact frozen architecture and parameter budget

### 3.1 Trunk (identical to Round19 base / P15 Modern+Muon)

`TransformerLM` P15: vocab 8192, dim 384, layers 6, heads 6, ff 1024,
max_seq 512, `modern_block=True` (RoPE, RMSNorm, SwiGLU, QK-norm, value
residual, gated attention), `causal_sdpa=True`, no gradient checkpointing,
tied token embedding/head. Exact trunk parameters: **13,791,401** (identical
across all 3 arms; default forward/state dict/logits unchanged; eval remains
trunk-only with `params = 13,791,401`).

### 3.2 Block pooling (no parameters)

For input tokens `x` ``(B, 512)`` and final normalized hidden states
`h = model.ln(trunk(x))` ``(B, 512, 384)``:

```
block size = 32 tokens;  seq 512 => S = 16 blocks
m_k = mean_{j=0..31} h[:, 32k + j, :]        (B, 16, 384), no parameters
15 next-block pairs per window: (k -> k+1), k = 0..14
```

### 3.3 Online projector `E` (trainable)

```
E(m) = LayerNorm_64(Linear_384_to_64(m)), Linear bias included
```

Parameters: Linear `384*64 + 64 = 24,640`; LayerNorm affine `64 + 64 = 128`;
total **24,768 trainable**.

### 3.4 Predictor (trainable, block-causal, no future tokens)

```
z_k        = E(m_k)                          for k = 0..14 (source blocks)
h_seq      = GRU(input_size=64, hidden_size=64, num_layers=1,
                 batch_first=True)(z_0..z_14)
pred_{k+1} = Linear_64_to_64(h_seq_k)        k = 0..14 (15 predictions/window)
```

Parameters: GRU `3 * (64*64 + 64*64 + 64 + 64) = 24,960`; Linear
`64*64 + 64 = 4,160`; total **29,120 trainable**. Prediction at position `k`
depends only on `z_0..z_k` (causal GRU) and never receives future token ids,
future embeddings or future hidden summaries as input.

### 3.5 Target projector `E_ema` (frozen EMA copy of E)

- Initialized as an exact copy of `E` after online projector initialization.
- All parameters `requires_grad = False`; excluded from the head optimizer and
  Muon/trunk optimizer; 24,768 frozen parameters.
- Update after **each optimizer step** (after trunk and head optimizer steps):
  `theta_ema <- 0.996 * theta_ema + 0.004 * theta_E` for every `E` parameter
  (Linear weight/bias + LayerNorm weight/bias).
- Target for block `k+1`: `z*_{k+1} = stopgrad(E_ema(m_{k+1}.detach()))`.
  No gradient flows through the target or into target blocks' EMA projection.

### 3.6 Trainable head module layout (`src/atomzero/jepa_block.py`)

`BlockJepaHead` owns `projector` (E), `predictor` (GRU + Linear), and
`ema_projector` (E_ema). Its `state_dict` contains all three; `head_params`
counts trainable parameters only (53,888) and `ema_projector_params` counts
the frozen projector (24,768). The head never owns or references the tied
token embedding; its state dict has no `tok`/`embed` keys.

### 3.7 Exact parameter counts

| Component | Trainable | Frozen | Total |
|---|---:|---:|---:|
| Trunk P15 Modern+Muon | 13,791,401 | 0 | 13,791,401 |
| Online projector E | 24,768 | 0 | 24,768 |
| GRU predictor + Linear | 29,120 | 0 | 29,120 |
| **Block head trainable total** | **53,888** | 0 | 53,888 |
| Target projector E_ema | 0 | 24,768 | 24,768 |
| **All extra params incl. frozen EMA** | | | **78,656** |

- Total trainable: **13,845,289** = 13,791,401 + 53,888.
- Trainable head overhead: **+0.391%** of trunk (53,888 / 13,791,401 =
  0.390736%, rounded to 0.391%).
- All extra params incl. frozen EMA: **+0.570%** of trunk (78,656 /
  13,791,401 = 0.570326%, rounded to 0.570%).
- Base arm: trunk 13,791,401, head 0, EMA 0, total trainable 13,791,401,
  extra 0.

---

## 4. Objective and exact valid mask

```
L_block      = mean_{(b,k) valid} SmoothL1(pred_{k+1}, stopgrad(z*_{k+1}), beta=1.0)
NLL(z_pred)  = SIGReg(z_pred_valid)  # atomzero.jepa.sigreg, 256 directions,
                                     # seed 0, 17 knots, t_max 3.0, 64-d
L            = CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid)
```

- **Valid block pair mask (precise):** partition the 512 input tokens `x` into
  16 blocks of 32 tokens: block `k` is `x[b, 32k : 32k+32]`. Define
  `has_eos[b, k] = any(x[b, 32k : 32k+32] == END_ID=2)`. Pair `(k, k+1)` for
  `k = 0..14` is valid iff `not has_eos[b, k] and not has_eos[b, k+1]` — i.e.
  **both blocks of a pair must be EOS-free**. Invalid pairs contribute neither
  loss nor SIGReg samples; `L_block` is the mean over valid pairs (scalar 64-d
  SmoothL1 per pair, then mean over valid pairs).
- **Copy baseline:** `L_copy = SmoothL1(z_k, stopgrad(z*_{k+1}), beta=1.0)` on
  the same valid pairs, where `z_k = E(m_k)` is the current-block online
  latent (detached for the metric). `prediction_gain = 1 - L_block / L_copy`.
- **Permuted-block control (`block_perm`):** identical head/params/objective/
  mask; the target `z*_{k+1}` of row `b` is taken from batch row `(b + 1) % B`
  (`torch.roll` along batch dim), while the valid mask is still computed from
  row `b` so numerator/denominator and loss profile match `block_dyn`. For
  `B=1` the shift wraps to the same row.
- **No future-token leakage / no embedding input:** the head consumes only
  pooled final hidden summaries `m_k` (blocks `0..14` online; next blocks
  `1..15` only through frozen `E_ema` as detached targets). No token ids or
  token embeddings are passed to E, the GRU, or the output Linear. The tied
  token embedding receives **no direct auxiliary gradient** from the head
  (auxiliary loss backpropagated with a detached hidden leaf writes no
  gradient to `model.tok.weight`; the head owns no embedding parameters); the
  trunk receives the intended representation-shaping gradient indirectly
  through `h = model.ln(trunk(x))`.
- **Stop-gradient:** target = `z* = E_ema(m_next.detach()).detach()`; target
  tensors have `requires_grad = False`, E_ema parameters have
  `requires_grad = False` and no gradients after backward.

---

## 5. Trainer / optimizer / schedule / initialization

| Item | Frozen value |
|---|---|
| Recipe | identical to R19 Stage 0 P15 base: seq 512, batch 16, grad_accum 4 -> 32,768 tokens/step; 1526 steps = **50,003,968 tokens/run** |
| Trunk optimizer | Muon lr 0.02, momentum 0.95, ns_steps 5, Nesterov, wd 0.1, scale standard on 2D hidden matrices; AdamW lr 6e-4, betas (0.9, 0.95), eps 1e-8, wd 0.1 on embeddings/norms/1D/head; warmup 16, cosine schedule; trunk grad clip norm 1.0 |
| Head optimizer | separate AdamW over the 53,888 trainable head params only (E + predictor); lr base 6e-4, betas (0.9, 0.95), eps 1e-8, wd 0.1; same warmup (16) + cosine shape `lr_at(step,total,6e-4,warmup)` as trunk; separate grad clip norm 1.0; EMA projector and all trunk params excluded from head optimizer; head excluded from Muon/trunk optimizer |
| EMA update | after each training optimizer step (after trunk and head updates): all E_ema params `= 0.996 * old + 0.004 * online E` |
| Head init | separate `torch.Generator` seeded `seed + 1,000,003`; Linear/GRU weights normal(0, 0.02), all biases 0, LayerNorm affine weight=1/bias=0; E_ema exact copy of E; global torch RNG state preserved so trunk init is bit-identical across arms |
| Data order | same `ChunkSampler` seed per seed across arms; `torch.manual_seed(seed)` trunk init; no extra global RNG consumption in block paths; deterministic replay verified by runner/aggregate |
| Default-off base | `--jepa-mode none` (default) builds no head/optimizer/extra RNG, logs baseline-key-exact rows, writes payload key-exact to R19 base, and is CPU-tested bit-exact against `research/train_dense_lm.py` |
| Logging / saving | log every 20 steps, val_every 0, save_every 1526 (final-only checkpoint), causal SDPA, no gradient checkpointing; ASCII-safe JSON logs; base rows key-exact, block rows add `ce_loss`, `jepa_aux_loss`, `block_loss`, `sigreg_loss`, `copy_loss`, `block_prediction_gain`, `jepa_valid_pairs`, `head_lr`, `jepa_mode` |
| Implementation | new `src/atomzero/jepa_block.py`, sibling `research/train_lm_block_jepa.py`, sibling `research/eval_lm_block_jepa.py`, new builder/manifest/runner/schema/aggregate; frozen R19 files untouched |

---

## 6. Arms, fresh seeds, fresh eval slice, and no-overlap

### 6.1 Arms x seeds = 9 runs, one attempt each, no reruns after scoring

| Arm | Mode (`--jepa-mode`) | Variant | Objective | Trunk | Head trainable | EMA frozen | Total trainable | Extra incl. frozen |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `base` | `none` (default-off, exact R19 base) | base | CE only | 13,791,401 | 0 | 0 | 13,791,401 | 0 |
| `block_dyn` (**PRIMARY**) | `block_next` | `block_dyn` | `CE + 1.0*L_block + 0.1*SIGReg(z_pred_valid)` with truthful next-block EMA target | 13,791,401 | 53,888 | 24,768 | 13,845,289 | 78,656 |
| `block_perm` (control) | `block_perm` | `block_perm` | same mask/params/loss, target block paired with batch row `(b+1)%B` | 13,791,401 | 53,888 | 24,768 | 13,845,289 | 78,656 |

Run order: seed-major, `base`, `block_dyn`, `block_perm` for each seed.
No lambda/beta/block-size/proj-width/predictor-width/EMA-decay grid.

### 6.2 Fresh seeds

- **Stage 0 required seeds:** **20261301, 20261302, 20261303**.
- **Reserved later Stage 1 seeds (not used in Stage 0):** **20261311,
  20261312, 20261313**.
- Forbidden consumed seed ranges: `0-69`, `20261221-20261237`, and R19 Stage0
  consumed `20261251-20261253`. No seed dropping, no extra seeds, no seed
  selection/tuning after scoring.
- Fail-closed seed freshness scan (mirroring R19 semantics) scans current
  main repo + all git worktrees tracked/untracked text files (excluding only
  the runner-owned artifacts tree, with ignored old artifacts not treated as
  tracked inputs), top-level temp text files, and `git log --all` history for
  all six tokens `20261301-20261303` and `20261311-20261313`; the Round20
  design/prereg/config/schema/runner/aggregate/slice-manifest/tests that
  declare the seeds by design are allowlisted; any occurrence outside the
  allowlist or any forbidden hit fails closed. The scan artifact records
  allowed block and zero forbidden hits.

### 6.3 Fresh evaluation slice `dev_fineweb_r20`

- **Source:** `byjameson/atom-zero-corpus-v6` `tokens.bin` (full bytes
  12,000,007,500; full tokens 6,000,003,750; SHA-256
  `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`),
  FineWeb-Edu block `[0, 3,807,655,081)`, Source domain `fineweb_edu`.
- **Token range:** `[1,500,000,000, 1,500,032,832)` (32,832 tokens = 64
  non-overlapping windows x 513 tokens; x=ids[:-1], y=ids[1:], token-mean
  CE/bpb).
- **Byte range:** `3,000,000,000-3,000,065,663` inclusive (65,664 bytes,
  uint16-le).
- **Frozen SHA-256 (fetched/verified 2026-12-29):**
  `b05dfc9985e1b45e54226db3c0b346ccddbf953c4872f700be940f561c66f2fc`
  (decoded ids min 2, max 8187; prefix SHA-256
  `4ef99f087fc4b348786f818f1334ea8129ccf0dece5847905ffc659d5f75b1cc`).
- **R20 slice manifest:** `research/jepa_round20_slices_manifest.json`,
  schema `atomzero.jepa_round20.slices.manifest.v1`, frozen status; embeds
  the pinned R19 manifest reference and all seven reserved R19 slice
  ranges/SHAs. Only `dev_fineweb_r20` is scored in Stage 0; no other slice is
  opened or scored.
- **No-overlap proof (integer token ranges + SHA pins):** `dev_fineweb_r20`
  is `[1.500B, 1.500032832B)`, strictly disjoint from:
  - training shard (and therefore E0, the last 64 windows of shard 1):
    `[0, 500,000,000)`;
  - Round19 D0 `dev_fineweb`: `[1,000,000,000, 1,000,032,832)`;
  - `fresh_fineweb_far`: `[2,000,000,000, 2,000,032,832)`;
  - all R19 reserved Stage 1 slices: `fresh_wikitext` 3,857,655,081+,
    `fresh_code` 4,445,402,910+, `fresh_math` 5,185,404,244+,
    `fresh_smoltalk` 5,484,863,513+, `fresh_ultrachat` 5,854,864,123+.
  All R19 reserved slices remain unscored in Stage 0 (`reserved_r19_slices_scored
  == []`; `fresh_domains == {}`; `fresh_macro == null`).
- **E0 co-metric:** standard `research/eval_pretrain.py --windows 64 --seq
  512` last-64 windows of shard 1 (inside `[0, 500,000,000)`), reported
  alongside `dev_fineweb_r20` and never tuned or gated for direction.
- **Training data:** exactly the same first 1GB shard `[0, 500,000,000)` as
  R19 (`data/corpus_v6_shard_1gb.bin`, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`),
  tokenizer `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.

---

## 7. Stage 0 gates (fail-closed; exact boundary semantics)

All gate conditions are evaluated on the 9 frozen runs (3 arms x 3 seeds).
Any integrity failure -> **NO-DATA**; otherwise **PASS** iff G1 and G2 are
both true; else **NO-GO**.

### G0 — integrity

- 9/9 runs complete **1526 steps / 50,003,968 tokens**, finite losses.
- Exact frozen configs/CLI/model configs/params: `base` trunk 13,791,401 /
  head 0 / EMA 0 / total 13,791,401 / extra 0; block arms trunk 13,791,401 +
  trainable head 53,888 + frozen EMA projector 24,768 / total trainable
  13,845,289 / extra incl. frozen 78,656.
- Per-seed initial trunk hash equality across arms; per-seed data-order
  equality (order hash + sampler state + deterministic replay); E0/probe
  window hashes identical across runs; fresh-slice SHA-256 pinned match;
  manifest no-overlap checks; no reserved R19 slice scored; seed scan ok and
  no forbidden seeds; checkpoint file SHA-256 matches run/eval records; no
  missing/extra/duplicate/tampered artifacts.

### G1 — mechanics/health (primary `block_dyn`, all 3 seeds)

- Block probe on the fixed first-8 E0 windows: predicted **and** target 64-d
  block latents satisfy `effective_rank >= 5.0`, `energy_fraction >= 0.05`,
  and `mean_cosine <= 0.95`.
- Block prediction gain over copy baseline `1 - L_block / L_copy >= 0.10`
  (copy = current block latent `z_k` predicting next target `z*_{k+1}`).
- Trunk hidden-rank preservation on **both** the fixed first-8 E0 probe
  batch and the fresh slice (`dev_fineweb_r20`): per seed, primary
  (`block_dyn`) final-hidden `effective_rank >= 0.75 * base` final-hidden
  `effective_rank`, and primary final-hidden `energy_fraction >= 0.85`.
- CE finite (all runs); base final fresh-slice NLL `< 6.0` nats (all base
  seeds sanity anchor).

### G2 — directional signal (`dev_fineweb_r20`, paired over 3 seeds)

- Paired mean `Delta_fresh = NLL_block_dyn(dev_fineweb_r20) -
  NLL_base(dev_fineweb_r20) <= -0.005` nats.
- At least **2/3** per-seed `Delta_fresh < 0`.
- Mean `block_dyn` fresh NLL `<` mean `block_perm` fresh NLL **and** at least
  **2/3** paired deltas `(block_dyn - block_perm) < 0`.

### Boundary semantics

`<=`/`>=` threshold comparisons apply `+1e-12` tolerance in the pass direction:
`Delta_fresh <= -0.005 + 1e-12`; block `effective_rank >= 5.0 - 1e-12`;
`energy_fraction >= 0.05 - 1e-12`; `mean_cosine <= 0.95 + 1e-12`;
prediction gain `>= 0.10 - 1e-12`; hidden-rank ratio `>= 0.75 - 1e-12`;
primary hidden `energy_fraction >= 0.85 - 1e-12`. Strict per-seed deltas
`< 0`, mean-vs-perm strict `<`, and base fresh NLL `< 6.0` remain strict.

### Failure interpretation

- **NO-DATA** (any config/manifest/artifact/G0 failure): invalid experiment;
  fix only technical integrity under identical frozen flags or record blocker;
  no tuning/rerun-after-scoring. No claim.
- **PASS** (G0+G1+G2): local screen says the block-level objective preserves
  trunk representation (hidden-rank/energy + block health) and improves fresh
  NLL vs base with directional specificity vs permuted-block control. It does
  NOT authorize a Lium pod by itself; any confirmation requires a separately
  frozen prereg.
- **NO-GO** (valid integrity but G1 or G2 false): record exact deltas, health,
  hidden-rank ratios and blocker; do not spend paid compute, do not tune on
  this consumed slice, do not add seeds; next action must be a newly
  preregistered hypothesis. Specific readable failure modes:
  - hidden-rank ratio < 0.75 or energy < 0.85 -> block pressure still
    compresses the trunk readout representation;
  - block rank/energy/cosine or prediction gain fails -> block latent
    dynamics is collapsed/trivial (copy-like) rather than predictive;
  - block health passes but `Delta_fresh > -0.005` or < 2/3 negative -> real
    block prediction does not improve held-out LM NLL at this scale/budget;
  - `block_dyn` fails to beat `block_perm` -> effect is generic extra
    parameters/regularization, not block-transition correspondence.

---

## 8. No-tuning policy

Frozen before launch: all seeds, arms, exact model, exact recipe, block size
32, projector/predictor width 64, EMA decay 0.996, SmoothL1 beta 1.0, weights
1.0/0.1, SIGReg constants, thresholds, +1e-12 boundary tolerance, fresh slice
`dev_fineweb_r20`, eval protocol, probe batch and gate rules. No lambda/beta/
block-size/hidden/EMA grid; no seed dropping/adding/selection; no reruns after
scoring; no frozen-eval tuning; no Stage 1 reserved slice opened. The runner
only skips complete valid artifacts and refuses invalid/tampered/partial
artifacts fail-closed. No result doc is created at freeze; any result requires
a separate `docs/JEPA_ROUND20_STAGE0_RESULT.md` written after all 9 runs.

---

## 9. Budget, local-only scope, and non-gating diagnostics

- **Hardware/cost:** local NVIDIA GeForce RTX 3050 6GB Laptop GPU only,
  **$0**, no Lium/AWS/pod code, no TTL. Estimate **~4.0-5.5 h sequential** for
  9 runs x 1526 steps (~50M tokens/run; R19 measured ~31.6k tok/s steady on
  the same P15 model; block head adds a small pooled-GRU overhead). Peak GPU
  memory expected similar to R19 (~2.6 GiB). Final-only checkpoints (~125 MB
  each) keep disk to ~1.5 GB artifacts incl. 1GB shard.
- **Non-gating diagnostics:** E0 NLL co-metric, paired seed deltas/95% t-CI,
  fresh-slice block probe metrics (diagnostic), per-seed block loss/SIGReg/
  copy/gain training curves, throughput/wall/peak memory. These never gate
  and are not used for selection.
- **Scope:** Stage 0 is a local screen only; no result is claimed at prereg
  freeze; no capability/release/ASI/RSI/Terminal-Bench claim follows.

---

## 10. Frozen file map (created on this branch)

| Path | Purpose |
|---|---|
| `docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md` | this design proposal |
| `docs/JEPA_ROUND20_STAGE0_PREREG.md` | frozen Stage 0 prereg + file pins |
| `src/atomzero/jepa_block.py` | block pooling, E/E_ema, GRU predictor, masked loss, SIGReg, block/hidden probes |
| `research/train_lm_block_jepa.py` | sibling trainer, default-off `none` bit-exact baseline + `block_next`/`block_perm` |
| `research/eval_lm_block_jepa.py` | trunk-only eval (E0 + `dev_fineweb_r20`) + block/hidden probes |
| `research/build_jepa_blocklatent_slices.py` | R20 slice builder/verifier (reads frozen R19 manifest read-only) |
| `research/jepa_round20_slices_manifest.json` | frozen R20 slice manifest |
| `research/jepa_round20_stage0_config.json` | frozen Stage 0 config + pins |
| `research/jepa_round20_stage0_schema.py` | fail-closed config/artifact validation |
| `research/jepa_round20_stage0_runner.py` | local sequential runner + preflight seed scan |
| `research/jepa_round20_stage0_aggregate.py` | fail-closed G0/G1/G2 aggregate |
| `tests/test_jepa_block.py` | CPU contract tests + tiny 2-step CPU smoke (not gate evidence) |

Frozen Round19 files (`docs/JEPA_ROUND19_*`,
`research/jepa_round19_stage0_*`, `research/jepa_newdirection_slices_*`,
`artifacts/jepa_round19_stage0/*`, `src/atomzero/jepa_lm.py`,
`research/train_dense_lm.py`, `research/eval_lm_jepa.py`,
`research/build_jepa_lm_slices.py`, `src/atomzero/transformer.py`, etc.) are
not modified; Round20 reuses their read-only interfaces.
