# JEPA Round21 Stage 0 Prereg -- Local LC-BLJ Pilot (P15, RTX 3050)

**Status: Stage 0 PREREG -- frozen pending audit/launch; NOT RUN, NO RESULT.**
No Stage 0 pilot run, no GPU/Lium pod, no tuning grid and no frozen-eval
scoring was launched for this document. Only the local Stage 0 package, CPU
contract tests and a tiny CPU build smoke (explicitly not gate evidence;
Section 11) were run. This is a screen prereg, not a capability, release,
ASI/RSI or Terminal-Bench claim.

- **Date:** 2026-12-29
- **Branch:** `research/jepa-round21-lc-blj`
- **Worktree:** `C:/Users/biris/AppData/Local/Temp/opencode/jepa_lcblj_wt`
- **Base (main `agent/dev`):** `45eabec3de042db235f7de4c98590b45db3637d6`
  (contains merged Round19 package/results and frozen Round20 package files
  imported byte-identically from R20 head `a3d9dd28`; see Section 12)
- **Design proposal:** `docs/JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md`
  SHA-256 `927d0eb527cf686d6ca7d870fa87a44d9ef0706579506029f80adb36dd3f39c1`
- **Independent design report followed:** `%TEMP%/opencode/jepa_round21_design.md`
  (moved into this package before preflight per design hygiene note), Rank 1
  LC-BLJ (Latent-Coupled BlockLatent-JEPA)
- **Frozen Stage 0 config:** `research/jepa_round21_stage0_config.json`
  SHA-256 `b01ed61df2a1fa3d987a7ceb26c0589952e854d3b1d5e7000d3d7f95d1f8c014`
  (raw = LF; canonical JSON SHA-256
  `9e756a373a2458bec0c0047d8fe14a091d2a58b765710e1e38c3257d5f996179`)
- **Frozen R21 slice manifest:** `research/jepa_round21_slices_manifest.json`
  SHA-256 `407118e1ed26b396b3c6f985e351349c22ddd2e89fa70f0ea22f89772cf21504`
- **Frozen R19 slice manifest reference:**
  `research/jepa_newdirection_slices_manifest.json` SHA-256
  `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`
  (read-only; not modified)
- **Frozen R20 slice manifest reference:**
  `research/jepa_round20_slices_manifest.json` SHA-256
  `8b9f605040081df7e20c59eaa3c614667c36275e08c852864e1569273a2459ce`
  (read-only; not modified)
- **Target hardware:** local NVIDIA GeForce RTX 3050 6GB Laptop GPU (local
  only; no paid cloud/Lium code in this package)

## 1. Hypothesis and scope

**H-LC / Rank 1 (primary, LC-BLJ).** Round19 H1 applied per-token next-hidden
pressure and compressed the readout hidden state (~180 -> ~61 effective rank),
degrading D0 NLL by +0.069744 nats. Round20 BLJ moved to a coarse 32-token
block objective (15 pairs/window on 64-d block latents, GRU predictor, EMA
target, SmoothL1 + SIGReg, permuted control), but its predicted latent is
discarded at inference and only weakly anchored to language content. Round21
LC-BLJ keeps the frozen Round20 BLJ backbone exactly and adds a small
training-only light token decoder `D: 64 -> 384` whose vocabulary logits are
`F.linear(D(pred_{k+1}), tok_weight.detach())`, scored by next-block bag-of-
tokens cross entropy (`0.1 * L_dec_bag`). Hypothesis: forcing the predicted
block latent to carry next-block token content aligns the auxiliary gradient
with CE and yields a fresh-slice held-out NLL improvement over CE-only base
and the same-seed Round20 BLJ control (`blj_only`) while beating the permuted
correspondence control (`lc_perm`) and preserving trunk hidden rank.

This Stage 0 local pilot is a **screen only**: it is not a world-model,
planning, capability, product, release, ASI/RSI or Terminal-Bench claim. A
local PASS only justifies considering a separately preregistered 63M
follow-up; it does not authorize any Lium/paid launch by itself.

## 2. Frozen recipe (P15 Modern+Muon, local RTX 3050)

