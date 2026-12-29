# JEPA Round20 Stage 0 Prereg -- Local BlockLatent-JEPA Pilot (P15, RTX 3050)

**Status: Stage 0 PREREG -- frozen pending audit/launch; NOT RUN, NO RESULT.**
No Stage 0 pilot run, no GPU/Lium pod, no tuning grid and no frozen-eval
scoring was launched for this document. Only the local Stage 0 package, CPU
contract tests and a 2-step CPU build smoke (explicitly not gate evidence;
Section 11) were run. This is a screen prereg, not a capability, release,
ASI/RSI or Terminal-Bench claim.

- **Date:** 2026-12-29
- **Branch:** `research/jepa-round20-blocklatent`
- **Worktree:** `C:/Users/biris/AppData/Local/Temp/opencode/jepa_blocklatent_wt`
- **Base (main `agent/dev`):** `9d6b2fde6b755a630f082eeaea6748fef6977f05`
  (contains merged Round19 fix `44e972c5` and frozen Round19 package)
- **Design proposal:** `docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md`
  SHA-256 `2ba8ccd1d2adc6018160f85475b77cc526e690e679b2d523dadb48fc3a2379d0`
- **Independent design report followed:** `Design next JEPA branch`
  (session `ses_d3dc75dc0ffe3EvgzAtfnbZyGr`), Rank 1 BlockLatent-JEPA (BLJ)
- **Frozen Stage 0 config:** `research/jepa_round20_stage0_config.json`
  SHA-256 `af94c9bc5c7e6bffebb565e40836dad18da99a9ac82a948e692ab0148b1ffb34`
  (raw = LF; canonical JSON SHA-256
  `9ad5e01f3ab2826eb679e208d1b60aceefd730ea3450a666b951325a522f5411`)
- **Frozen R20 slice manifest:** `research/jepa_round20_slices_manifest.json`
  SHA-256 `8b9f605040081df7e20c59eaa3c614667c36275e08c852864e1569273a2459ce`
- **Frozen R19 slice manifest reference:**
  `research/jepa_newdirection_slices_manifest.json` SHA-256
  `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`
  (read-only; not modified)
- **Target hardware:** local NVIDIA GeForce RTX 3050 6GB Laptop GPU (local
  only; no paid cloud/Lium code in this package)

## 1. Hypothesis and scope

**H2-BLJ / Rank 1 (primary, BlockLatent-JEPA).** Round19 H1 applied
per-token next final-hidden pressure and compressed the 384-d readout hidden
state from ~180 to ~61 effective rank, degrading D0 NLL by +0.069744 nats
(0/3 seeds negative, S0-G2 FAIL). Round20 replaces it with a coarse
block-level masked-future objective: mean-pool each 32-token block's final
normalized hidden state into one summary, predict the next block's
EMA-projected 64-d latent from block-causal history only (no future token ids
or embeddings), with a frozen EMA target projector and SIGReg on predicted
valid block latents. The hypothesis is that coarse block-level pressure
preserves trunk hidden rank/energy and yields a directional held-out NLL
improvement on a fresh FineWeb-Edu slice versus the exact CE-only base, with a
permuted-block-target control isolating genuine next-block correspondence.

This Stage 0 local pilot is a **screen only**: it is not a world-model,
planning, capability, product, release, ASI/RSI or Terminal-Bench claim. A
local PASS only justifies considering a separately preregistered follow-up;
it does not authorize any Lium/paid launch by itself.

## 2. Frozen recipe (P15 Modern+Muon, local RTX 3050)

