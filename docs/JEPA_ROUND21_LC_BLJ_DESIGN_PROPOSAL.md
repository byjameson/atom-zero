# JEPA Round21 Design Proposal — LC-BLJ: Latent-Coupled BlockLatent-JEPA with a Light Next-Block Token Decoder

**Status: READ-ONLY DESIGN / RESEARCH REPORT. NOT A PREREG, NOT FROZEN, NOT RUN.**
No repo/worktree file was modified, no training/GPU job/pod was launched, no
running pilot was touched. Only this report file was written (permitted path).
This is a local research screen design, not a capability, release, ASI/RSI or
Terminal-Bench claim.

- **Date:** 2026-12-29
- **Author:** subagent research task (read-only investigation of main repo +
  `%TEMP%\opencode\jepa_blocklatent_wt` + `%TEMP%\opencode` archives)
- **Current JEPA branch/worktree:** `research/jepa-round20-blocklatent` @
  `a3d9dd28` in `C:\Users\biris\AppData\Local\Temp\opencode\jepa_blocklatent_wt`
  (base main `agent/dev` @ `9d6b2fde`; not yet merged into main at read time;
  main `agent/dev` head at read time was `c0cb77b2`).
- **Running R20 pilot (do not disturb):** PID 25984, artifacts under
  `jepa_blocklatent_wt\artifacts\jepa_round20_stage0`. Read-only snapshot at
  ~17:15Z: 1/9 runs complete (`base` run 1), `block_dyn` run 1 at step ~661/1526,
  `state=training`. Final verdict pending; all R20 statements below are
  provisional unless marked frozen.

---

## 1. Diagnosis of the current JEPA scientific bottleneck

### 1.1 Frozen quantitative evidence: Round19 (LM-Latent-JEPA, NO-GO)

Round19 Stage 0 local RTX 3050 pilot (`jepa_round19_stage0_v1`, P15
Modern+Muon, 6L/dim 384/6H/ff 1024/vocab 8192/seq 512, trunk 13,791,401 params,
9 runs = 3 arms x 3 seeds, 1526 steps / 50,003,968 tokens/run, D0 FineWeb-Edu
slice) is **frozen NO-GO** (`integrity_ok = true`, `gate_pass = false`, S0-G0
and S0-G1 PASS, S0-G2 FAIL):

| Arm | Head trainable (+EMA) | D0 NLL mean | delta vs base | per-seed delta vs base |
|---|---:|---:|---:|---|
| `base` (CE only) | 0 | 3.593488 | 0 | — |
| `latent_dyn` (primary, per-token next-hidden SmoothL1) | 121,920 | 3.663232 | **+0.069744** | +0.066352 / +0.062740 / +0.080140 (0/3 negative) |
| `latent_perm` (batch-row-shifted target) | 121,920 | 3.693906 | +0.100418 | — |

- Frozen S0-G2 required mean `delta_D0 <= -0.005` nats and >=2/3 per-seed
  deltas < 0. Both failed by a wide margin (`dz = +7.60`, positive = worse).
- `latent_dyn` did beat `latent_perm` (mean -0.030674 nats, 3/3 seeds negative),
  and health looked healthy under the frozen probe: prediction gain over copy
  0.5117-0.5152, predicted rank ~50-51, energy ~0.81, target rank ~52-53.
- The decisive mechanistic diagnosis (from read-only R19 analysis recorded in
  the R20 design proposal): per-token final-hidden next-latent pressure
  compressed the final hidden state fed to the tied LM head from effective rank
  **~180** (base: 179.9/180.2/181.3) to **~61** (latent_dyn: 61.5/60.4/60.8),
  ~0.34x; `latent_perm` compressed it to ~50 (~0.28x). Adjacent hidden cosine
  rose ~0.33 -> ~0.47. Auxiliary gradient mildly opposed CE (global cosine
  -0.059; final `ln` cosine -0.278), and the head conditioned on the tied token
  embedding `e(x_{t+1})`, sending auxiliary gradient into the tied embedding.
- The R19 health gate (effective rank >= 3.0/energy >= 0.05) could not detect a
  3x compression of a ~180-rank readout representation. This is why R20 added
  explicit trunk-hidden rank preservation gates.

**Lesson:** a decoder-free latent side-loss on the final hidden state can learn
a real predictive objective (gain ~0.5 over copy) and still **degrade** the
decoder-visible objective. Latent health metrics are not sufficient evidence of
usefulness.

### 1.2 What Round20 BLJ changes and its current read-only state

Round20 (`research/jepa-round20-blocklatent` @ `a3d9dd28`) tests
BlockLatent-JEPA (BLJ) on the same P15 recipe, 3 arms x 3 fresh seeds = 9 runs,
1526 steps / 50,003,968 tokens/run, new dev slice `dev_fineweb_r20`:

| Dimension | Round19 H1 | Round20 BLJ |
|---|---|---|
| Pressure | every token transition (511/window) on final hidden `h_t` | 15 block pairs/window on 32-token mean-pooled block summaries `m_k` |
| Latent | 384-d final hidden target; head `[h_t ; e(x_{t+1})]` | 64-d projected latent; head input only pooled hidden; **no future token ids/embeddings** |
| Predictor | residual MLP 121,920 params | causal GRU(64->64) + Linear(64->64), 29,120 params; online projector E 384->64+LN, 24,768 params; trainable head 53,888 (+0.391%); frozen EMA projector E_ema 24,768; extra incl frozen 78,656 (+0.570%); total trainable 13,845,289 |
| Target | stop-grad `h_{t+1}` | stop-grad `E_ema(m_{k+1})`, EMA decay 0.996, updated after each optimizer step |
| Anti-collapse | optional SIGReg (not in primary gate) | SIGReg weight 0.1 on predicted valid block latents (256 directions, 17 knots, t_max 3.0) |
| Mask | transitions touching EOS | pair `(k,k+1)` valid iff both 32-token blocks are EOS-free |
| Control | `latent_perm` rows shifted | `block_perm` target row `(b+1)%B`, mask from row `b` |
| Frozen gate | delta_D0 <= -0.005, >=2/3 neg, beats perm | same directional shape on `dev_fineweb_r20` + **hidden-rank preservation** primary rank >= 0.75 x base per seed and energy >= 0.85 on both fixed probe and fresh slice, plus block health/gain gates |