| Item | Frozen value |
|---|---|
| Model | P15: vocab 8192, dim 384, layers 6, heads 6, ff 1024, max_seq 512, `modern_block=True` (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated attention), `causal_sdpa=True`, no gradient checkpointing; P15 config matches frozen R20 P15 |
| Trunk params | **13,791,401** (exactly identical across all 4 arms) |
| Blocking | 32 tokens/block, seq 512 => **S = 16 blocks**; mean-pool final `h = model.ln(trunk(x))` within each block => `m_k (B,16,384)`, no parameters; **15 next-block pairs/window** `(k -> k+1), k=0..14` |
| Online projector `E` | `Linear(384 -> 64)` (bias) + `LayerNorm(64)`: `24,640 + 128 =` **24,768 trainable** |
| Predictor | `GRU(input=64, hidden=64, num_layers=1, batch_first=True)` over `z_0..z_14` + `Linear(64 -> 64)`: `24,960 + 4,160 =` **29,120 trainable** |
| Decoder `D` (LC arms only) | `Linear(64 -> 384, bias)`: `24,960` trainable; **no embedding parameters**; vocabulary logits `F.linear(D(pred), tok_weight.detach())`; `tok_weight` always detached in the head so auxiliary gradient cannot enter the tied token embedding |
| Head trainable total | `blj_only`: **53,888** (`+0.391%`); `lc_dyn`/`lc_perm`: **78,848** (`+0.572%`; 78,848 / 13,791,401 = 0.571718%) |
| Target projector `E_ema` | EMA copy of `E` (decay **0.996**, update after each optimizer step); **24,768 frozen** (`requires_grad=False`, excluded from optimizer); target `z*_{k+1}=stopgrad(E_ema(m_{k+1}))` (LayerNorm inside `E_ema`; no additional L2 normalization) |
| Total trainable | `blj_only`: **13,845,289** = 13,791,401 + 53,888; `lc_dyn`/`lc_perm`: **13,870,249** = 13,791,401 + 78,848 |
| Extra params incl. frozen EMA | `blj_only`: **78,656** (`+0.570%`); `lc_dyn`/`lc_perm`: **103,616** (`+0.751%`) |
| Objective (base) | `L = CE` (default-off, bit-exact frozen R20/R19 base path) |
| Objective (`blj_only`) | `L = CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid)` (exact R20 BLJ, bit-exact to frozen R20 `block_next`/`block_dyn`) |
| Objective (`lc_dyn`/`lc_perm`) | `L = CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid) + 0.1 * L_dec_bag` |
| Block loss | `L_block = mean_valid SmoothL1(pred_{k+1}, stopgrad(z*_{k+1}), beta=1.0)` |
| Copy baseline | `L_copy = SmoothL1(z_k, stopgrad(z*_{k+1}), beta=1.0)` on same valid pairs (`z_k = E(m_k)` current-block latent, detached); `prediction_gain = 1 - L_block/L_copy` |
| Decoder target bag (labels only) | For valid pair `(b,k)`, token ids `x[b, 32(k+1):32(k+2)]` (32 EOS-free tokens by mask); no token ids/embeddings are inputs to `E`, GRU or `D` input |
| Decoder loss `L_dec_bag` | One `V=8192` logits vector per valid pair from `pred_{k+1}`; `L_dec_bag = mean over valid pairs and 32 target tokens of cross-entropy` (equivalently CE against the empirical next-block token histogram). Uniform reference `ln(8192) = 9.010913` nats |
| Valid block-pair mask | Partition `x` into 16 blocks of 32 tokens; block `k` has EOS iff any token in `x[:, 32k:32k+32] == END_ID=2`; pair `(k,k+1)` valid iff **both blocks k and k+1 are EOS-free**; invalid pairs contribute no loss/SIGReg/decoder/EMA gradient; last column not a pair |
| SIGReg | `atomzero.jepa.sigreg`: 256 deterministic directions (seed 0), 17 knots, `t_max = 3.0` on flattened valid predicted 64-d block latents `(N_valid, 64)` |
| Primary arm | `lc_dyn` (`--jepa-mode block_dec_next`), variant `lc_dyn` |
| Permuted control | `lc_perm` (`--jepa-mode block_dec_perm`), same head/params/mask/loss profile; next-block EMA target **and** next-block decoder bag ids from batch row `(b+1)%B`; mask stays row `b`; B=1 wraps to itself |
| Round20 control | `blj_only` (`--jepa-mode block_next`), exact frozen Round20 BLJ `block_dyn` (head 53,888, no decoder) |
| Base arm | `base` (`--jepa-mode none`, default-off) = CE only; bit-exact to frozen R20 trainer `--jepa-mode none` (checkpoint bytes tested identical) |
| Steps / tokens | seq 512, batch 16, grad_accum 4 -> **32,768 tokens/step**; **1526 steps = 50,003,968 tokens/run** |
| Trunk optimizer | Muon (`--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`, Nesterov) on 2D hidden matrices; AdamW lr `6e-4`, betas `(0.9, 0.95)`, eps `1e-8`, wd `0.1` on embeddings/norms/1D/head; warmup 16, cosine; grad clip 1.0 |
| Head optimizer | Separate AdamW over trainable head params only (`blj_only`: 53,888/10 tensors; `lc_dyn`/`lc_perm`: 78,848/12 tensors incl decoder): lr base `6e-4`, betas `(0.9, 0.95)`, eps `1e-8`, wd `0.1`, same warmup (16) + cosine shape `lr_at(step,total,6e-4,warmup)` as trunk; separate grad clip norm 1.0; excluded from Muon/trunk optimizer; EMA projector excluded (4 frozen tensors) |
| EMA update | After each training optimizer step (after trunk+head steps and scaler update): `E_ema <- 0.996 * E_ema + 0.004 * E` for every projector param (Linear weight/bias + LayerNorm weight/bias) |
| Head init | Separate `torch.Generator` seeded `seed + 1,000,003`; Linear/GRU/decoder weights normal(0, 0.02), all biases 0 (incl GRU `bias_ih_l0`/`bias_hh_l0` and decoder bias), LayerNorm affine 1/0; `E_ema` exact copy of `E`; global torch RNG preserved so trunk init bit-identical across arms for same seed; spec RNG-stream regression tested |
| Data order | Same `ChunkSampler` seed per seed across arms (`torch.manual_seed(seed)` trunk init); no extra global RNG consumption in block/LC paths; data-order hash + sampler state + deterministic replay verified |
| Logging / saving | log every 20 steps, val_every 0, save_every 1526 (final-only checkpoint), causal SDPA, no gradient checkpointing; ASCII-safe JSON logs; base rows baseline-key-exact; `blj_only` rows/payload key-exact vs frozen R20 block rows; LC rows add `decoder_loss`, `decoder_ce`, `decoder_perm_ce`, `decoder_top1`, `decoder_target_entropy` |
| Seeds | **20270451, 20270452, 20270453** (3 paired fresh seeds); reserved later Stage1 seeds **20270461, 20270462, 20270463** untouched |
| Arms x seeds | `base`, `blj_only`, `lc_dyn` (primary), `lc_perm` x 3 seeds = **12 runs**, seed-major run order, one attempt each, no reruns after scoring |