| Item | Frozen value |
|---|---|
| Model | P15: vocab 8192, dim 384, layers 6, heads 6, ff 1024, max_seq 512, `modern_block=True` (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated attention), `causal_sdpa=True`, no gradient checkpointing |
| Trunk params | **13,791,401** (exactly identical across arms; trunk-only eval `params = 13,791,401`) |
| Blocking | 32 tokens/block, seq 512 => **S = 16 blocks**; mean-pool final `h = model.ln(trunk(x))` within each block => `m_k (B,16,384)`, no parameters; **15 next-block pairs/window** `(k -> k+1), k=0..14` |
| Online projector `E` | `Linear(384 -> 64)` (bias) + `LayerNorm(64)`: `24,640 + 128 =` **24,768 trainable** |
| Predictor | `GRU(input=64, hidden=64, num_layers=1, batch_first=True)` over `z_0..z_14` + `Linear(64 -> 64)`: `24,960 + 4,160 =` **29,120 trainable** |
| Head trainable total | **53,888** (`+0.391%` of trunk; 53,888 / 13,791,401 = 0.390736%) |
| Target projector `E_ema` | EMA copy of `E` (decay **0.996**, update after each optimizer step); **24,768 frozen** (`requires_grad=False`, excluded from optimizer); target `z*_{k+1}=stopgrad(E_ema(m_{k+1}))` |
| Total trainable (block arms) | **13,845,289** = 13,791,401 + 53,888 |
| Extra params incl. frozen EMA | **78,656** = 53,888 + 24,768 (`+0.570%` of trunk; 0.570326%) |
| Objective | `L = CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid)` |
| Block loss | `L_block = mean_valid SmoothL1(pred_{k+1}, stopgrad(z*_{k+1}), beta=1.0)` |
| Copy baseline | `L_copy = SmoothL1(z_k, stopgrad(z*_{k+1}), beta=1.0)` on same valid pairs (`z_k = E(m_k)` current-block latent, detached); `prediction_gain = 1 - L_block/L_copy` |
| Valid block-pair mask | Partition `x` into 16 blocks of 32 tokens; block `k` has EOS iff any token in `x[:, 32k:32k+32] == END_ID=2`; pair `(k,k+1)` valid iff **both blocks k and k+1 are EOS-free**; invalid pairs contribute no loss/SIGReg sample; last column not a pair |
| SIGReg | `atomzero.jepa.sigreg`: 256 deterministic directions (seed 0), 17 knots, `t_max = 3.0` on flattened valid predicted 64-d block latents (N_valid, 64) |
| Inputs / leakage | head consumes pooled final hidden only; **no future token ids or token embeddings** are inputs; head owns no embedding params; tied token embedding receives no direct auxiliary gradient (tested with detached hidden leaf: `model.tok.weight.grad is None`) |
| Primary arm | `block_dyn` (`--jepa-mode block_next`), variant `block_dyn` |
| Permuted control | `block_perm` (`--jepa-mode block_perm`), same head/params/mask/loss profile; target block `z*_{k+1}` of row `b` taken from batch row `(b+1)%B`; mask still computed from row `b` so valid-pair/loss profile matches primary |
| Base arm | `base` (`--jepa-mode none`, default-off) = CE only exactly Round19 base; bit-exact CPU contract test vs `research/train_dense_lm.py` (checkpoint file SHA identical) |
| Steps / tokens | seq 512, batch 16, grad_accum 4 -> **32,768 tokens/step**; **1526 steps = 50,003,968 tokens/run** |
| Trunk optimizer | Muon (`--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`, Nesterov) on 2D hidden matrices; AdamW lr `6e-4`, betas `(0.9, 0.95)`, eps `1e-8`, wd `0.1` on embeddings/norms/1D/head; warmup 16, cosine; grad clip 1.0 |
| Head optimizer | Separate AdamW over the 53,888 trainable head params only: lr base `6e-4`, betas `(0.9, 0.95)`, eps `1e-8`, wd `0.1`, same warmup (16) + cosine shape `lr_at(step,total,6e-4,warmup)` as trunk; separate grad clip norm 1.0; excluded from Muon/trunk optimizer; EMA projector excluded (10 trainable tensors only) |
| EMA update | After each training optimizer step (after trunk+head steps and scaler update): `E_ema <- 0.996 * E_ema + 0.004 * E` for every projector param (Linear weight/bias + LayerNorm weight/bias) |
| Head init | Separate `torch.Generator` seeded `seed + 1,000,003`; Linear/GRU weights normal(0, 0.02), all biases 0, LayerNorm affine 1/0; `E_ema` exact copy of `E`; global torch RNG preserved so trunk init bit-identical across arms for same seed |
| Data order | Same `ChunkSampler` seed per seed across arms; `torch.manual_seed(seed)` trunk init; no extra global RNG consumption in block paths; data-order hash + sampler state + deterministic replay verified |
| Logging / saving | log every 20 steps, val_every 0, save_every 1526 (final-only checkpoint), causal SDPA, no gradient checkpointing; ASCII-safe JSON logs; base rows baseline-key-exact, block rows add `ce_loss`, `jepa_aux_loss`, `block_loss`, `sigreg_loss`, `copy_loss`, `block_prediction_gain`, `jepa_valid_pairs`, `head_lr`, `jepa_mode` |
| Seeds | **20261301, 20261302, 20261303** (3 paired fresh seeds); reserved later Stage1 seeds **20261311, 20261312, 20261313** untouched |
| Arms x seeds | `base`, `block_dyn`, `block_perm` x 3 seeds = **9 runs**, one attempt each; no reruns after scoring |