**Read-only partial R20 observation (NOT gate evidence; may change):**
- `base` run 1 (frozen R20 seeds, seed #1) completed: fresh-slice NLL
  **3.517933** (bpb 1.3081), E0 3.634937, trunk hidden fresh effective rank
  **179.043** (energy 0.9334), fixed probe effective rank 161.375 (energy
  0.9203). These match the R19 base rank scale, so the R20 base anchor is sane.
- `block_dyn` run 1 at step 661/1526: training block prediction gain fell from
  ~0.60 (step 221) to ~0.23 (step 661), still well above the >=0.10 health
  gate; copy loss fell 0.32 -> 0.135; SIGReg ~0.04; latent health not yet
  probed (eval is final-only). Training CE vs the matched-step base CE on the
  same seed: broadly parity/slightly better through step ~380, then slightly
  **worse** and growing: +0.011 to +0.022 nats over steps 461-661; mean matched
  logged delta over steps 201-661 is about +0.007 nats (24 logged points),
  with the last 10 points all positive (+0.008 to +0.022). This is provisional
  and could converge differently, but it is the same sign as R19 at roughly
  1/5-1/4 the magnitude, while block prediction itself is being learned.
- Local GPU contention was visible (block_dyn tok/s dropped from ~40k to
  ~19-26k around steps 580-660), so wall-time estimates must assume a
  contended local GPU and a lock/idle check.

### 1.3 What BLJ improves over R19 vs what remains unproven

**Improves / tested cleanly:**
- Removes direct per-token pressure on the readout hidden state and removes
  future-token-embedding input to the head; reduces pressure frequency 511 ->
  15 and dimension 384 -> 64, so readout compression is directly gated.
- Adds an explicit permutation control and EMA target/stop-grad/SIGReg
  anti-collapse machinery with exact parameter/mask/EMA/optimizer-group audits.
- Fixed frozen package has passed 49 targeted CPU tests and pre-launch audit
  (including a pre-run fix for GRU bias init consuming RNG draws; pins
  re-frozen before launch).

**Still unproven / bottleneck:**
1. **Decoder-free side-loss regime (the core bottleneck).** The predicted
   block latent is discarded at inference and has no path to token prediction.
   The only way BLJ can improve NLL is indirect regularization/feature shaping
   through the trunk's block-mean hidden states. R19 proved such pressure can
   hurt; R20's partial curve suggests it may be near-zero or mildly negative.
   A high block prediction gain (predicting a 64-d EMA target from prior block
   summaries) does not show the latent carries token-relevant information:
   R19 had gain ~0.51 and still lost +0.07 nats.
2. **Target semantics are weak / unanchored.** SmoothL1 to an EMA-projected
   normalized mean-pooled hidden vector has no language-content anchor; the
   predictor can reduce loss via generic block-to-block continuity/topic drift
   directions (copy loss itself fell 0.32 -> 0.14). There is no evidence the
   64-d latent encodes next-block lexical identity or that its gradient is
   aligned with CE. Block rank >= 5 of 64 is a very low health bar.
3. **One-step, single-horizon, single-scale target.** Only horizon 1 (next
   32-token block) is predicted; no hierarchical/longer-horizon structure and
   no multi-step rollout. `arXiv:2609.36227` cautions one-step conditional-mean
   regression is not a rollout world model; R19/R20 do not test longer-horizon
   abstraction.
4. **Statistical power / eval protocol.** 3 paired seeds, one 64-window
   FineWeb-Edu dev slice (32,768 tokens), threshold -0.005 nats. Program-wide
   paired-delta sd is ~0.0035-0.0117 nats (median ~0.0065) at 63M; 3 seeds at
   this sd have limited power for true effects near -0.005. The R20 design has
   good paired seed/init/data-order controls and fresh slice separation, but
   the effect bar is near noise for a weak side objective. Per-window NLL is
   not yet stored (only aggregate), so paired bootstrap CIs cannot be computed
   post hoc.
5. **Scale / domain gap.** Local P15 is 13.8M params / 50M tokens on 1GB of a
   6B-token corpus; NextLat-style gains are reported at 1.3B/100B and mainly
   on reasoning/planning, with LM perplexity preserved rather than uniformly
   improved. A local NO-GO closes a direction at this scale/budget, not at all
   scales; a local PASS would still need 63M/400M confirmation.
6. **Compute / operational.** Local RTX 3050 6GB ~33 min/run clean, 9-12 runs
   = 5-7 h; Lium 63M 12 runs ~13-15 GPU-h ~$4. Running pilot is sequential and
   tolerates no silent resume (ChunkSampler re-permutes on resume; final-only
   checkpoints; partial checkpoints fail closed). Parallel local architecture
   confirmations contend for the same GPU.

### 1.4 Failure-mode audit (honest)

- **Collapse:** R19 health missed readout rank 180 -> 61. R20 adds rank
  preservation. SIGReg in R20 is weak evidence by itself: target/pred rank >= 5
  and cosine <= 0.95 can pass for a mostly collapsed/topical latent; a
  decoder/content probe is needed to show semantic informativeness.
- **Leakage:** R20 block predictor gets no future token ids/embeddings and masks
  EOS-containing blocks; target blocks are future hidden summaries only via
  stop-grad EMA. R19 leaked auxiliary gradient into tied token embedding via
  `e(x_{t+1})`; R20 isolates head state/params from embedding. Round21 must
  preserve this invariant, especially with a light decoder that may want to use
  the tied embedding matrix.
- **Task mismatch:** LM next-token CE is dense supervised learning; JEPA latent
  prediction is most valuable when it must infer missing/future representations
  under a bottleneck or for planning/rollout. A discarded side loss is at best
  a regularizer; all evidence so far (R19 negative, R20 partial near-zero/
  slightly negative) points to mismatch between the auxiliary objective and the
  decoder-visible task.
- **Too-small scale / too-short horizon:** one 32-token block ahead is short and
  local; model attention within 512 tokens already sees all past blocks, so
  predicting a pooled future block summary is largely redundant with causal
  attention. A local 13.8M pilot can only screen; 63M confirmation needed
  before any broader claim.
- **Eval protocol:** single 64-window dev slice per round is fresh (good) but
  small; aggregate-only storage limits variance analysis; 3 seeds give limited
  power near threshold; threshold shape (mean + 2/3 + beats both controls) is
  strict, which reduces false positives but raises false NO-GO risk for real
  small effects. Keep frozen gates, add non-gating per-window diagnostics
  prospectively.
- **Compute cost / access:** local GPU is suitable for P15 Stage 0 ($0); 63M
  local is impractical (~10 h/run on RTX 3050), Lium 4090 ~1 h/run, small ~$4-5
  spend. No paid launch without Stage 0 PASS + new audit.

---

## 2. Round21 recommendation and ranked alternatives

### 2.1 Rank 1 (RECOMMENDED) — LC-BLJ: Latent-Coupled BlockLatent-JEPA with a Light Next-Block Token Decoder

**Branch name suggestion:** `research/jepa-round21-lc-blj`
**One-line idea:** Keep R20's coarse 32-token / 64-d causal block predictor, EMA
target projector, stop-grad and SIGReg, but add a small **training-only light
decoder** that maps the predicted next-block latent to the next block's token
content (bag of next-block tokens via a detached tied vocabulary projection).
This makes the latent carry language content and aligns its gradient with CE
instead of asking a low-dimensional latent to minimize an unanchored SmoothL1
to an EMA hidden mean. It is still decoder-free at inference; a positive result
would justify (a) a 63M confirmation and (b) exposing the predicted block latent
as an optional pretraining objective / later block-memory architecture branch.

**Hypothesis (H-LC):** The R20 block latent is semantically under-constrained:
minimizing `SmoothL1(pred, E_ema(m_next)) + SIGReg` permits high prediction
gain with little next-block token information, so the auxiliary gradient is
near-neutral or slightly opposed to CE. Adding a light token decoder
`D(pred)` that must predict the next block's 32-token multiset (over the frozen
vocabulary basis) forces the predicted latent (and therefore the block-causal
trunk hidden summary feeding it) to encode token-relevant future content. This
turns a weak/unconstrained latent side-loss into a content-grounded predictive
code, yielding a paired held-out NLL improvement over the R20 control and the
CE-only base while preserving trunk hidden rank.