## 3. Arms (exact differences)

| Arm | Trainer `--jepa-mode` | Variant | Objective | Trunk | Head trainable | Decoder | EMA frozen | Total trainable | Extra incl. frozen |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `base` | `none` | base | CE only (default-off) | 13,791,401 | 0 | 0 | 0 | 13,791,401 | 0 |
| `blj_only` | `block_next` | `block_dyn` | `CE + 1.0*L_block + 0.1*SIGReg` (exact R20 BLJ, no decoder) | 13,791,401 | 53,888 | 0 | 24,768 | 13,845,289 | 78,656 |
| `lc_dyn` (**PRIMARY**) | `block_dec_next` | `lc_dyn` | `CE + 1.0*L_block + 0.1*SIGReg + 0.1*L_dec_bag` truthful EMA + bag targets | 13,791,401 | 78,848 | 24,960 | 24,768 | 13,870,249 | 103,616 |
| `lc_perm` (control) | `block_dec_perm` | `lc_perm` | same mask/params/loss, EMA + bag targets from row `(b+1)%B` | 13,791,401 | 78,848 | 24,960 | 24,768 | 13,870,249 | 103,616 |

Trainer guards fail closed: `--jepa-mode none` rejects all non-default JEPA
flags including `--jepa-dec-weight`; `block_next` rejects `--jepa-dec-weight`;
`block_dec_next`/`block_dec_perm` require exactly `--jepa-dec-weight 0.1`,
`--jepa-weight 1.0`, `--jepa-sigreg-weight 0.1`, `--block-size 32`,
`--proj-dim 64`, `--pred-hidden 64`, `--ema-decay 0.996`; `--ddp` rejected
with any JEPA mode. No lambda/beta/block-size/width/EMA/decoder-weight grid.

### 3.1 Pre-freeze ambiguity resolutions (flagged for audit)

1. **Bag decoder loss:** the decoder emits a single 8192-way logits vector per
   valid pair `(b,k)` from `pred_{k+1}`; `L_dec_bag` is the mean CE over the
   32 target token ids of block `k+1` (mean over valid pairs and 32 tokens),
   i.e. cross-entropy against the empirical next-block token histogram. One
   logits vector per pair, not one per token; future ids are labels only.
2. **Log fields:** `decoder_ce` is raw `L_dec_bag`; `decoder_loss = 0.1 *
   decoder_ce` is the weighted term included in `jepa_aux_loss = block_loss +
   0.1*sigreg_loss + 0.1*decoder_ce` (LC rows; `blj_only` keeps R20 formula).
   `decoder_ce`/`decoder_perm_ce` in training rows refer to the arm's
   optimized bag target (truthful for `lc_dyn`, row-permuted for `lc_perm`)
   and the opposite pairing as diagnostic, respectively; `decoder_top1` is
   top-1 accuracy against the optimized bag target; target entropy is in nats.
3. **Target normalization:** `target` is stop-gradient `E_ema(m_{k+1})`; the
   `LayerNorm(64)` inside `E_ema` is the only normalization. No extra L2
   normalization of targets or predictions. The decoder consumes the raw
   64-d predictor output `pred_{k+1}` (no extra norm before `D`), projects to
   384-d, and multiplies by the detached tied `model.tok.weight` `(8192,384)`.
4. **Probe semantics:** fixed first-8 E0 windows block/decoder probes always
   use truthful pairing regardless of training arm; decoder probe reports
   `decoder_ce_truthful`, `decoder_ce_permuted`, `decoder_uniform_ce=ln(8192)`,
   `decoder_ce_gain_vs_uniform = 1 - ce_truthful/uniform`, top-1/top-5
   accuracy on truthful targets, `target_token_entropy`, prediction entropy
   mean, and a non-gating linear ridge probe (`ridge=0.01`, bias unregularized,
   even valid pairs train / odd test, predicting 32-token mean target token
   embedding from predicted vs source block latent). Fresh-slice block/decoder
   probes are non-gating diagnostics. Base/blj_only skip decoder probe with
   status `skipped_no_decoder`, `decoder_probe=null`.
5. **Per-window NLL:** `per_window_nll` arrays of length 64 are stored in
   `e0` and `dev_fineweb_r21` eval entries (and top-level `per_window_nll`
   alias); aggregate reports deterministic paired per-window delta bootstrap
   CIs (500 resamples, fixed RNG seeds) as non-gating diagnostics only.
6. **Base bit-parity reference:** on main `45eabec3` the newer
   `train_dense_lm.py` persists an opt-in default-off `depth_mix="none"`
   metadata key when invoked directly; the R21 base is bit-exact to the frozen
   R20 trainer base (`research/train_lm_block_jepa.py --jepa-mode none`, P15
   config without `depth_mix`) as required by the R20/R21 package spec.
   No model weights/architecture/optimizer differ (P15 trunk 13,791,401).
7. **Forbidden seed ranges:** in addition to prior consumed blocks
   (`0-69`, `20261221-20261237`, `20261251-20261253`, R20 consumed
   `20261301-20261303`, R20 reserved `20261311-20261313`), all 2027xx seeds
   outside the R21 candidate/reserved window are forbidden
   (`20270101-20270450`, `20270454-20270460`, `20270464-20991231`), covering
   prior 2027 work including `20270101+` and `20270212+`.

## 4. Fresh slices, corpus and overlap checks