## 3. Arms (exact differences)

| Arm | Trainer `--jepa-mode` | Variant | Objective | Trunk | Head trainable | EMA frozen | Total trainable | Extra incl. frozen |
|---|---|---|---|---:|---:|---:|---:|---:|
| `base` | `none` | base | CE only (default-off exact R19 base) | 13,791,401 | 0 | 0 | 13,791,401 | 0 |
| `block_dyn` (**PRIMARY**) | `block_next` | `block_dyn` | `CE + 1.0*L_block + 0.1*SIGReg(z_pred_valid)` truthful next-block EMA target | 13,791,401 | 53,888 | 24,768 | 13,845,289 | 78,656 |
| `block_perm` (control) | `block_perm` | `block_perm` | same mask/params/loss with target block row `(b+1)%B` | 13,791,401 | 53,888 | 24,768 | 13,845,289 | 78,656 |

`--jepa-mode none` consumes no head/optimizer/extra RNG and produces a
baseline-key-exact payload/log (bit-identical checkpoint bytes tested).
Block-mode guards allow exactly `--jepa-weight 1.0`, `--jepa-sigreg-weight
0.1`, `--block-size 32`, `--proj-dim 64`, `--pred-hidden 64`, `--ema-decay
0.996`; any other combination (including non-default block flags with mode
none) fails closed before data/model creation. No lambda/beta/block-size/
width/EMA grid.

## 4. Fresh slices, corpus and overlap checks