**Why this is the single best next branch now:**
- It addresses the diagnosed bottleneck directly: **latent must matter to token
  prediction** (content-coupled), not just predict an arbitrary 64-d EMA vector.
- It is a genuine change of mechanism relative to R19/R20 (not a block-size,
  lambda, EMA-decay or regularizer grid), yet reuses R20's audited head, mask,
  EMA, SIGReg, optimizer-group and runner infrastructure with minimal new code
  (`BlockTokenDecoder` + one loss term + one probe + arms).
- It keeps the training-only, default-off, trunk-unchanged discipline (no
  transformer changes, no inference cost), so it fits the local RTX 3050 6GB
  and the same frozen-package audit style (~6.5-8 h local for 12 runs, $0).
- It gives an explicit content-informativeness mechanism probe (decoder CE vs
  uniform/permuted and vs R20 `blj_only`), so a null result is interpretable:
  either the latent cannot carry token content (decoder gate fails) or it can
  and still does not improve NLL (then decoder-free/coupled aux JEPA is closed
  at this scale).
- It directly answers the program's open question for Atom Zero: whether JEPA
  latent prediction can be a useful LM pretraining signal at all, or whether
  the JEPA track should pivot to architecture/planning branches where
  latent prediction is on the inference path.

**Risks acknowledged:** this is conceptually close to future-token auxiliary
heads; prior `MTP2` (+0.0124, +20% params) and `tied-future-head` (+0.0127 /
+0.0149) screens at 63M failed. LC-BLJ differs by using a 64-d latent
bottleneck, a bag-of-next-block target, EMA-latent alignment + SIGReg, only
~25k decoder params (+0.18% extra), and P15 local scale; the `blj_only` and
`lc_perm` arms isolate whether the token decoder adds value beyond R20 BLJ and
generic extra capacity. If the program wants zero overlap with future-token
prediction, the pre-registered fallback arm is the mean-next-block-token-
embedding SmoothL1 decoder variant (same 24,960-param linear decoder, no vocab
softmax), decided before freeze, not post hoc.

### 2.2 Rank 2 — HM-BLJ: Hierarchical Multi-Horizon Decoder-Free BlockLatent-JEPA

- **Idea:** Keep R20 decoder-free objective, but predict block latents at
  horizons h = 1, 2, 4 blocks (or two levels: 16-token micro-blocks and
  128-token macro-blocks) from block-causal history, with separate small heads /
  EMA target projectors per horizon, SIGReg on all predicted valid latents.
- **Why not first:** still a decoder-free side loss; if R20's mechanism is
  near-neutral because the latent is not on the token path, more/longer
  horizons likely remain a weak regularizer (R19 already showed high prediction
  gain can coexist with worse CE). Lowest implementation risk and natural
  follow-up if LC-BLJ fails for a decoder-specific reason (e.g., token-decoder
  interference) while block health/rank pass, or if R20 PASS and we want a
  stronger decoder-free objective before scale-up.
- **Cost:** same local 9-12 runs, ~5-7 h, $0; ~12 runs if including R20 replicate.

### 2.3 Rank 3 — BLM-JEPA: Block-Latent Memory / Architecture-Coupled JEPA

- **Idea:** Put the predicted 64-d block latent on the residual path of the LM
  at inference (e.g., mid-depth block-causal conditioning vector added to token
  hidden states, zero-initialized gate) with JEPA loss to EMA target + SIGReg.
  Arms: `base`, `mem_ce` (architecture-only, JEPA loss weight 0), `mem_jepa`,
  `mem_jepa_perm`. Directly produces an Atom Zero architecture candidate.
- **Why not first:** requires modifying `TransformerLM` forward/config/state
  dict and checkpoint validation; causal attention already gives every token
  exact access to all prior blocks at seq 512, so a compressed block memory is
  largely redundant unless it acts as a useful inductive/regularization bias;
  prior 63M additive/residual branches (depth-mix, parallel-GDN, qk-conv,
  gated-attn-v2) were mostly near-zero or negative. Higher audit risk; pursue
  only after LC-BLJ PASS or as a separate architecture track.

### 2.4 Conditional priority and rejected options

- **If R20 Stage 0 PASSES:** the immediate next spend is the already-reserved
  R20 63M BLJ confirmation (fresh reserved seeds, six fresh-domain slices,
  ~12 runs, ~13-15 GPU-h, ~$4-4.5 on Lium, TTL 20 h). Do not skip it; Round21
  LC-BLJ local pilot can run in parallel on the idle RTX 3050 if resources
  allow, but a R20 PASS does not retroactively authorize skipping its
  confirmation. Freeze LC-BLJ only after R20 result doc + merge so the base
  commit and consumed-evidence list are settled.
- **If R20 Stage 0 NO-GO (likely on current partial trend):** implement Round21
  LC-BLJ as above on a new branch/worktree, new seeds/slice, no tuning on R20
  consumed data.
- **Rejected as low-EV:** SIGReg/VICReg/InfoNCE/EMA-decay/lambda/block-size
  grids on R20 consumed evidence (tuning on consumed slice/seeds; low expected
  effect); another R19-style per-token latent loss (known readout compression);
  another standalone MTP/tied future-token head screen at 63M (already failed
  with larger param overhead); StepJEPA-style synthetic reasoning branch is a
  separate track (H3) not chosen now because it does not directly test Atom
  Zero LM pretraining/architecture feedback and requires a fresh synthetic
  generator. Revisit H3/H4 only if LM-pretraining JEPA is closed.

---

## 3. Freeze-quality design draft — Round21 Stage 0 (LC-BLJ, local P15)

> Everything in this section is a **draft to be frozen only after** R20 result,
> audit, fresh seed scan and fresh slice SHA verification. No tuning on R20
> consumed seeds/slice. Exact config/code hashes to be pinned at freeze.

### 3.1 Arms, exact differences, parameter counts

Run order: seed-major: for each of 3 seeds: `base`, `blj_only`, `lc_dyn`,
`lc_perm` (12 runs, one attempt each, no reruns after scoring).

| Arm | Trainer mode | Objective (on top of CE) | Trunk | Head trainable | EMA frozen | Total trainable | Extra incl EMA | Role |
|---|---|---|---:|---:|---:|---:|---:|---|
| `base` | `none` (default-off) | none (bit-exact R19/R20 base) | 13,791,401 | 0 | 0 | 13,791,401 | 0 | CE-only anchor/control |
| `blj_only` | `block_next` | `1.0*L_block + 0.1*SIGReg(pred)` (R20 BLJ exact, no decoder) | 13,791,401 | 53,888 | 24,768 | 13,845,289 | 78,656 | **same-seed R20 control replicate** |
| `lc_dyn` (**PRIMARY**) | `block_dec_next` | `1.0*L_block + 0.1*SIGReg(pred) + 0.1*L_dec_bag` | 13,791,401 | 78,848 | 24,768 | 13,870,249 | 103,616 | content-coupled JEPA |
| `lc_perm` | `block_dec_perm` | same as `lc_dyn`, but next-block EMA target **and** next-block bag target come from batch row `(b+1)%B`; valid mask still row `b` | 13,791,401 | 78,848 | 24,768 | 13,870,249 | 103,616 | correspondence/perm control |