Training uses only the first 1 GB shard of `byjameson/atom-zero-corpus-v6`
`tokens.bin`: tokens `[0, 500,000,000)`, 1,000,000,000 bytes, SHA-256
`ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
full file 12,000,007,500 bytes / 6,000,003,750 tokens, SHA-256
`76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`.
Tokenizer `data/chat_en_bpe8k.json` SHA-256
`158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`,
551,291 bytes.

Fresh Stage 0 slice `dev_fineweb_r21` (fetched and SHA-verified 2026-12-29):

| Slice | Role | Domain | Token start | Token end (excl) | Byte range (inclusive) | SHA-256 |
|---|---|---|---:|---:|---|---|
| `dev_fineweb_r21` | `stage0_local_pilot_only` | `fineweb_edu` | 1,750,000,000 | 1,750,032,832 | 3,500,000,000-3,500,065,663 | `c26a8d08b4daf01b203089b9cec9dc505b95f4f7ab857758292d8612d4141741` |

- Protocol: 64 non-overlapping windows of 513 tokens = 32,832 tokens /
  65,664 bytes (uint16-le); x=ids[:-1], y=ids[1:], token-mean CE/bpb exactly
  like `eval_pretrain.py`; decoded ids in [2, 8191], prefix SHA-256
  `d20cc4a28c4015811a2f3e5b1da26eec462e279f38114207c8b661adce49e426`;
  decoded prefix begins `" the three containers to the group, as well as
  whole vegetables, ..."`.
- **Integer-disjoint** from training shard `[0, 500,000,000)` (contains E0),
  Round19 D0 `[1,000,000,000, 1,000,032,832)`, Round20 `dev_fineweb_r20`
  `[1,500,000,000, 1,500,032,832)`, `fresh_fineweb_far`
  `[2,000,000,000, 2,000,032,832)` and all seven reserved R19 slices
  (`fresh_wikitext` 3,857,655,081+, `fresh_code` 4,445,402,910+,
  `fresh_math` 5,185,404,244+, `fresh_smoltalk` 5,484,863,513+,
  `fresh_ultrachat` 5,854,864,123+). Slice lies inside `fineweb_edu` source
  block `[0, 3,807,655,081)`.
- **Stage 0 scores ONLY `dev_fineweb_r21`**; no reserved R19/R20 slice is
  opened or scored (`reserved_r19_slices_scored == []`, `fresh_domains == {}`,
  `fresh_macro == null`), asserted fail-closed by eval/schema/aggregate.
- **E0 co-metric:** standard `research/eval_pretrain.py --windows 64 --seq
  512` protocol on the last 64 windows of shard 1 (inside `[0,500M)`); reported
  alongside `dev_fineweb_r21`, never tuned or gated for direction.
- **Frozen R21 manifest** contains only `dev_fineweb_r21` and embeds pinned
  read-only R19/R20 manifest references (`r19_reference`, `r20_reference`)
  and SHA-256 pins; builder never modifies R19/R20 files.
- **Consumed-evidence separations:** no `skills_v24` files, no E1-E14 splits,
  no seeds 0-69, no 20261221-20261237, no R19 seeds 20261251-53, no R20 seeds
  20261301-03 or reserved 20261311-13; retired mechanisms not repeated.

## 5. Seed freshness scan receipt

- Required Stage 0 seeds: `20270451, 20270452, 20270453`.
- Reserved later Stage 1 seeds (scanned too): `20270461, 20270462, 20270463`.
- Forbidden consumed seed ranges: `[0,69]`, `[20261221,20261237]`,
  `[20261251,20261253]`, `[20261301,20261303]`, `[20261311,20261313]`,
  `[20270101,20270450]`, `[20270454,20270460]`, `[20270464,20991231]`.
- Method (`research/jepa_round21_stage0_runner.py --preflight-only`, fail
  closed): tracked + untracked text scan of main repo and all git worktrees,
  top-level temp text files, and `git log --all -G` history scan; the
  runner-owned artifacts tree (`<workspace>/artifacts/jepa_round21_stage0`)
  is excluded from the file scan while seed-bearing files elsewhere fail
  closed; old ignored artifact directories are not treated as tracked inputs.
  The Round21 design/prereg/config/schema/runner/aggregate/slice-manifest/
  builder/trainer/eval/head/tests declaring seeds by design are allowlisted;
  any occurrence outside the allowlist or any forbidden hit fails closed. An
  existing valid `seed_scan.json` artifact is strict-loaded, validated and
  reused byte-for-byte across restarts; invalid/tampered artifacts or fresh
  forbidden hit fail closed; `run.json` seed-scan hash linkage re-verified on
  SKIP. The design report was moved from temp top-level into the allowlisted
  `docs/JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md` before preflight.
- Result at pre-launch preflight (pre-commit, receipt under
  `%TEMP%/opencode/jepa_round21_build_tmp/preflight_final.json`):
  `python research/jepa_round21_stage0_runner.py --preflight-only` -> rc 0,
  `ok = true`, `problems = []`, config raw/LF/canonical pins match, source
  pins ok, R21/R19/R20 slice manifests ok, tokenizer ok, CLI help ok, CPU
  param audit ok (trunk 13,791,401; blj_only 53,888+24,768=78,656 extra;
  lc 78,848+24,768=103,616 extra incl decoder 24,960), **0 forbidden hits**,
  **114 allowlisted hits**, **78 worktrees** scanned (main repo and this
  worktree included), temp top-level scanned, git history checked. The
  runner re-runs the scan fail-closed before training and refuses to launch
  on any forbidden hit.

## 6. Eval metrics and mechanism probes