Training uses only the first 1 GB shard of `byjameson/atom-zero-corpus-v6`
`tokens.bin`: tokens `[0, 500,000,000)`, 1,000,000,000 bytes, SHA-256
`ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
full file 12,000,007,500 bytes / 6,000,003,750 tokens, SHA-256
`76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`.
Tokenizer `data/chat_en_bpe8k.json` SHA-256
`158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`,
551,291 bytes.

Fresh Stage 0 slice `dev_fineweb_r20` (frozen in the R20 manifest; fetched
and SHA-verified 2026-12-29):

| Slice | Role | Domain | Token start | Token end (excl) | Byte range (inclusive) | SHA-256 |
|---|---|---|---:|---:|---|---|
| `dev_fineweb_r20` | `stage0_local_pilot_only` | `fineweb_edu` | 1,500,000,000 | 1,500,032,832 | 3,000,000,000-3,000,065,663 | `b05dfc9985e1b45e54226db3c0b346ccddbf953c4872f700be940f561c66f2fc` |

- Protocol: 64 non-overlapping windows of 513 tokens = 32,832 tokens /
  65,664 bytes (uint16-le); x=ids[:-1], y=ids[1:], token-mean CE/bpb exactly
  like `eval_pretrain.py`; decoded ids in [2, 8187], prefix SHA-256
  `4ef99f087fc4b348786f818f1334ea8129ccf0dece5847905ffc659d5f75b1cc`.
- **Integer-disjoint** (proven by `validate_r20_slice_ranges` + SHA pins):
  from training shard `[0, 500,000,000)` (which contains E0), Round19 D0
  `dev_fineweb` `[1,000,000,000, 1,000,032,832)`, `fresh_fineweb_far`
  `[2,000,000,000, 2,000,032,832)`, and all seven reserved R19 manifest
  slices (`fresh_wikitext` 3,857,655,081+, `fresh_code` 4,445,402,910+,
  `fresh_math` 5,185,404,244+, `fresh_smoltalk` 5,484,863,513+,
  `fresh_ultrachat` 5,854,864,123+). R20 slice lies inside `fineweb_edu`
  source block `[0, 3,807,655,081)`.
- **Stage 0 scores ONLY `dev_fineweb_r20`**; no reserved R19 slice is opened
  or scored (`reserved_r19_slices_scored == []`, `fresh_domains == {}`,
  `fresh_macro == null`), asserted fail-closed by eval/schema/aggregate.
- **E0 co-metric:** standard `research/eval_pretrain.py --windows 64 --seq
  512` on the last 64 windows of shard 1 (inside `[0, 500,000,000)`); reported
  alongside `dev_fineweb_r20`, never tuned or gated for direction.
- **Frozen R20 manifest** contains only `dev_fineweb_r20` and embeds the
  pinned R19 manifest reference/sha + all seven reserved slice ranges/SHAs;
  builder reads R19 manifest read-only and never modifies Round19 files.
- **Consumed-evidence separations:** no `skills_v24` files, no E1-E14 splits,
  no seeds 0-69, no 20261221-20261237, no R19 consumed seeds 20261251-53;
  retired mechanisms not repeated. R20 reserved seeds 20261311-13 untouched.

## 5. Seed freshness scan receipt

- Required Stage 0 seeds: `20261301, 20261302, 20261303`.
- Reserved later Stage 1 seeds (scanned too): `20261311, 20261312, 20261313`.
- Forbidden consumed seed ranges: `0-69`, `20261221-20261237`, and R19
  Stage0 consumed `20261251-20261253`.
- Method (`research/jepa_round20_stage0_runner.py --preflight-only`, fail
  closed): tracked + untracked text scan of main repo and all git worktrees,
  top-level temp text files, and `git log --all -G` history scan; the
  runner-owned artifacts tree (`<workspace>/artifacts/jepa_round20_stage0`)
  is excluded from the file scan while seed-bearing files outside it
  (including tracked/untracked files and other worktrees) fail closed; old
  ignored artifact directories are not treated as tracked inputs. The
  Round20 design/prereg/config/schema/runner/aggregate/slice-manifest/tests
  that declare the seeds by design are allowlisted; any occurrence outside
  the allowlist or any forbidden hit fails closed. An existing valid
  `seed_scan.json` artifact is strict-loaded, validated and reused
  byte-for-byte across restarts (invalid/tampered artifacts or fresh
  forbidden hit fail closed; `run.json` seed-scan hash linkage re-verified on
  SKIP).
- Result at pre-launch preflight (pre-commit, worktree
  `jepa_blocklatent_wt`, with this prereg present): `ok = true`,
  **0 forbidden hits**, **96 allowlisted hits**, **74 worktrees** scanned
  (main repo and this worktree included), temp top-level scanned, git
  history checked (no pre-commit history hits); config/source pins/manifest/
  tokenizer/CLI help/CPU param audit all passed. Receipt is under
  `%TEMP%/opencode/jepa_blocklatent_build_tmp/preflight_with_prereg.json`
  (initial scan before the prereg was added: 79 allowlisted hits, 0
  forbidden, same 74 worktrees). The runner re-runs the scan fail-closed
  before training and refuses to launch on any forbidden hit.

## 6. Eval metrics and mechanism probes

- **Primary metric:** `dev_fineweb_r20` token-mean NLL (`eval_lm_block_jepa.py`,
  64 windows, seq 512, strict trunk-only load; head never affects logits) and
  bpb; E0 co-metric identical protocol.
- **Block probe (block arms, fixed first 8 E0 windows):**
  `block_mechanism_probe`: valid-pair predicted and target 64-d block-latent
  collapse metrics (`effective_rank`, `energy_fraction`, `mean_cosine`),
  `L_block` vs copy baseline `L_copy` and `prediction_gain = 1 - L_block/L_copy`,
  SIGReg; fresh-slice block probe (`block_probe_fresh_slice`) recorded as a
  non-gating diagnostic. Base arm skips block probes (`probes = null`).
- **Hidden-rank probe (all arms):** `trunk_hidden_rank_probe` on final
  normalized hidden `h = model.ln(trunk(x))` at non-EOS token positions of
  `x = window[:, :-1]`, on the fixed first-8 E0 probe batch AND on the
  64-window fresh slice; reports effective rank / energy fraction / mean
  cosine and window hashes.
- **Non-gating diagnostics:** E0 NLL, paired seed deltas/95% t-CIs, training
  block/SIGReg/copy/gain curves, throughput, wall seconds, peak memory.

## 7. Stage 0 gates (frozen; fail-closed)

**Boundary semantics:** `<=`/`>=` threshold comparisons apply `+1e-12`
tolerance in the pass direction: `delta_fresh <= -0.005 + 1e-12`; block
`effective_rank >= 5.0 - 1e-12`; `energy_fraction >= 0.05 - 1e-12`;
`mean_cosine <= 0.95 + 1e-12`; `prediction_gain >= 0.10 - 1e-12`; hidden
rank ratio `>= 0.75 - 1e-12`; hidden
`energy_fraction >= 0.85 - 1e-12`. Strict per-seed deltas `< 0`, mean dyn <
mean perm and base fresh NLL `< 6.0` remain strict.

- **S0-G0 integrity:** 9/9 runs complete 1526 steps / 50,003,968 tokens,
  finite losses; exact frozen configs/CLI flags/model configs/params
  (`base` 13,791,401 trunk / 0 head / 0 EMA / 13,791,401 total / 0 extra;
  block arms 13,791,401 trunk + 53,888 trainable head + 24,768 frozen EMA
  projector / 13,845,289 total trainable / 78,656 extra incl. frozen);
  final trunk hash matches checkpoint/eval; per-seed initial trunk hash
  equality across arms; per-seed data-order equality (order hash + sampler
  state + deterministic replay); E0/probe window hashes identical across
  arms; fresh-slice SHA-256 pinned match; manifest no-overlap checks; no
  reserved R19 slice scored; no forbidden seeds; seed scan ok; checkpoint
  file SHA-256 matches run/eval records; no missing/extra/duplicate/tampered
  artifacts.
- **S0-G1 mechanics/health (primary `block_dyn`, all 3 seeds):**
  params exact (trunk 13,791,401; head 53,888; EMA 24,768; total trainable
  13,845,289; extra 78,656); block probe on fixed first-8 E0 windows: predicted
  AND target latents `effective_rank >= 5.0`, `energy_fraction >= 0.05`,
  `mean_cosine <= 0.95`; block prediction gain over copy baseline `>= 0.10`;
  trunk hidden-rank preservation on BOTH fixed first-8 E0 probe batch AND
  fresh slice: per seed primary final-hidden `effective_rank >= 0.75 * base`
  final-hidden `effective_rank`, and primary final-hidden `energy_fraction
  >= 0.85` on both; CE finite; base final fresh-slice NLL `< 6.0` nats (all
  base seeds).
- **S0-G2 directional signal:** paired mean over 3 seeds `delta_fresh =
  NLL_block_dyn(dev_fineweb_r20) - NLL_base(dev_fineweb_r20) <= -0.005` nats;
  at least **2/3** per-seed deltas `< 0`; mean `block_dyn` fresh NLL `<` mean
  `block_perm` fresh NLL with at least **2/3** paired deltas `(block_dyn -
  block_perm) < 0`.
- **Verdicts:** any config/manifest/artifact/G0 integrity failure ->
  **NO-DATA** (fail closed, exit 1). Otherwise **PASS** iff S0-G1 and S0-G2
  all true; else **NO-GO** (valid integrity, exit 0). On NO-GO, record exact
  paired deltas/health/blocker and do not spend Lium money; next action is a
  new preregistered hypothesis, not tuning on consumed evidence.

**Failure interpretation:** hidden-rank ratio < 0.75 or hidden energy < 0.85
-> block pressure still compresses trunk readout representation; block
rank/energy/cosine or prediction gain fails -> block latent dynamics is
collapsed/copy-like; block health passes but delta_fresh fails -> real block
prediction does not improve held-out LM NLL at this scale/budget; block_dyn
fails to beat block_perm -> effect is generic extra parameters/regularization,
not block-transition correspondence.

## 8. No-tuning policy (no-tuning)

Frozen before launch: seeds, arms, model, recipe, block size 32, widths 64,
EMA decay 0.996, SmoothL1 beta 1.0, weights 1.0/0.1, SIGReg constants,
thresholds, +1e-12 boundary tolerance, fresh slice `dev_fineweb_r20`, eval
protocol, probe batch and gate rules. No grid, no seed dropping/adding/
selection, no reruns after scoring, no frozen-eval tuning, no extra seeds, no
reserved R19 slice opened. The runner skips only complete valid artifacts and
refuses invalid/tampered/partial ones fail-closed. No result doc is created at
freeze; any result requires a separate `docs/JEPA_ROUND20_STAGE0_RESULT.md`
after all 9 runs.

## 9. Consumed-evidence mapping

| Consumed item | Values | Status |
|---|---|---|
| Applied JEPA splits E1-E14 + legacy Round5 eval | split seeds 20261225-20261237, versions `skills_v24_applied_*eval_v1`, legacy seed 17 | Consumed; never reused |
| JEPA skill-harness model seeds | 0-69 (R12-R16, R1-R18) | Consumed; never reused |
| 63M architecture seeds | 20261221-20261237 (modern/muon screens/confirmations) | Consumed; not reused |
| Round19 Stage0 LM-Latent-JEPA | seeds 20261251-53; NO-GO (+0.069744 nats; hidden rank ~180->~61) | Consumed; R19 H1 peeled; frozen package untouched |
| Reserved Stage1 seeds | 20261311-20261313 | Unused; reserved for later separate Stage1 |
| Retired mechanisms | same-step dense teacher MSE, R15 OLR, R16 soft top-k, R17 EMA multi-target/shuffled, R18 FSV teacher, R19 H1 per-token next-latent, looped transformer, TTT residual primary, dense retrieval JEPA reranker | Do not repeat |
| Frozen E0 | standard `eval_pretrain.py --windows 64` shard 1 tail | Standard held-out validation, paired fresh seeds, co-metric only, not tuned |

## 10. Budget, time estimate, launch command and artifacts

- **Budget:** local RTX 3050 6GB only, **$0**, no Lium/pod code, no TTL.
  Estimate **~4.0-5.5 h sequential** for 9 runs x 1526 steps (~50M tokens/run;
  R19 measured ~31.6k tok/s steady on the same P15 base; block head adds a
  small pooled-GRU overhead). Peak GPU memory expected similar to R19
  (~2.6 GiB). Final-only checkpoints ~125 MB each; ~1.5 GB artifacts incl.
  1 GB shard. No full pilot was launched at freeze.
- **Launch command (ONLY after audit; do not launch automatically here):**
  ```
  cd C:\Users\biris\AppData\Local\Temp\opencode\jepa_blocklatent_wt
  python research/jepa_round20_stage0_runner.py --preflight-only
  python research/jepa_round20_stage0_runner.py
  python research/jepa_round20_stage0_aggregate.py --artifacts artifacts/jepa_round20_stage0 --config research/jepa_round20_stage0_config.json --out artifacts/jepa_round20_stage0/summary.json
  ```
  The runner is sequential on the local GPU; it downloads and SHA-verifies
  the 1 GB training shard if absent, fetches/verifies `dev_fineweb_r20`,
  runs 9 runs, writes per-run `run.json`/`eval.json`, and writes
  `status.json`, `runner.log`, `seed_scan.json`, `corpus_meta.json`,
  `preflight.json`, `slices/dev_fineweb_r20.bin`, and `summary.json`
  (aggregate). Logs are ASCII-safe.
- **Artifact outputs:** as above under `artifacts/jepa_round20_stage0/`.

## 11. Build verification (not gate evidence, no results)

- **CPU contract tests:** combined targeted run
  `python -m pytest -q tests/test_jepa_block.py tests/test_jepa_lm.py tests/test_jepa_newdirection_contracts.py`
  — **49 passed in 96.09s** (13 new R20 tests + 36 frozen R19 regression
  tests), including explicit zero-GRU-bias (`bias_ih_l0`/`bias_hh_l0`) and
  spec-compliant RNG-stream init checks. Covers exact param counts
  (13,791,401/53,888/24,768/13,845,289/78,656),
  block/EOS masks, stop-gradient target + no aux gradient into tied
  embedding, EMA update/decay/frozen + optimizer exclusion, perm batch-row
  pairing determinism, block/hidden probes, fresh slice SHA/no-overlap/
  tamper, config pins/schema/seed scan, aggregate PASS/NO-GO/boundaries/
  tamper, default-off baseline bit-exact vs R19 trainer, and tiny 2-step CPU
  smoke (explicitly not gate evidence).
- **Tiny 2-step CPU smoke:** actual trainer CLI `--jepa-mode block_next`
  (dim 32 / 1 layer / seq 64 / batch 2 / grad_accum 1, 2 steps, random
  tokens, non-pilot seed 123) completed forward/backward/save/load with
  finite block/SIGReg losses and exact small-head counts; a 2-step CPU
  `eval_lm_block_jepa.py --device cpu` on a tiny model with the real frozen
  `dev_fineweb_r20` slice and real manifest also completed (eval `ok=true`,
  finite slice/E0 losses and probe metrics; build smoke only, not gate
  evidence).
- **Preflight:** `--preflight-only` passed with config/source pins/manifest/
  tokenizer/CLI help/param audit all true and seed scan ok (0 forbidden hits).
- **Known clarifications/deviations:** (1) sibling trainer
  `research/train_lm_block_jepa.py` and sibling eval
  `research/eval_lm_block_jepa.py` keep frozen Round19 files byte-identical;
  default-off base is bit-exact to the Round19 trainer; (2) sibling slice
  builder `research/build_jepa_blocklatent_slices.py` writes a new R20
  manifest and reads the frozen R19 manifest read-only; (3) block probe
  health/gain gated on fixed first-8 E0 windows; fresh-slice block probe is
  recorded as non-gating diagnostic; hidden-rank preservation is gated on
  both fixed probe and fresh slice; (4) `mean_cosine <= 0.95` applies to both
  predicted and target block latents; copy baseline is current-block online
  latent `z_k` vs EMA target `z*_{k+1}`; (5) valid block mask uses input `x`
  blocks both EOS-free, perm keeps row-b mask and shifts target row
  `(b+1)%B`; (6) head init normal(0,0.02) Linear/GRU weights, zero bias,
  LayerNorm affine, EMA exact copy; (7) EMA update after each optimizer step
  after both optimizer updates/scaler update; (8) sibling trainer does not
  implement DDP (not used by Stage 0), fail-closed; (9) eval hidden-rank
  sample rule = non-EOS token positions of `x=window[:, :-1]`; (10) no GPU
  pilot launched; no result doc created; R20 reserved seeds 20261311-13
  unused; R19 Stage0 seeds added to forbidden consumed ranges.

## 12. Frozen file pins

| Path | SHA-256 |
|---|---|
| `docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md` | `2ba8ccd1d2adc6018160f85475b77cc526e690e679b2d523dadb48fc3a2379d0` |
| `research/jepa_round20_slices_manifest.json` | `8b9f605040081df7e20c59eaa3c614667c36275e08c852864e1569273a2459ce` |
| `research/jepa_newdirection_slices_manifest.json` | `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963` |
| `research/jepa_round20_stage0_config.json` | `af94c9bc5c7e6bffebb565e40836dad18da99a9ac82a948e692ab0148b1ffb34` |
| `research/jepa_round20_stage0_schema.py` | `b5813cd2e274f5c265b9a2423c302416f512efeda5c07e272f371c40498e006f` |
| `src/atomzero/jepa_block.py` | `776cde2873379f366e9f075e363447a1c2ecce058e4aa72ef0a37250b054fb8e` |
| `research/train_lm_block_jepa.py` | `aaac3241b95e6f13d871223f0b8e4daefaf116bdf1557ffa9fa4bb44ed5dbad4` |
| `research/eval_lm_block_jepa.py` | `74030d776d8d43dde4b02976487001468bd6ed1496d4511ebc482e1e8a111365` |
| `research/build_jepa_blocklatent_slices.py` | `e682140911acba21c42a9896b52fe4ac0d556398b221237a7ca254f7536155b3` |
| `research/jepa_round20_stage0_runner.py` | `e8af197270293434aed11085378397b542cae39dc9a4eb4875b131dfbd3b87c6` |
| `research/jepa_round20_stage0_aggregate.py` | `ab81187522413a79563b17efbcb09d0f19cc9c018eded8b05b7718d116a94c27` |
| `src/atomzero/jepa.py` | `1fa95e9f64d4a69199499ab18d03f0ee83fba039b7e309b646382a9a44c76cbf` |
| `src/atomzero/jepa_lm.py` | `171b45380fdfc67c8ce66d81df6d44f10369a39d55ce1bef2f5f1b3f713ac285` |
| `src/atomzero/transformer.py` | `b4b53eb993d5880dd5a01d9d9ea7c7fc85967e376efba34c3acc95c258b59345` |
| `src/atomzero/muon.py` | `870413e88f01d0b56812dadc4260c61da45b4a8834ec3b048505454c57fad5ca` |
| `src/atomzero/gated_deltanet.py` | `3719c6d01266c2f5f5d0ed7816f1d33f98942ba969b17f95fa8e322fc90abefb` |
| `src/atomzero/ttt_memory.py` | `dafa13a5c123826ec5cffb0ed91a5345e3b27c74443e0bbc045df713c9d1a73a` |
| `src/atomzero/__init__.py` | `77b17dc72bff59d955d982ce2e30f456f0e8df9d335ff9ae04525ba61b73b877` |
| `research/__init__.py` | `1ea8144a0e74c65220ba333bb6f1302e4c4032f5f16bcb634df85df01ba1b249` |
| `research/train_dense_lm.py` | `803959dec3c2ac808c3540241779fa57ea06488d1f9a7688014a9b1e3b393ff2` |
| `research/eval_pretrain.py` | `ca1b33a25c1196a57a6c7fb20e0423e99db2ce83f93abcac003587ea248056d7` |
| `research/adapter_runtime.py` | `a7cbf29643b146d09aed9cdb1c321be38185286b96037711f2189ac66862368c` |
| `tests/test_jepa_block.py` | `25265cf1c13a353dbca91777d88b4ecd0536d51d6436c8fc5bd4a576c8e3af47` |

Tokenizer file pin (not tracked in this worktree; verified from main data
directory at freeze): `data/chat_en_bpe8k.json` =
`158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`
(551,291 bytes).

Note: `research/jepa_round20_stage0_config.json` is pinned raw/LF/canonical in
the schema (`af94c9...` / `af94c9...` / `9ad5e0...`); source pins in the config
cover all runtime files above (schema, docs, tests and config itself are
pinned by this prereg table, avoiding circular self-pins). The prereg file
itself is authoritative in the committed branch and its content pins are not
recursively hashed.

## 13. Status

**FROZEN PENDING AUDIT/LAUNCH -- NOT RUN -- NO RESULT CLAIMED.** After audit,
launch via Section 10; any result must be written separately
(`docs/JEPA_ROUND20_STAGE0_RESULT.md`) with exact hashes/counts and failed
runs retained. Stage 1/reserved seeds 20261311-13 and Lium pods are out of
scope here and were not launched.