Exact counts (verify by CPU audit at build):
- Projector E `Linear(384->64,bias)+LayerNorm(64)` = 24,640 + 128 = **24,768**.
- Predictor `GRU(64,64,1,batch_first)+Linear(64->64)` = 24,960 + 4,160 = **29,120**.
- R20 head = 53,888; decoder `Linear(64->384,bias)` = 384*64 + 384 = **24,960**.
- LC head trainable = **78,848** (+0.572% of trunk); EMA projector = 24,768;
  total trainable = **13,870,249**; all extra incl frozen = **103,616**
  (+0.751% of trunk, within the program's <1% trainable/extra budget).
- Decoder output logits = `F.linear(D(pred), tok_weight.detach())` (V=8192);
  decoder owns **no embedding parameters**; `tok.weight` receives no auxiliary
  gradient from the decoder because the output matrix is detached.

### 3.2 Frozen recipe (identical trunk/optimizer/data schedule to R20 Stage 0)

- Model P15: vocab 8192, dim 384, layers 6, heads 6, ff 1024, max_seq 512,
  `modern_block=True` (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated
  attention), `causal_sdpa=True`, no gradient checkpointing.
- Blocks: 32 tokens/block, seq 512 => 16 blocks, 15 next-block pairs/window;
  `m_k = mean` over 32 tokens of final normalized hidden `h = model.ln(trunk(x))`.
- Valid pair `(k,k+1)` iff neither block k nor block k+1 (in input `x`) contains
  `END_ID=2`; invalid pairs contribute to no loss/SIGReg/decoder/EMA gradient.
- Predictor inputs: online `z_k = E(m_k)` for k=0..14 only; causal GRU output
  `pred_{k+1}` = Linear(h_seq_k); **no future token ids or embeddings** are
  inputs to E, GRU, or decoder input.
- Target: `z*_{k+1} = stopgrad(E_ema(m_{k+1}.detach()))`; EMA decay 0.996 after
  every optimizer step on all E projector params; EMA params frozen/excluded
  from optimizers.
- Decoder target (labels only): for valid pair `(b,k)`, token ids
  `x[b, 32(k+1):32(k+2)]` (32 tokens, EOS-free by mask). `L_dec_bag =
  cross_entropy(logits_D, target_ids)` averaged over valid pairs and 32 target
  tokens. Uniform reference `ln(8192) = 9.010913` nats.
- Total objective: `L = CE + 1.0*L_block + 0.1*SIGReg(pred_valid) + 0.1*L_dec_bag`
  (all weights frozen: `lambda_lat=1.0`, `beta_sigreg=0.1`, `lambda_dec=0.1`;
  SmoothL1 beta 1.0; SIGReg 256 directions seed 0, 17 knots, t_max 3.0, on
  flattened valid predicted 64-d latents).
- Optimizer/recipe: Muon trunk exactly R20 (`--optimizer muon --muon-lr 0.02
  --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`,
  Nesterov; AdamW lr 6e-4, betas (0.9,0.95), eps 1e-8, wd 0.1 on embeddings/
  norms/1D/head; warmup 16, cosine; trunk grad clip 1.0). Separate head AdamW
  over all 78,848 trainable head params (E + predictor + decoder), lr 6e-4,
  same warmup/cosine shape, wd 0.1, betas (0.9,0.95), eps 1e-8, separate grad
  clip 1.0; EMA excluded; head excluded from Muon/trunk.
- Head init: separate `torch.Generator` seeded `seed + 1,000,003`; all Linear/
  GRU weights normal(0,0.02), all biases exactly 0 (including GRU bias_ih_l0
  and bias_hh_l0 — fix from R20 B1), LayerNorm affine weight 1/bias 0,
  decoder Linear weight normal(0,0.02)/bias 0; E_ema exact copy of E; global
  torch RNG preserved so per-seed trunk init hash is identical across all 4
  arms. Data order: same ChunkSampler seed per seed across arms; deterministic
  replay hash + sampler state checks.
- Logging/saving: log every 20 steps, val_every 0, save_every 1526 (final-
  only), causal SDPA, ASCII JSON logs. Base rows/checkpoint payload key-exact
  vs frozen R20 base; `blj_only` rows/payload key-exact vs R20 block rows plus
  no decoder fields (or a small explicit marker tested against R20; preferably
  bit-identical to R20 block_dyn when decoder disabled). LC rows add
  `decoder_loss`, `decoder_ce`, `decoder_perm_ce`, `decoder_top1`,
  `decoder_target_entropy` (non-gating diagnostics), plus all R20 keys.
- Fresh Stage 0 seeds (candidate, must be scanned fail-closed at build):
  **20270451, 20270452, 20270453**. Reserved Stage 1 seeds (not used in Stage 0,
  scan too): **20270461, 20270462, 20270463**. Design-time quick check found
  zero occurrences of `202704xx` in tracked main docs/research/tests/src and
  top-level temp docs; official scan must cover main + all worktrees + tracked
  & untracked files + temp top-level + `git log --all` history and fail closed
  on any non-allowlisted hit. Do not reuse any previously consumed seed blocks
  (see R19/R20 preregs/configs for exact forbidden list); no seed dropping or
  extra seeds after scoring.
- **Important build hygiene for this file:** this design report declares the
  candidate R21 seed block in a top-level temp file. Before R21 preflight, copy
  it into the allowlisted R21 package docs path and remove/move the top-level
  temp copy (or the fail-closed temp-top-level seed scan will/correctly should
  flag it). It contains no R19/R20 seed tokens, so it cannot trip the running
  R20 scan.

### 3.3 Fresh data / eval slice / overlap

- Training data: same pinned first 1GB shard `[0, 500,000,000)` of
  `byjameson/atom-zero-corpus-v6` tokens.bin, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
  tokenizer `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
- **New Stage 0 dev slice `dev_fineweb_r21`** (must fetch/verify SHA at freeze;
  do not invent hash): source `fineweb_edu` block `[0, 3,807,655,081)`, token
  range **`[1,750,000,000, 1,750,032,832)`** (32,832 tokens = 64 non-overlapping
  windows of 513 tokens), byte range **`3,500,000,000-3,500,065,663`** inclusive
  (65,664 bytes uint16-le), protocol x=ids[:-1], y=ids[1:], token-mean CE/bpb.
  Integer-disjoint from training shard `[0,500M)`, R19 D0 `[1,000M,1000032832)`,
  R20 `dev_fineweb_r20` `[1,500M,1500032832)`, R19 `fresh_fineweb_far`
  `[2,000M,2000032832)`, and all five other reserved R19 slices (>=3.857B).
  R21 manifest embeds pinned R19/R20 manifest references read-only; Stage 0
  scores ONLY `dev_fineweb_r21`; all six R19 reserved slices remain unopened.
- E0 co-metric: standard `eval_pretrain.py --windows 64 --seq 512` last 64
  windows of shard 1, reported alongside fresh slice; never tuned/gated for
  direction.
- Consumed evidence never reused: R19 Stage 0 and R20 Stage 0 packages/slices/
  seeds; applied JEPA synthetic splits/seeds; all retired mechanisms. R20
  reserved Stage 1 seeds are not reused by R21.

### 3.4 Metrics, probes and logs

- **Primary metric:** `dev_fineweb_r21` token-mean NLL (strict trunk-only eval,
  64 windows x seq 512) and bpb; E0 co-metric.
- **Block probe (R20-compatible, block/LC arms, fixed first-8 E0 windows):**
  predicted & target 64-d block latent `effective_rank`, `energy_fraction`,
  `mean_cosine`; `L_block`, `L_copy`, `prediction_gain = 1 - L_block/L_copy`;
  SIGReg; valid/candidate pair counts; window hash. Fresh-slice block probe is
  non-gating diagnostic.
- **New decoder probe (LC arms, fixed first-8 E0 windows):** on valid pairs,
  report `decoder_ce_truthful`, `decoder_ce_permuted` (same decoder logits vs
  next-block tokens from row `(b+1)%B`), `decoder_uniform_ce = ln(8192)`,
  `decoder_ce_gain_vs_uniform`, `decoder_top1_accuracy`, `decoder_top5_accuracy`,
  target token entropy, prediction/entropy sanity; also fresh-slice diagnostic
  (non-gating). Base/blj_only skip decoder probe (`skipped_no_decoder`).
  Also record a held-out **block-content linear probe** diagnostic (e.g.,
  ridge/linear from predicted latent to next-block token-bag top-k / mean
  token embedding, non-gating) to separate latent content from decoder fitting.
- **Hidden probe (all arms):** `trunk_hidden_rank_probe` on final normalized
  hidden at non-EOS token positions of `x=window[:,:-1]` on fixed first-8 E0
  probe batch AND full 64-window fresh slice; effective rank, energy, mean
  cosine, window hashes (R20-compatible schema).
- **Per-window NLL diagnostic (new, non-gating):** store 64 per-window NLLs
  for `dev_fineweb_r21` and E0 in eval JSON (prospective; enables paired
  bootstrap CIs without changing gates).
- **Training logs:** every 20 steps: `loss, ce_loss, jepa_aux_loss, block_loss,
  sigreg_loss, copy_loss, block_prediction_gain, decoder_loss, decoder_ce,
  decoder_perm_ce, decoder_top1, jepa_valid_pairs, jepa_candidate_pairs, lr,
  head_lr, tok_s, elapsed_s`; finite checks on every component; abort on
  non-finite.
- **Non-gating diagnostics:** paired seed deltas/95% t-CI, throughput, wall,
  peak memory, curves, E0 delta, per-window CI.

### 3.5 Stage 0 gates (frozen; fail-closed)

**Boundary semantics:** all `<=`/`>=` thresholds apply `+1e-12` tolerance in
the pass direction (e.g., `delta <= -0.005 + 1e-12`; `effect_rank >= 5.0 -
1e-12`; `energy >= 0.05 - 1e-12`; `mean_cosine <= 0.95 + 1e-12`; `gain >= 0.10
- 1e-12`; `rank_ratio >= 0.75 - 1e-12`; `hidden_energy >= 0.85 - 1e-12`;
`decoder_ce_truthful <= 8.0 + 1e-12`; `decoder_ce_truthful + 1e-12 <
decoder_ce_permuted` strict). Strict per-seed deltas `< 0`, mean comparisons
`<`, base NLL `< 6.0` remain strict. Compare unrounded floats; round only for
display.

- **S0-G0 integrity:** 12/12 runs complete **1526 steps / 50,003,968 tokens**;
  finite losses; exact frozen configs/CLI/model configs/params:
  - `base`: trunk 13,791,401 / head 0 / EMA 0 / total 13,791,401 / extra 0;
  - `blj_only`: trunk 13,791,401 / head 53,888 / EMA 24,768 / total 13,845,289
    / extra 78,656;
  - `lc_dyn` and `lc_perm`: trunk 13,791,401 / head 78,848 / EMA 24,768 /
    total 13,870,249 / extra 103,616;
  - per-seed initial trunk hash equality across all 4 arms; per-seed data-order
    equality (order hash + sampler state + deterministic replay); E0/probe
    window hashes identical across arms; fresh slice SHA-256 pinned match;
    manifest integer no-overlap checks; reserved R19 slices not scored;
    seed-scan ok, zero forbidden hits, candidate R21 seed block only in
    allowlist; checkpoint file SHA matches run/eval records; no missing/extra/
    duplicate/tampered artifacts; head owns no embedding params; decoder
    detached from tok.weight.
- **S0-G1 mechanics/health (primary `lc_dyn`, all 3 seeds):**
  - block probe on fixed first-8 E0 windows: predicted AND target latents
    `effective_rank >= 5.0`, `energy_fraction >= 0.05`, `mean_cosine <= 0.95`;
    block prediction gain over copy `>= 0.10`;
  - **decoder health:** truthful next-block bag CE `<= 8.0` nats (>=1.01 nats
    better than uniform `ln(8192)=9.010913`) AND strictly lower than row-
    permuted-target decoder CE on the same probe (this gate is calibrated only
    on non-pilot random smoke at build if needed, re-frozen before run);
  - hidden-rank preservation on BOTH fixed first-8 E0 probe batch AND fresh
    slice: per seed primary final-hidden `effective_rank >= 0.75 * base`
    (same seed) and `energy_fraction >= 0.85`; (also report `blj_only` rank
    ratio non-gating);
  - CE finite; base final fresh-slice NLL `< 6.0` nats (all 3 base seeds);
  - all head/decoder params exact; no NaN/Inf.
- **S0-G2 directional signal + specificity (fresh slice, paired over 3 seeds):**
  - **vs CE-only base:** paired mean `delta_base = NLL_lc_dyn - NLL_base <=
    -0.005` nats; at least **2/3** per-seed `delta_base < 0`;
  - **vs permuted control:** mean `lc_dyn` fresh NLL < mean `lc_perm` fresh NLL
    AND at least **2/3** paired deltas `(lc_dyn - lc_perm) < 0`;
  - **vs same-seed R20 control (`blj_only`):** mean `lc_dyn` fresh NLL < mean
    `blj_only` fresh NLL AND at least **2/3** paired deltas `(lc_dyn -
    blj_only) < 0` (attributes benefit to the content decoder over exact R20
    BLJ, not just extra params).
- **Verdicts:** any config/manifest/artifact/G0 integrity failure -> **NO-DATA**
  (fail closed, exit 1; fix only technical integrity under identical frozen
  flags or record blocker, no tuning/rerun-after-scoring). Otherwise **PASS**
  iff S0-G1 and S0-G2 all true; else **NO-GO** (valid integrity, exit 0; record
  exact paired deltas/health/blocker; do not spend paid compute; no tuning on
  consumed data; next action = new preregistered hypothesis).
- **Readable failure mapping:** decoder gate fails -> latent still cannot carry
  token content (collapse/under-constrained); hidden rank < 0.75 or energy <
  0.85 -> compression/readout harm; decoder healthy & hidden healthy but delta
  base fails -> real content-grounded block prediction still does not improve
  held-out NLL at this scale/budget (closes latent side-loss pretraining JEPA
  at P15, pivot to architecture/on-path or H3/H4); lc_dyn >= blj_only or fails
  perm -> effect not attributable to content coupling; invalid -> fix only
  technical integrity under frozen flags.

### 3.6 Stage 0 budget, run plan, launch skeleton

- **Hardware/cost:** local RTX 3050 6GB only, **$0**, no Lium/pod code in Stage
  0, no TTL. 12 runs x 1526 steps x 32,768 tokens = 600,046,848 tokens total
  (50,003,968 tokens/run).
- **Wall estimate:** R20 base measured 1199.5 s (39.9k tok/s) on an idle local
  GPU; R19 measured ~31.6k tok/s; local contention observed during R20
  block_dyn can push to ~19-26k tok/s. Assume ~33-45 min/run uncontended ->
  **~6.5-9 h sequential** for 12 runs; plan lock/idle check and do not run
  competing local GPU jobs; peak GPU memory expected ~2.4-2.7 GiB (well under
  6 GiB; R20 base peak 2349 MiB). Disk: final-only checkpoints ~125 MB x 12
  (~1.5 GB) + 1 GB shard + slices/eval (~2.6-3 GB total). Local RTX 3050 first;
  no cloud for Stage 0.
- **Launch skeleton (ONLY after audit; do not run now):**
  ```
  cd C:\Users\biris\AppData\Local\Temp\opencode\jepa_lcblj_wt
  python research/jepa_round21_stage0_runner.py --preflight-only
  python research/jepa_round21_stage0_runner.py
  python research/jepa_round21_stage0_aggregate.py --artifacts artifacts\jepa_round21_stage0 --config research\jepa_round21_stage0_config.json --out artifacts\jepa_round21_stage0\summary.json
  ```
  Runner downloads/verifies 1GB shard once (or reuses verified local copy via
  SHA), fetches/verifies `dev_fineweb_r21`, runs 12 runs sequentially, writes
  per-run `run.json`/`eval.json` and root artifacts (`status.json`,
  `runner.log`, `seed_scan.json`, `corpus_meta.json`, `preflight.json`,
  `slices/dev_fineweb_r21.bin`), aggregate writes `summary.json`.

### 3.7 Stage 1 scale-up (only after Stage 0 PASS + separate frozen prereg/audit)

- 63M Modern+Muon P15-analog (8L/768/12H/ff 2048, trunk 63,027,047; same
  Modern+Muon recipe) x 4 arms x 3 fresh reserved seeds (candidate 20270461-63)
  = **12 runs** x 3052 steps x 32,768 = 400,031,744 tokens/run (4.80B tokens
  total). Exact 63M head counts CPU-audited at freeze: projector 49,344, EMA
  49,344, predictor 29,120, decoder 49,920, LC head trainable 128,384
  (+0.204%), extra incl EMA 177,728 (+0.282%), total trainable 63,155,431.
- Eval: E0 co-primary + six reserved R19 fresh-domain slices (code,
  fineweb_far, math, smoltalk, ultrachat, wikitext) opened only at Stage 1;
  `dev_fineweb_r21` remains dev-only not in Stage 1 gates.
- Stage 1 gates (draft): G0 integrity 12/12 finite exact config/params/seed
  pairing/data order/slice SHAs/no forbidden seeds; T1 E0 paired mean
  `delta_base <= -0.01` nats and all 3 per-seed deltas < 0; T2 fresh-domain
  macro paired mean `<= -0.005` nats, >=4/6 domain mean deltas < 0, no domain
  mean delta > +0.02; T3 primary beats `blj_only` and `lc_perm` paired (mean <
  and >=2/3 per-seed <0); T4 block/decoder health + hidden-rank preservation
  (same thresholds as Stage 0); NO-DATA on integrity failure; NO-GO otherwise;
  no frozen-eval tuning.
- **Lium budget/TTL (if Stage 1 launched after PASS/audit):** 1x RTX 4090
  (or equivalent <= $0.35/h), measured M63 baseline ~1.04 h/run -> 12 runs
  ~12.5 GPU-h + eval/download overhead ~14-16 h total; expected $4.2-5.5 at
  $0.30-0.35/h; **TTL 20 h, spend cap $6.50**, one shard download, watcher
  verifies artifact hashes then destroys pod and confirms `lium ps` empty; no
  paid launch authorized by Stage 0 PASS alone (requires separate frozen Stage
  1 prereg + audit + seed scan). If Stage 1 OOM on 24GB, fallback batch/accum
  change must be pre-registered (not silent).

### 3.8 Operational risks & mitigations

| Risk | Mitigation |
|---|---|
| Local GPU contention with parallel arch confirmations (observed) | GPU lock/idle check in runner; sequential runner; wall budget 6.5-9 h; do not run other local training; if GPU busy wait, never silently fallback CPU |
| Decoder loss dominates or harms CE (λ_dec 0.1) | Frozen small weight 0.1; monitor CE vs base, decoder CE, hidden rank gates; no post-hoc weight tuning; perm and blj_only controls |
| Future-token overlap with failed MTP/tied-head family | Distinct 64-d latent bottleneck + bag target + EMA alignment + 25k params; attribution gate vs blj_only; fallback embedding-mean decoder variant decided before freeze if needed |
| Readout compression repeats R19 | 32-token block pressure + hidden-rank preservation gates >=0.75 base and energy >=0.85 on probe + fresh slice (per seed) |
| Leakage / embedding gradient | Predictor gets only past pooled hidden; decoder uses detached tok.weight; target ids labels only; tests perturb future tokens and verify no predictor/input dependence and tok.weight aux grad unchanged |
| Seed freshness / allowlist contamination | Full fail-closed scan at build (main + worktrees + temp top-level + git history); candidate block checked; move/copy this design doc into allowlisted R21 docs and remove top-level temp copy before preflight; no R19/R20 seed reuse |
| Partial/tampered artifacts & resume | Final-only checkpoint; no mid-run resume (ChunkSampler re-permutes); runner skips only complete valid artifacts, fails closed on partial/invalid/tampered; strict JSON duplicate-key/NaN rejection |
| Config/pin drift after fixes | Re-freeze config raw/LF/canonical SHA + prereg pin table after every edit; audit verifies runtime pins; pre-run fix commits recorded like R20 B1 |
| Evaluation power / noise near 0.005 | Keep frozen gate; add prospective per-window NLL arrays + paired bootstrap CI as non-gating diagnostic; report all seeds/deltas, no seed dropping |
| Disk/artifact growth | Final-only checkpoints; ~3 GB Artifacts budget; archive/cleanup policy after result; do not delete failed runs |

---

## 4. Exact repo files/functions likely to change

All on a new branch/worktree off main **after** R20 result is merged/recorded;
frozen R19/R20 files stay byte-identical. LC-BLJ is training-only and does
**not** modify `TransformerLM`; all new code is sibling/additive.

### 4.1 New files (planned)

| Path | Purpose / key functions |
|---|---|
| `src/atomzero/jepa_block_dec.py` | New head/decoder module reusing frozen `atomzero.jepa_block` (`block_pool_hidden`, `block_pair_valid_mask`, `BlockJepaHead` pieces) and `atomzero.jepa` (`sigreg`, `collapse_metrics`, `ema_update`, `random_directions`). Classes `BlockTokenDecoder`, `BlockJepaDecHead` (owns projector `E`, predictor GRU+Linear, decoder `D`, frozen EMA projector; state_dict keys explicit; `trainable_parameters()`, `ema_parameters()`, `update_ema()`, `encode_target()`, `decoder_logits(pred, tok_weight_detached)`). Functions `decoder_param_count`, `head_dec_param_counts`, `build_block_dec_head`, `init_block_dec_head_`, `count_trainable_params`, `count_ema_params`, `block_dec_jepa_loss` (returns R20 terms + `decoder_loss`, `decoder_ce`, `decoder_perm_ce`, `decoder_top1`, `valid_pairs`, etc.; guards variant/mask/weights/shapes; detached tok.weight; label targets), `block_dec_mechanism_probe`, `decoder_mechanism_probe`, `trunk_hidden_rank_probe` (import/reuse). |
| `research/train_lm_block_jepa_dec.py` | Sibling trainer copied pattern from `train_lm_block_jepa.py`, frozen R20 file untouched. `JEPA_DEC_MODES = ("none", "block_next", "block_dec_next", "block_dec_perm")`; `JEPA_MODE_TO_VARIANT`; `resolve_jepa_config(args)` fail-closed guards (`--jepa-dec-weight` allowed exactly `0.1`; block/EMA/proj/pred/lat/sigreg guards; `none` rejects non-defaults; `block_next` rejects decoder flags; `ddp` rejected); `jepa_config_mismatch`; `build_parser`; `main` (model build same; head/decoder build with local Generator seed+1,000,003; separate head AdamW over all trainable head+decoder params; EMA excluded; grad clip 1.0 head; save payload includes `jepa_head`, `jepa_config`, head optimizer, param/optimizer group metadata, hashes; log keys). Default-off `none` base must be bit-exact to R20/R19 base. |
| `research/eval_lm_block_jepa_dec.py` | Sibling eval; `load_checkpoint_dir` strict trunk-only + head/decoder strict load + declared param validation + no embedding keys; `run_eval` computes E0, fresh slice, hidden probe, block probe, decoder probe (truthful/permuted/top-k), per-window NLL arrays; `evaluate_slice`, `evaluate_e0`, `_windows_tensor_from_slice`, `parse_args`, `main`; rejects reserved slices in Stage 0. |
| `research/build_jepa_r21_slices.py` + `research/jepa_round21_slices_manifest.json` | Fetch/verify fresh `dev_fineweb_r21` range/SHA, embeds R19/R20 manifest refs read-only, integer no-overlap validation, tamper tests. |
| `research/jepa_round21_stage0_config.json` | Frozen config: arms, seeds, recipe, eval, gates, thresholds, source pins, budget, consumed evidence; raw/LF/canonical SHAs pinned in schema. |
| `research/jepa_round21_stage0_schema.py` | `validate_config`, `frozen_config_problems`, `verify_source_pins`, `validate_seed_scan`, `validate_block_dec_probe`, `validate_hidden_probe`, `validate_eval_report`, `validate_run_record`, `validate_run_artifacts`, arm/flag/order helpers (`arm_spec`, `arm_jepa_config`, `expected_trainer_flags`, `expected_eval_flags`), strict JSON helpers. |
| `research/jepa_round21_stage0_runner.py` | Adapted R20 runner: seed scan (main+worktrees+temp top-level+git history; R21 allowlist; excludes own artifacts tree; strict reuse/validation of existing `seed_scan.json` + linkage on SKIP), tokenizer resolution, corpus verify/download, slice verify, preflight CLI/help/param/source-pin audit, `build_train_cmd`, `build_eval_cmd`, `initial_trunk_hash_for_config`, `replay_for_cfg`, checkpoint inspect/classification fail-closed, sequential train/eval subprocess runner (GpuMemorySampler, peak memory), status/log/artifacts writes. |
| `research/jepa_round21_stage0_aggregate.py` | Fail-closed aggregate + boundary helpers (`pass_mean_delta_lte_threshold`, `pass_block_effective_rank_ge_threshold`, `pass_energy_fraction_ge_threshold`, `pass_mean_cosine_le_threshold`, `pass_prediction_gain_ge_threshold`, `pass_hidden_rank_ratio_ge_threshold`, `pass_hidden_energy_fraction_ge_threshold`, `pass_decoder_ce_le_threshold`, `pass_decoder_lt_permuted`, `pass_base_fresh_nll_lt_threshold`, `pass_strict_negative`), G0/G1/G2 conditions, verdicts PASS/NO-GO/NO-DATA, exit code, tamper/missing/extra/dup checks. |
| `tests/test_jepa_block_dec.py` (and/or `tests/test_jepa_r21_contracts.py`) | CPU contract/audit tests (Section 5). |
| `docs/JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md`, `docs/JEPA_ROUND21_LC_BLJ_PREREG.md` (later `docs/JEPA_ROUND21_STAGE0_RESULT.md`) | Design, frozen prereg + pin table, result doc after 12 runs only. |

### 4.2 Frozen files that must not change in Round21 work

`docs/JEPA_ROUND19_*`, `docs/JEPA_ROUND20_*`, `research/jepa_round19_*`,
`research/jepa_round20_*`, `research/jepa_newdirection_slices*`,
`research/build_jepa_blocklatent_slices.py`, `research/train_lm_block_jepa.py`,
`research/eval_lm_block_jepa.py`, `src/atomzero/jepa_block.py`,
`src/atomzero/jepa_lm.py`, `src/atomzero/jepa.py`,
`src/atomzero/transformer.py`, `src/atomzero/muon.py`,
`src/atomzero/gated_deltanet.py`, `src/atomzero/ttt_memory.py`,
`research/train_dense_lm.py`, `research/eval_pretrain.py`,
`research/adapter_runtime.py`, R19/R20 artifacts.

If Rank 3 (BLM-JEPA) were ever chosen instead, `src/atomzero/transformer.py`
(`TransformerLM.__init__`, `config_dict`, `from_config`, `_forward_hidden`,
`forward`, `forward_with_hidden`), `research/train_dense_lm.py`/sibling trainer,
eval checkpoint config validation, and Muon routing (`src/atomzero/muon.py`)
would additionally change; not in LC-BLJ.

---

## 5. Required tests/audits and past audit bug-class checklist

### 5.1 Contract/audit tests required for Round21 package

1. **Param/init tests:** exact P15 counts (trunk 13,791,401; head 53,888 for
   `blj_only`; head 78,848 for LC; EMA 24,768; totals 13,845,289 / 13,870,249;
   extras 78,656 / 103,616; decoder 24,960; 63M counts in build audit if Stage 1
   package). All biases zero incl GRU `bias_ih_l0`/`bias_hh_l0`; decoder bias 0;
   LayerNorm affine 1/0; init consumes no global RNG; trunk init hash identical
   across all 4 arms per seed; head init spec-compliant RNG stream/out-weight
   hash regression; EMA exact copy of E; EMA 24,768 frozen and excluded from
   optimizer; optimizer groups exactly trunk vs head (10+ decoder tensors in
   head), separate clip; head state keys have no `tok`/`embed`.
2. **Loss/mask/leakage tests:** block mask pair EOS-free both blocks (synthetic
   EOS cases, last block excluded); SmoothL1/SIGReg/decoder-CE formulas and
   reduction; empty-valid-pairs returns zero aux loss with finite gradient
   (no NaN); decoder target ids only labels, masked per valid pair; detached
   `tok.weight` produces no aux gradient into embedding (aux-only backward with
   detached hidden leaf -> `tok.weight.grad is None`; CE still trains embedding);
   predictor does not receive future token ids/embeddings (perturb future tokens
   and verify predictor input/prediction at earlier pair unchanged); target
   `requires_grad=False`; stop-grad; perm shifts both EMA target and decoder bag
   across batch row `(b+1)%B` while mask stays row b; B=1 wrap deterministic.
3. **EMA tests:** update after every optimizer step, decay 0.996 on all E
   params incl LN; excluded from optimizer state; frozen.
4. **Default-off/bit-parity tests:** `--jepa-mode none` checkpoint file SHA/log
   keys/payload bit-identical to frozen R20 trainer base; `blj_only` mode
   bit-identical to frozen R20 `block_next` trainer (if decoder disabled) or
   documented exact difference; no silent fallback; non-default flags with
   `none` fail closed; `ddp` rejected; `--jepa-dec-weight` only exact 0.1.
5. **Probe/eval tests:** block probe + hidden probe + decoder probe deterministic
   on fixed synthetic windows; decoder truthful CE < permuted on a synthetic
   memorized case; eval strict-loads trunk-only and head/decoder; declared params/
   hash/metadata tamper fail closed; per-window NLL array length 64 and finite;
   reserved R19 slices rejected in Stage 0; fresh slice SHA/manifest tamper fail
   closed; E0/probe window hashes identical.
6. **Gates/aggregate tests:** PASS / NO-GO / NO-DATA fixtures for every
   condition; boundary `+1e-12` pass-direction for every `<=`/`>=`; strict `<0`
   and `<` untoleranced; exact mean/per-seed/perm/blj_only attribution checks;
   missing/extra/duplicate/tampered artifacts; invalid JSON/duplicate keys/NaN;
   verdict exit codes (0 for PASS/NO-GO, 1 for NO-DATA); no partial gate
   short-circuit masking G0.
7. **Runner/seed/slice tests:** seed scan forbidden/allowlist/temp/worktree/
   history cases; existing `seed_scan.json` strict-load/reuse/linkage on SKIP;
   partial/invalid checkpoint classification fail closed; preflight config/
   source-pin/CLI/param audit; slice build/verify `--verify-only`/tamper/no-overlap;
   tokenizer resolution via git common dir and explicit `--tokenizer`.
8. **Tiny CPU smoke (not gate evidence):** 2-step trainer + eval with dim 32/1
   layer/seq 64/batch 2 on real tiny slices/probes, finite losses/checkpoint
   save-load; explicitly not gate evidence. CPU full targeted tests + full suite
   verification per repo rules.

### 5.2 Past audit bug classes to check explicitly

- **Seed pairing/freshness/RNG:** same-seed init trunk hash equality across all
  arms; same ChunkSampler seed/order hash/sampler state/replay; head init must
  not consume global RNG or skip zeroing GRU/Linear biases (R20 B1 bug: GRU
  biases were initially nonzero and consumed RNG draws; fixed pre-run with
  spec-stream test and re-frozen pins); seed scan must exclude runner-owned
  artifacts tree, ignore old ignored artifacts, scan main+all worktrees+temp
  top-level+git history, strict-load/reuse existing `seed_scan.json` and verify
  `run.json` seed-scan hash on SKIP; fail closed on fresh forbidden hit/tamper;
  design/prereg/config/test files allowlisted only by exact path; beware seed
  tokens in stray temp design docs (including this one).
- **Gate boundaries:** `+1e-12` tolerance only in pass direction for `<=`/`>=`;
  strict `<0`/`<` comparisons stay strict; exact unrounded float comparisons;
  per-seed vs mean vs paired conditions; base anchor `< 6.0`; no post-hoc
  threshold changes; NO-DATA exit 1 vs NO-GO exit 0.
- **Default-off bit parity:** `--jepa-mode none` must produce baseline-key-exact
  logs/checkpoint bytes (R19/R20 base checkpoints tested bit-identical to
  `train_dense_lm.py`); no extra params/state-dict keys/optimizer/RNG; frozen
  R19/R20 files untouched and sibling scripts used.
- **Checkpoint/eval metadata:** strict trunk-only load plus strict head/decoder
  load; declared vs computed param counts; initial/final trunk hashes;
  `jepa_config` schema/mode match; no embedding keys in head; probe window
  hashes; checkpoint SHA in run/eval records; config hash canonical/raw/LF;
  avoid R18-style post-run trunk provenance repair by verifying at save/eval;
  align prereg wording with actual probe source before launch (R19 erratum
  wording mismatch).
- **Package isolation:** new branch/worktree off settled main; no modifications
  to main checkout while building; no cross-worktree imports; run with no
  inherited `PYTHONPATH`; tokenizer resolved from main data via git common dir
  or explicit flag; artifacts directory gitignored; config source pins cover all
  runtime files; schema pins docs/tests/config; avoid circular self-pins.
- **Fail-closed/no silent fallback:** unknown CLI flag/value or mismatched
  resume/config -> abort; partial checkpoint -> refuse not restart; missing/
  invalid probe/slice/corpus/tokenizer -> abort; no CPU fallback in CUDA-required
  runner; no silent skip of missing/extra/duplicate artifacts; no automatic
  rerun after scoring; deterministic single attempt per run.
- **Other prior JEPA bugs:** R15/R18 checkpoint wrapper/trunk hash repair;
  R17 EMA target collapse (health gates absolute + relative rank/energy);
  R19 tied-embedding auxiliary gradient leakage (asserted detached/no aux grad);
  slice manifest `created_utc` byte-difference caveat (pin authoritative bytes,
  do not regenerate at Stage 0); lock/reopen/subprocess env cleanup.

---

## 6. Summary / decision

- **Recommendation:** after Round20 completes, record result and merge/close
  appropriately; then implement **Round21 LC-BLJ** (Light-Decoder Coupled
  BlockLatent-JEPA) on a new branch/worktree off settled main: P15 13.8M,
  4 arms (`base`, `blj_only`, `lc_dyn` primary, `lc_perm`) x 3 fresh seeds
  (candidate Stage 0 block 20270451-20270453; reserved 20270461-20270463;
  fail-closed scan at build), new dev slice `dev_fineweb_r21`
  `[1.75B, 1.750032832B)` (SHA fetched/frozen at build), 12 runs x 1526
  steps / 50.0M tokens each, ~6.5-9 h local RTX 3050, $0.
- **Success gates:** S0-G0 integrity (12/12 exact params/hashes/seed-scan/
  slice/no-leakage) + S0-G1 mechanics/health (block rank/energy/cosine/gain,
  decoder CE <= 8.0 and < permuted, hidden rank >= 0.75 base & energy >= 0.85
  on probe + fresh slice, base NLL < 6) + S0-G2 directional (mean lc_dyn - base
  <= -0.005 nats, >=2/3 negative; beats lc_perm mean and >=2/3 paired; beats
  blj_only mean and >=2/3 paired). PASS -> separate prereg + 63M 12-run Lium
  confirmation (TTL 20h, cap $6.50, ~14-16h, ~$4.2-5.5). NO-GO -> record
  blockers, no paid compute, no tuning; closes decoder-free/coupled side-loss
  JEPA at P15 and pivot to architecture/on-path (BLM) or H3/H4 reasoning.
- **Ranked alternatives:** (2) HM-BLJ hierarchical multi-horizon decoder-free
  block JEPA; (3) BLM-JEPA block-latent memory on residual path / conditional
  R20 63M confirmation first if R20 passes. Low-EV regularizer/lambda/EMA grids
  and R19 per-token loss rejected.

**Report path:** `C:\Users\biris\AppData\Local\Temp\opencode\jepa_round21_design.md`