- **Primary metric:** `dev_fineweb_r21` token-mean NLL (`eval_lm_block_jepa_dec.py`,
  64 windows, seq 512, strict trunk-only load; head/decoder never affects
  logits) and bpb; E0 co-metric identical protocol; per-window NLL arrays
  (64) stored for both.
- **Block probe (block/LC arms, fixed first 8 E0 windows):**
  R20-compatible `block_dec_mechanism_probe` / `block_mechanism_probe`:
  valid-pair predicted and target 64-d block-latent collapse metrics
  (`effective_rank`, `energy_fraction`, `mean_cosine`), `L_block` vs copy
  baseline `L_copy` and `prediction_gain = 1 - L_block/L_copy`, SIGReg;
  fresh-slice block probe recorded as non-gating diagnostic. Base arm skips
  (`skipped_no_jepa_head`, `probes=null`).
- **Decoder probe (LC arms only, fixed first 8 E0 windows; skipped for
  base/blj_only with `skipped_no_decoder`):** truthful vs row-permuted
  next-block bag CE, uniform reference, CE gain vs uniform, top-1/top-5
  accuracy, target token entropy, prediction entropy sanity, and non-gating
  block-content ridge linear probe; fresh-slice decoder probe is non-gating.
- **Hidden-rank probe (all arms):** `trunk_hidden_rank_probe` on final
  normalized hidden `h = model.ln(trunk(x))` at non-EOS token positions of
  `x = window[:, :-1]`, on the fixed first-8 E0 probe batch AND on the
  64-window fresh slice; reports effective rank / energy fraction / mean
  cosine and window hashes.
- **Non-gating diagnostics:** E0 NLL, paired seed deltas/95% t-CIs, paired
  per-window bootstrap CIs, training block/SIGReg/copy/gain/decoder curves,
  throughput, wall seconds, peak memory, fresh-slice block/decoder probes,
  fresh decoder linear probe.

## 7. Stage 0 gates (frozen; fail-closed)

**Boundary semantics:** `<=`/`>=` threshold comparisons apply `+1e-12`
tolerance in the pass direction: `delta_fresh <= -0.005 + 1e-12`; block
`effective_rank >= 5.0 - 1e-12`; `energy_fraction >= 0.05 - 1e-12`;
`mean_cosine <= 0.95 + 1e-12`; `prediction_gain >= 0.10 - 1e-12`;
`decoder_ce_truthful <= 8.0 + 1e-12`; hidden rank ratio
`>= 0.75 - 1e-12`; hidden `energy_fraction >= 0.85 - 1e-12`. Strict:
`decoder_ce_truthful + 1e-12 < decoder_ce_permuted`, per-seed deltas `< 0`,
mean comparisons `<`, and base fresh NLL `< 6.0` remain strict. Compare
unrounded floats; round only for display.

- **S0-G0 integrity:** 12/12 runs complete 1526 steps / 50,003,968 tokens,
  finite losses; exact frozen configs/CLI flags/model configs/params:
  `base` trunk 13,791,401 / head 0 / decoder 0 / EMA 0 / total 13,791,401 /
  extra 0; `blj_only` trunk 13,791,401 / head 53,888 / decoder 0 / EMA 24,768
  / total 13,845,289 / extra 78,656; `lc_dyn` and `lc_perm` trunk 13,791,401 /
  head 78,848 / decoder 24,960 / EMA 24,768 / total 13,870,249 / extra
  103,616; per-seed initial trunk hash equality across all 4 arms; per-seed
  data-order equality (order hash + sampler state + deterministic replay);
  E0/probe window hashes identical across arms; fresh-slice SHA-256 pinned
  match; manifest no-overlap checks (vs shard, R19 and R20 slices); no
  reserved R19/R20 slice scored; seed scan ok/no forbidden seeds; checkpoint
  file SHA matches run/eval records; no missing/extra/duplicate/tampered
  artifacts; head owns no embedding params and decoder detached from
  `tok.weight`.
- **S0-G1 mechanics/health (primary `lc_dyn`, all 3 seeds):**
  - params exact (trunk 13,791,401; head 78,848 incl decoder 24,960; EMA
    24,768; total trainable 13,870,249; extra 103,616);
  - block probe on fixed first-8 E0 windows: predicted AND target latents
    `effective_rank >= 5.0`, `energy_fraction >= 0.05`, `mean_cosine <= 0.95`;
    block prediction gain over copy baseline `>= 0.10`;
  - decoder health: truthful next-block bag CE `<= 8.0` nats (>=1.01 nats
    better than uniform `ln(8192)=9.010913`) AND strictly lower than
    row-permuted-target decoder CE on the same probe;
  - hidden-rank preservation on BOTH fixed first-8 E0 probe batch AND fresh
    slice: per seed primary final-hidden `effective_rank >= 0.75 * base`
    final-hidden `effective_rank` (same seed) and `energy_fraction >= 0.85`
    on both;
  - CE finite; base final fresh-slice NLL `< 6.0` nats (all 3 base seeds);
  - all head/decoder params exact; no NaN/Inf.
- **S0-G2 directional signal + specificity (fresh slice, paired over 3 seeds):**
  - **vs CE-only base:** paired mean `delta_base = NLL_lc_dyn - NLL_base <=
    -0.005` nats; at least **2/3** per-seed `delta_base < 0`;
  - **vs permuted control:** mean `lc_dyn` fresh NLL < mean `lc_perm` fresh
    NLL AND at least **2/3** paired deltas `(lc_dyn - lc_perm) < 0`;
  - **vs same-seed R20 control (`blj_only`):** mean `lc_dyn` fresh NLL < mean
    `blj_only` fresh NLL AND at least **2/3** paired deltas `(lc_dyn -
    blj_only) < 0`.
- **Verdicts:** any config/manifest/artifact/G0 integrity failure ->
  **NO-DATA** (fail closed, exit 1; fix only technical integrity under
  identical frozen flags or record blocker, no tuning/rerun-after-scoring).
  Otherwise **PASS** iff S0-G1 and S0-G2 all true; else **NO-GO** (valid
  integrity, exit 0; record exact paired deltas/health/blocker; do not spend
  paid compute; no tuning on consumed data; next action = new preregistered
  hypothesis).

**Readable failure mapping:** decoder gate fails -> latent still cannot carry
token content (collapse/under-constrained); hidden rank < 0.75 or energy <
0.85 -> compression/readout harm; decoder healthy & hidden healthy but delta
base fails -> real content-grounded block prediction still does not improve
held-out NLL at this scale/budget (closes latent side-loss pretraining JEPA at
P15, pivot to architecture/on-path or H3/H4); lc_dyn >= blj_only or fails
perm -> effect not attributable to content coupling; invalid -> fix only
technical integrity under frozen flags.

## 8. No-tuning policy (no-tuning)

Frozen before launch: seeds, arms, model, recipe, block size 32, widths 64,
EMA decay 0.996, SmoothL1 beta 1.0, weights 1.0/0.1/0.1, SIGReg constants,
thresholds, +1e-12 boundary tolerance, fresh slice `dev_fineweb_r21`, eval
protocol, probe batch, per-window diagnostic definition and gate rules. No
grid, no seed dropping/adding/selection, no reruns after scoring, no
frozen-eval tuning, no extra seeds, no reserved R19/R20 slice opened. The
runner skips only complete valid artifacts and refuses invalid/tampered/
partial ones fail-closed. No result doc is created at freeze; any result
requires a separate `docs/JEPA_ROUND21_STAGE0_RESULT.md` after all 12 runs.

## 9. Consumed-evidence mapping

| Consumed item | Values | Status |
|---|---|---|
| Applied JEPA splits E1-E14 + legacy Round5 eval | split seeds 20261225-20261237, versions `skills_v24_applied_*eval_v1`, legacy seed 17 | Consumed; never reused |
| JEPA skill-harness model seeds | 0-69 (R12-R16, R1-R18) | Consumed; never reused |
| 63M architecture seeds | 20261221-20261237 (modern/muon screens/confirmations) | Consumed; not reused |
| Round19 Stage0 LM-Latent-JEPA | seeds 20261251-53; NO-GO (+0.069744 nats; hidden rank ~180->~61) | Consumed; R19 H1 peeled; frozen package untouched |
| Round20 Stage0 BLJ | seeds 20261301-03; reserved 20261311-13 | Consumed/not reused by R21; R20 package/pilot read-only |
| Prior 2027 seed work (incl. 20270101+, 20270212+) | all 2027xx outside R21 candidate/reserved window | Forbidden ranges; never reused |
| Reserved Stage1 seeds | 20270461-20270463 | Unused; reserved for later separate Stage1 |
| Retired mechanisms | same-step dense teacher MSE, R15 OLR, R16 soft top-k, R17 EMA multi-target/shuffled, R18 FSV teacher, R19 H1 per-token next-latent, looped transformer, TTT residual primary, dense retrieval JEPA reranker | Do not repeat |
| Frozen E0 | standard `eval_pretrain.py --windows 64` shard 1 tail | Standard held-out validation, paired fresh seeds, co-metric only, not tuned |

## 10. Budget, time estimate, launch command and artifacts

- **Budget:** local RTX 3050 6GB only, **$0**, no Lium/pod code, no TTL.
  12 runs x 1526 steps x 32,768 tokens = **600,046,848 tokens total**
  (50,003,968 tokens/run). Wall estimate: R20 base measured 1199.5 s
  (39.9k tok/s) idle local GPU; R19 ~31.6k tok/s; local contention observed
  (~19-26k tok/s) -> assume ~33-45 min/run uncontended, **~6.5-9 h sequential**
  for 12 runs; plan lock/idle check and do not run competing local GPU jobs.
  Peak GPU memory expected ~2.4-2.7 GiB (well under 6 GiB; R20 base peak
  2349 MiB). Disk: final-only checkpoints ~125 MB x 12 (~1.5 GB) + 1 GB shard
  + slices/eval (~2.6-3 GB total). No full pilot was launched at freeze.
- **Launch command (ONLY after audit; do not launch automatically here):**
  ```
  cd C:\Users\biris\AppData\Local\Temp\opencode\jepa_lcblj_wt
  python research/jepa_round21_stage0_runner.py --preflight-only
  python research/jepa_round21_stage0_runner.py
  python research/jepa_round21_stage0_aggregate.py --artifacts artifacts\jepa_round21_stage0 --config research\jepa_round21_stage0_config.json --out artifacts\jepa_round21_stage0\summary.json
  ```
  The runner is sequential on the local GPU; it downloads and SHA-verifies
  the 1 GB training shard if absent, fetches/verifies `dev_fineweb_r21`,
  runs 12 runs in seed-major order (`base`, `blj_only`, `lc_dyn`, `lc_perm`
  per seed), writes per-run `run.json`/`eval.json`, and writes `status.json`,
  `runner.log`, `seed_scan.json`, `corpus_meta.json`, `preflight.json`,
  `slices/dev_fineweb_r21.bin`, and aggregate `summary.json`. Logs ASCII-safe.
- **Artifact outputs:** as above under `artifacts/jepa_round21_stage0/`.

## 11. Build verification (not gate evidence, no results)

- **CPU contract tests:** `python -m pytest -q tests/test_jepa_block_dec.py`
  — **14 passed in 104.24s** (14 R21 contract tests: param counts/init RNG
  stream including zero GRU/decoder biases, block/EOS mask, LC loss/mask/
  stop-grad/decoder formula/no auxiliary embedding gradient, lc_perm
  EMA+bag row pairing and B=1 wrap, EMA/optimizer exclusion, block/decoder/
  linear/hidden probes with controlled truthful<permuted probe, slice
  manifest SHA/no-overlap/tamper, config pins/schema/trainer guards/runner
  command builders, seed scan/artifact reuse/checkpoint classification,
  default-off + blj_only bit-exact checkpoint bytes vs frozen R20 trainer,
  tiny 2-step LC/lc_perm CPU smoke + strict eval loader tamper cases, and
  aggregate PASS/NO-GO/boundary/tamper->NO-DATA fixtures). Frozen regression
  tests on this newer main base: `tests/test_jepa_block.py` 11/13 pass with
  2 known base-drift failures (R20 source pins vs newer main
  transformer/muon/train_dense_lm; direct main `train_dense_lm.py` adds an
  explicit default-off `depth_mix` metadata key so the frozen R20 trainer is
  the R21 parity reference); `tests/test_jepa_lm.py` +
  `tests/test_jepa_newdirection_contracts.py` 30/36 pass, failures only
  older-main source-pin drift and cross-round seed-scan hits from R21 docs
  declaring consumed R19 seeds. R20 frozen files remain byte-identical to
  `a3d9dd28`.
- **Tiny CPU smoke (not gate evidence):** build smoke script
  `%TEMP%/opencode/jepa_round21_build_tmp/smoke_r21.py`: 2-step LC trainer
  (dim 32 / 1 layer / 4 heads / ff 48 / seq 512 / batch 1, synthetic 45k
  tokens, seed 123) rc 0 in 12.35 s; `eval_lm_block_jepa_dec.py --device cpu
  --seq 512 --windows 64 --probe-windows 8` on the real frozen
  `dev_fineweb_r21` slice and synthetic E0 corpus rc 0 in 15.40 s, eval
  `ok=true`, slice loss 9.0150, E0 loss 9.0168, per-window NLL arrays of
  length 64 for both, block probe ok with 120 valid pairs, decoder probe ok
  (fixed 120 valid pairs, fresh 905), hidden probe rank 31.04 fixed / 28.97
  fresh; explicitly not gate evidence. Pytest tiny smoke additionally
  covers 2-step seq64/batch2 LC + 1-step lc_perm and strict load tamper.
- **Preflight:** `--preflight-only` rc 0, `ok=true`, `problems=[]`,
  source pins/manifest/tokenizer/CLI/CPU param audit all true and seed scan
  ok (0 forbidden hits, 114 allowlisted hits, 78 worktrees; receipt
  `%TEMP%/opencode/jepa_round21_build_tmp/preflight_final.json`).
- **Known clarifications/deviations:** sibling modules
  `research/train_lm_block_jepa_dec.py`, `research/eval_lm_block_jepa_dec.py`,
  `research/build_jepa_r21_slices.py`, `src/atomzero/jepa_block_dec.py` keep
  frozen Round19/Round20 files byte-identical; `blj_only`/`base` bit-exact;
  frozen R21 manifest embeds R19/R20 references read-only; decoder probe
  skipped for base/blj_only; block probe health/gain gated on fixed first-8
  E0 windows while fresh block/decoder probes are non-gating; hidden-rank
  preservation gated on both fixed probe and fresh slice; `mean_cosine <=
  0.95` applies to both predicted and target block latents; copy baseline is
  current-block online latent `z_k` vs EMA target `z*_{k+1}`; valid block mask
  uses input `x` blocks both EOS-free; `lc_perm` keeps row-b mask and shifts
  both EMA and bag targets to row `(b+1)%B`; EMA update after each optimizer
  step; sibling trainer does not implement DDP (Stage 0 unused, fail-closed);
  no GPU pilot launched; no result doc created; R21 reserved seeds unused.

## 12. Frozen file pins

| Path | SHA-256 |
|---|---|
| `docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md` | `2ba8ccd1d2adc6018160f85475b77cc526e690e679b2d523dadb48fc3a2379d0` |
| `docs/JEPA_ROUND20_STAGE0_PREREG.md` | `590badbb826b036535ab05756be8e3db02c7a3aa688e1ca6716e7055df5e3759` |
| `docs/JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md` | `927d0eb527cf686d6ca7d870fa87a44d9ef0706579506029f80adb36dd3f39c1` |
| `research/__init__.py` | `1ea8144a0e74c65220ba333bb6f1302e4c4032f5f16bcb634df85df01ba1b249` |
| `research/adapter_runtime.py` | `a7cbf29643b146d09aed9cdb1c321be38185286b96037711f2189ac66862368c` |
| `research/build_jepa_blocklatent_slices.py` | `e682140911acba21c42a9896b52fe4ac0d556398b221237a7ca254f7536155b3` |
| `research/build_jepa_lm_slices.py` | `7037c8cc2152431cf926a9f5c9dc3935d676f2f90c5849b5721eef9fb0ff75fb` |
| `research/build_jepa_r21_slices.py` | `5f51a49a74725e65f4c7454a94edff624acc217f0cc4f4ab94edbfb58b3816c9` |
| `research/eval_lm_block_jepa.py` | `74030d776d8d43dde4b02976487001468bd6ed1496d4511ebc482e1e8a111365` |
| `research/eval_lm_block_jepa_dec.py` | `8e79a0af5fb0d92ca3071819c03e54b2de1a38e78ded76daed31f993c6211bc6` |
| `research/eval_pretrain.py` | `ca1b33a25c1196a57a6c7fb20e0423e99db2ce83f93abcac003587ea248056d7` |
| `research/jepa_newdirection_slices_manifest.json` | `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963` |
| `research/jepa_round20_slices_manifest.json` | `8b9f605040081df7e20c59eaa3c614667c36275e08c852864e1569273a2459ce` |
| `research/jepa_round20_stage0_aggregate.py` | `ab81187522413a79563b17efbcb09d0f19cc9c018eded8b05b7718d116a94c27` |
| `research/jepa_round20_stage0_config.json` | `af94c9bc5c7e6bffebb565e40836dad18da99a9ac82a948e692ab0148b1ffb34` |
| `research/jepa_round20_stage0_runner.py` | `e8af197270293434aed11085378397b542cae39dc9a4eb4875b131dfbd3b87c6` |
| `research/jepa_round20_stage0_schema.py` | `b5813cd2e274f5c265b9a2423c302416f512efeda5c07e272f371c40498e006f` |
| `research/jepa_round21_slices_manifest.json` | `407118e1ed26b396b3c6f985e351349c22ddd2e89fa70f0ea22f89772cf21504` |
| `research/jepa_round21_stage0_aggregate.py` | `67c6ad8a82a8f4da360ffaf376e956d5812bc408c7d17726ac653f45aec77ee5` |
| `research/jepa_round21_stage0_runner.py` | `ca8e4647743bc480007678bb9c2eace2d99db522fc66c3a9b437927d9a8ad52e` |
| `research/jepa_round21_stage0_schema.py` | `b36e9d0f63304eb76c3a0918b16ddaceec3b7d7c58ab8fb0d449aeead4fa6c0a` |
| `research/train_dense_lm.py` | `3c5799a618eb6ba3d7fb7349f133e63d8a9f72085e2ae393459828dabb61b2c4` |
| `research/train_lm_block_jepa.py` | `aaac3241b95e6f13d871223f0b8e4daefaf116bdf1557ffa9fa4bb44ed5dbad4` |
| `research/train_lm_block_jepa_dec.py` | `d5111e6b1e85dc21ba585e6f359eeac293a81d973073d353bf32af5af133745e` |
| `src/atomzero/__init__.py` | `77b17dc72bff59d955d982ce2e30f456f0e8df9d335ff9ae04525ba61b73b877` |
| `src/atomzero/gated_deltanet.py` | `3719c6d01266c2f5f5d0ed7816f1d33f98942ba969b17f95fa8e322fc90abefb` |
| `src/atomzero/jepa.py` | `1fa95e9f64d4a69199499ab18d03f0ee83fba039b7e309b646382a9a44c76cbf` |
| `src/atomzero/jepa_block.py` | `776cde2873379f366e9f075e363447a1c2ecce058e4aa72ef0a37250b054fb8e` |
| `src/atomzero/jepa_block_dec.py` | `ea475134e430d6fe5763b414aa0bd9421c178595b9cb50cfe32bce31c28796c5` |
| `src/atomzero/jepa_lm.py` | `171b45380fdfc67c8ce66d81df6d44f10369a39d55ce1bef2f5f1b3f713ac285` |
| `src/atomzero/muon.py` | `abb06e7229c117d933d4530667bec40eccb208b857431cb9f5196d136e21cb68` |
| `src/atomzero/transformer.py` | `785b492745dfd00ee400d274b00e058adb90482c4d76e5383e74c720a28374a6` |
| `src/atomzero/ttt_memory.py` | `dafa13a5c123826ec5cffb0ed91a5345e3b27c74443e0bbc045df713c9d1a73a` |
| `tests/test_jepa_block.py` | `25265cf1c13a353dbca91777d88b4ecd0536d51d6436c8fc5bd4a576c8e3af47` |
| `tests/test_jepa_block_dec.py` | `d80618d8a9ecc54bb8e9866f88d817f1823cfb37e28a99a674c7c9a4eb21bea4` |

Tokenizer file pin (not tracked in this worktree; verified from main data
directory at freeze): `data/chat_en_bpe8k.json` =
`158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`
(551,291 bytes).

Frozen Round21 config is pinned raw/LF/canonical in the schema
(`b01ed61df2a1fa3d987a7ceb26c0589952e854d3b1d5e7000d3d7f95d1f8c014` /
`b01ed61df2a1fa3d987a7ceb26c0589952e854d3b1d5e7000d3d7f95d1f8c014` /
`9e756a373a2458bec0c0047d8fe14a091d2a58b765710e1e38c3257d5f996179`); source pins in the
config cover all runtime files above, including frozen Round20 files
(`src/atomzero/jepa_block.py`, `research/train_lm_block_jepa.py`,
`research/build_jepa_blocklatent_slices.py`,
`research/jepa_round20_slices_manifest.json`), while schema/docs/tests/config
itself are pinned by this prereg table (avoiding circular self-pins). The
prereg file itself is authoritative in the committed branch and its content
pins are not recursively hashed.

## 13. Status

**FROZEN PENDING AUDIT/LAUNCH -- NOT RUN -- NO RESULT CLAIMED.** After audit,
launch via Section 10; any result must be written separately
(`docs/JEPA_ROUND21_STAGE0_RESULT.md`) with exact hashes/counts and failed
runs retained. Stage 1/reserved seeds 20270461-63 and Lium pods are out of
scope here and were not launched.
