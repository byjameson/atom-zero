# JEPA Applied Round17 Prereg (frozen)

Status: **FROZEN** before any Round17 model training or E13 scoring. Local-only
research protocol; default-off; **no product path, capability, ASI/RSI,
Terminal-Bench or release claim**. **Results are pending**: no Round17
training run or E13 frozen-eval scoring was launched during preparation; all
70 run JSONs and the aggregate summary are pending a future approved
GPU/Lium run. The result doc after an approved run will be
`docs/JEPA_APPLIED_ROUND17.md`.

## Base and frozen lineage
- Worktree branch: `research/jepa-applied-round17`, worktree
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round17_wt`,
  branched from the documented Round16 tip `ce152be5` (Round16 Candidate #2
  NO-GO result commit; frozen R14/R15/R16 files unchanged).
- Round14 closed NO-GO on consumed E10 (arith gap +.0812, date +.1867;
  strict per-family >= .10 fails); Round15 OLR-JEPA closed NO-GO on consumed
  E11 (arith +.0733, date +.1278); Round16 Candidate #2 soft
  outcome-distribution JEPA closed NO-GO on consumed E12 (arith -0.0495,
  date +0.0456). Postmortem/diagnosis: `docs/JEPA_POSTMORTEM_AND_REDESIGN.md`.
- All previous applied evaluations **E1-E12 and the legacy Round5 eval are
  consumed**; E12 is consumed by Round16 and is excluded from E13 prompts
  through its pinned prompt-hash reference. No previous eval is re-scored,
  tuned on, or reused for selection. **E13 is consumed by this round: exactly
  one attempt, no frozen-eval tuning, no post-hoc seed/recipe/gate changes, no
  reruns after scoring.**
- Frozen controls `ce_final` and `ce_dense` keep the Round14 `rolece_final`
  and `rolece_dense` recipes unchanged: 1,725,952 params, same frozen Round5
  train-only augmentation manifest (`research/jepa_applied_round5_aug_manifest.json`,
  file SHA-256
  `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`,
  canonical SHA-256
  `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`;
  3,360 original + 20,000 augmented = 23,360 train rows) and source data SHAs.
  All seven arms record the frozen config key `jepa_target=ema_solution` and
  `target_ema_decay=0.996` uniformly; controls receive no latent/SIGReg/margin
  loss and no predictor/target parameters.

## Single frozen formulation: EMA solution-view JEPA (EMA target on privileged gold view)
Round17 freezes the following exact formulation (all 7 arms included; no
optional omission):
1. **Online/context view v_o (unchanged CE path):** the same masked step
   inputs as R14 (`prompt_ids`/`prompt_mask` + `step_ids`/`step_mask` from
   `parse_trace` where the result span is `<mask>` and carried prior results
   are `<mask>`). `h_seq = model.rollout(prompt, step_ids, step_mask)`; CE is
   the unchanged R14 final-valid-step gold result-token CE via
   `decode_logits(h_final, final_ids)` (teacher-forced BOS + gold final-result
   prefix, including EOS; dense per-step CE for `ce_dense` only). Gold step
   tokens are **not** read by the online rollout or CE path.
2. **Target/solution view v_g:** same prompt + `step_gold_ids`/`gold_mask`
   from `parse_trace` (gold step strings contain the real operands/results,
   e.g. `a x b = product`). Target forward mirrors `rollout` exactly but uses
   the frozen target trunk and is **step-causal**: gold step `t` only attends
   to gold steps `0..t`; `z_0` is unaffected by future gold steps. For
   `ema_single` the target view is instead the masked context view
   (`step_ids`/`step_mask`); for `ema_multi` and `ema_multi_shuffled` the
   target view is the gold solution view.
3. **Target trunk T_xi (EMA copy, stop-grad):** `T_xi = (encoder, cell, ln)`
   of the online `SkillLatentExecutor` = **1,561,216** frozen parameters
   (exactly `1,725,952 - dec_cell 164,480 - dec_ln 256`), initialized as a
   deepcopy of the online trunk at model build (no RNG consumed, bitwise
   equal at step 0), `requires_grad=False` on every parameter, forward always
   under `torch.no_grad()` in `eval()` mode. Updated **after every**
   `optimizer.step()` with exact EMA decay **0.996**:
   `theta_target <- 0.996 * theta_target + 0.004 * theta_online` over encoder,
   cell and ln parameters (`target_ema_decay=0.996`). The base frozen config
   key `ema_decay=0.99` is retained uniformly but unused; the target trunk
   attribute is named `target_trunk` (not `target_encoder`) so the frozen
   Round1 trainer's legacy EMA branch is inert and exactly one post-step EMA
   update is performed.
4. **Predictor P_phi:** the existing 2-layer non-residual MLP
   `128 -> 256 -> GELU -> 128` (**65,920** params) on valid-step online hidden
   states `h_V`; no residual, no rollout/role embeddings.
5. **Objective:** `L = CE_final + 2.0 * L_align + 0.1 * L_info` with
   `L_align = mean over valid steps t < lengths[i] of (1/128) * ||P(h_online) -
   stopgrad(z_target)||^2` (elementwise MSE over valid-step rows, equal weight
   per valid step), `L_info = SIGReg(h_V) + SIGReg(p_V)` where
   `h_V` = online hidden states at valid steps and `p_V = P(h_V)`; SIGReg is
   the frozen `atomzero.jepa.sigreg` (256 deterministic directions, 17 knots,
   t_max 3.0). Padded steps contribute nothing; CE_final is unchanged.
6. **Frozen parameter counts and optimizer:** trainable total
   `rolejepa_final` = **1,791,872** = 1,725,952 shared + 65,920 predictor;
   target trunk **1,561,216** frozen, excluded from the AdamW optimizer and
   keeping `.grad is None`; full EMA state = 3,353,088. Run JSON
   `params`/`trainable` record the trainable total (1,791,872 for EMA arms;
   1,725,952 for `ce_final`/`ce_dense`/`sigreg_only`/`margin_aux`);
   `frozen_target_params` records 1,561,216 (EMA) or 0; `total_state_params`
   records 3,353,088 (EMA) or 1,725,952. `param_breakdown` trainable sums to
   the trainable total and frozen sums to 1,561,216 (`target_trunk`) or empty.
7. **Frozen recipe/config:** steps 32000, batch 64, dim 128, heads 4, layers
   2, ff 256, hidden 256, dec_hidden 256, max_seq 128, max_answer_tokens 12,
   lr 2e-3, warmup_steps 100, min_lr_ratio .05, weight_decay .01, grad_clip
   1.0, ema_decay .99, target_ema_decay .996, tie_embeddings true,
   date_sample_fraction .5, `jepa_target=ema_solution`, `jepa_weight=2.0`,
   `sigreg_weight=0.1`, `margin_aux_weight=0.2`, `margin_aux_target=1.0`,
   non-residual 2-layer predictor. CLI/trainer fail closed on seed outside
   50-59, unknown arm, residual flag, `jepa_weight != 2.0`,
   `sigreg_weight != 0.1`, `margin_aux_weight != 0.2`,
   `target_ema_decay != 0.996`, `jepa_target != ema_solution`, missing gold
   keys/shape mismatch/non-finite loss, or param-count drift.

## Frozen arms (10 seeds each: 50, 51, 52, 53, 54, 55, 56, 57, 58, 59)
All arms use the same frozen Round5 train-only augmentation (23,360 rows),
same optimizer/recipe and same source data; same-seed initial shared module
weights (encoder, cell, ln, dec_cell, dec_ln) are identical across all arms
because construction order consumes RNG identically before optional predictor/
target modules (target trunk is deepcopy, consuming no RNG). Batch sampling
uses the same `random.Random(seed*101 + 17)` stream with the same draw order
(32 arith then 32 date rows per step) for every arm; no arm consumes the
shared data-order RNG for any auxiliary purpose.
- `ce_final` (model `rolece_final`, 1,725,952): CE_final only.
- `ce_dense` (model `rolece_dense`, 1,725,952): dense per-step CE only.
- `sigreg_only` (model label `rolejepa_final`, 1,725,952; no predictor/target):
  `CE_final + 0.1 * SIGReg(h_V)`.
- `margin_aux` (model label `rolejepa_final`, 1,725,952; no predictor/target/
  SIGReg): `CE_final + 0.2 * mean_{valid final-answer tokens} ReLU(1.0 -
  gold_margin)`, where `gold_margin = logit_gold - max_{j != gold} logit_j`
  on the unchanged R14 teacher-forced final-answer logits over all final-mask
  positions (including EOS, same positions as CE_final).
- `ema_single` (1,791,872 trainable + 1,561,216 frozen target): EMA target
  trunk on the **masked context view**; `CE_final + 2.0 * L_align + 0.1 *
  (SIGReg(h_V) + SIGReg(p_V))`.
- `ema_multi` (**PRIMARY**; same params): EMA target trunk on the **gold
  solution view** (step-causal); same objective.
- `ema_multi_shuffled` (same params): same as `ema_multi` except each row
  i's target solution view (its prompt + gold step tokens) is replaced by a
  different same-(skill, length) row j's complete target solution view
  (arith paired only with arith; date only with date; step-causal on the
  partner view). The per-step derangement is drawn from a local
  `random.Random` seeded with the first 8 big-endian bytes of
  `sha256("<seed>|<step>|<skill>|<length>")`, with no fixed points; the
  shared data-order RNG is never touched. Batch 64 has 32 arith + 32 date
  rows so every group has size 32; any group with <2 rows fails closed. At
  eval, latent target metrics for `ema_multi_shuffled` use the example's own
  gold solution view (shuffle is a training-pairing control only).

## Frozen evaluation: E13
- Split version: `skills_v24_applied_round17_eval_v1`; fresh split seed
  **20261236**; fresh model seeds **50, 51, 52, 53, 54, 55, 56, 57, 58, 59**
  (10 seeds; 7 arms x 10 seeds = **70 runs**, one attempt).
- Construction: deterministic fresh 720 prompt-only rows = 360 arith + 360
  date from frozen `skills_v24` templates a1-a8/d1-d4 and the same per-template
  quotas as E10-E12 (arith a1 46, a2 48, a3 46, a4 43, a5 44, a6 44, a7 45,
  a8 44; date d1 150, d2 152, d3 29, d4 29), generator templates/date pool
  and template RNG scheme
  `sha256("<split_version>|<seed>|<family>|<template>")[:8]` big-endian.
- E13 manifest: `research/jepa_applied_round17_eval_manifest.json`, file
  SHA-256
  `51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3`,
  canonical eval SHA-256
  `5d43e466fa47914d813d597992d9223f13cb8abc9bd33ded62d8b4ec0cf82f56`.
- E13 prompt hashes: `research/jepa_applied_round17_e13_prompt_hashes.json`,
  file SHA-256
  `40cd675fc8494da6136f293402a125edf6dc2871f7da443587d7cd6024c8fc74`
  (360 arith + 360 date = 720 unique normalized-prompt hashes).
- Zero-overlap evidence (enforced by manifest audit and re-verified
  fail-closed by evaluator/trainer/aggregate/tests): overlap with `skills_v24`
  source train/dev/eval = 0; frozen Round5 train-only augmentation = 0;
  legacy Round5 frozen eval = 0; consumed prompt-hash references E1, E2, E3,
  E4, E5, E6, E7, E8, E9, E10, E11 and **E12** = 0 each; internal prompt
  overlap = 0; internal id overlap = 0; 720/720 unique prompts/ids;
  deterministic routing audit 720 checked, 0 handled, 0 route mismatches.
  Consumed E12 reference is
  `research/jepa_applied_round16_e12_prompt_hashes.json` (SHA-256
  `f93e10109d3efa81074f75101e8d1e997e14259cd5661dfaced94ea2ce0774eb`, source
  manifest `research/jepa_applied_round16_eval_manifest.json` SHA-256
  `77ef268edbc0843f5a621030b4eea5e71b22608a8fb4fe44d1267d8cf74b2acb`,
  canonical SHA-256
  `8d5cabc9b671b31fedfea4f7bcf96d542a39892ad364016465d07f23ca847041`).
- Deterministic regeneration (`write_e13_manifest`/`build_e13_manifest` and
  `write_e13_prompt_hashes`) must be byte-identical to the pinned files; any
  manifest/prompt-hash/source/aug/helper tamper fails closed. The trainer E13
  loader verifies the pinned manifest file SHA, full provenance/leakage/helper
  checks and canonical eval SHA via `research/jepa_applied_round17_eval.py`
  before training/scoring. Passing `--eval-manifest ""` only opts into
  diagnostic mode; aggregate accepts only `frozen_eval=true` runs.
- Source pins (unchanged): `skills_v24/arith_train.jsonl`
  `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509`;
  `skills_v24/date_train.jsonl`
  `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8`;
  `skills_v24/manifest.json`
  `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf`;
  `chat_en_bpe8k.json`
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.

## Run matrix, commands, budget and time estimate
70 runs total, independent (no cross-run teacher target files; no tokenlm arm
in R17). Run artifacts: `artifacts/run_{arm}_s{seed}.json`,
`artifacts/model_{arm}_s{seed}.pt`. Frozen command sequence per seed `s` in
`50 51 52 53 54 55 56 57 58 59` and arm in order `ce_final ce_dense
sigreg_only margin_aux ema_single ema_multi ema_multi_shuffled`:

```bash
for s in 50 51 52 53 54 55 56 57 58 59; do
  for arm in ce_final ce_dense sigreg_only margin_aux ema_single ema_multi ema_multi_shuffled; do
    python research/jepa_applied_round17_skill_fallback.py \
      --arm "$arm" --seed "$s" --steps 32000 --batch 64 --device cuda \
      --jepa-target ema_solution --jepa-weight 2.0 --sigreg-weight 0.1 \
      --margin-aux-weight 0.2 --target-ema-decay 0.996 \
      --aug-arith 10000 --aug-date 10000 \
      --eval-manifest research/jepa_applied_round17_eval_manifest.json \
      --aug-manifest research/jepa_applied_round5_aug_manifest.json \
      --save-model "artifacts/model_${arm}_s${s}.pt" \
      --out "artifacts/run_${arm}_s${s}.json"
  done
done
python research/jepa_applied_round17_aggregate.py \
  --artifacts artifacts --out round17_summary.json \
  --manifest research/jepa_applied_round17_eval_manifest.json --data-dir data
```

- Estimate: **~8 GPU hours total** for 70 runs (~$2.4 at RTX 4090 ~$0.30/h;
  R16 measured ~1.88 h for 20 runs including 5 tokenlm runs; R17 has 7 arms x
  10 seeds with heavier EMA target forwards and no tokenlm). Budget guard:
  at most 12 pod-hours and $3.50 pod spend; pod destroyed immediately after
  artifact download and completion.
- Environment pins: `tokenizers==0.23.3`, RTX 4090, CUDA available; environment
  check must report ok true before launch.
- No network/model change after launch; only code identical to the pinned
  SHAs below. No E13 tuning, no seed dropping/adding, no reruns after scoring.
  E1-E12 remain consumed; E13 becomes consumed when scored. No frozen
  R14/R15/R16 artifact is changed.
- No GPU/Lium training was launched during preparation; all freeze checks are
  CPU contract tests / manifest verification.

## Frozen metrics (computed by evaluator, validated fail-closed by aggregate)
- Existing exact / extraction / verifier-pass / per-template metrics and
  generated-answer rows (R14 path unchanged).
- Arithmetic error decomposition over failed generated arithmetic rows:
  priority-ordered mutually exclusive categories
  `non_integer_or_missing`, `plus_minus_1` (|pred-gold|=1), `off_by_10`,
  `equals_step0_intermediate`, `copied_prompt_operand`,
  `same_length_digit` (non ±1/±10 with equal digit length), `other_integer`;
  counts, fractions of errors and error counts by template; sums validated.
- Matched-pair contingency: `ema_multi` vs each of the 6 other arms, per
  family, matched by row id per seed and pooled over 10 seeds (3,600 pairs per
  family): both_correct, primary_only_correct, comparator_only_correct,
  both_wrong, total (plus per-seed counts).
- Calibration/margin metrics on the unchanged R14 teacher-forced final-answer
  token logits (`decode_logits(h_final, final_ids)`) over all valid final-mask
  positions (including EOS) per family and combined: top1-top2 logit margin
  mean, median, fraction < 0.5 nat; gold NLL mean; top1 accuracy; per-token
  Brier `mean((conf - correct)^2)` using top1 confidence; sequence confidence
  = product of per-token top1 probabilities over the final-answer tokens;
  sequence correct = all final-answer token argmaxes equal gold; sequence ECE
  over 10 equal-mass bins sorted by (confidence, id) with contiguous
  boundaries `i*n//10` and `ECE = sum_b (n_b/n) * |acc_b - conf_b|`;
  teacher-forced sequence accuracy.
- Latent metrics over valid-step eval hidden states: effective_rank,
  energy_fraction, mean_cosine (frozen `collapse_metrics`) for `h_V` (online,
  all arms), `z_V` (target trunk, EMA arms; arm's target view, own gold view
  for multi/shuffled, masked view for single), `p_V = P(h_V)` (EMA arms);
  thresholds effective_rank >= 3.0 and energy_fraction >= .05, all finite.
- Ridge probes: deterministic 5-fold closed-form ridge regression from 128-d
  online `h_0` (masked view) and target `z_0` (arm's target view; gold step-0
  view for primary `ema_multi`) to the scalar gold arithmetic step-0
  intermediate result (360 arithmetic E13 rows). Folds
  `int(sha256(id).hexdigest(),16) % 5`; features standardized per train fold
  (mean/std, std clamp 1e-6); targets centered on train-fold mean; ridge
  lambda = 1.0 on standardized features; predictions rounded to nearest
  integer; accuracy = exact integer match over held-out folds; majority-class
  baseline and rounded MAE reported. Target sanity rule: mean across 10 seeds
  of target `z_0` ridge accuracy >= 0.50 is **informative**; near chance is
  mean accuracy <= max(0.20, mean majority baseline + 0.05); if not
  informative and near chance the label is exactly
  **"target view uninformative"**; otherwise **"weakly informative"**.
  Both target and online probes are reported for every arm (target only for
  EMA arms; online all arms). Tier1(e) requires `ema_multi` informative.
- Loss component logging: `ce_final`/`ce_dense` -> `{"ce"}`; `sigreg_only` ->
  `{"ce","sigreg"}`; `margin_aux` -> `{"ce","margin_aux"}`; EMA arms ->
  `{"ce","align","sigreg_h","sigreg_p","sigreg"}` with `sigreg =
  sigreg_h + sigreg_p` (finite, nonnegative); train log entries as before.

## Gates (frozen before any E13 scoring; fail-closed)
Paired per-seed differences `d_i = metric(ema_multi, seed_i) -
metric(comparator, seed_i)` over n=10 seeds; two-sided 95% t CI
`mean(d) +/- t_{0.975,9} * sd(d)/sqrt(10)` with **t_{0.975,9} = 2.262**
(hardcoded as `T_CRIT_975_DF9`). Gate comparisons use unrounded values.
- **G0 integrity/provenance:** exactly 70 expected run files, all complete
  (steps_configured = steps_completed = 32000), `diagnostic=false`,
  `frozen_eval=true`, round=17, scheme, arm/model/seed, E13 manifest/file/
  canonical/split pins, input/aug SHAs, augmentation provenance, per-arm
  param counts/breakdown, optimizer audit (optimizer numel = trainable total,
  0 target tensors in optimizer, target grads None after train, EMA updates =
  32000 for EMA arms / 0 otherwise), loss-part schema, family bucket/template
  schema, calibration/ECE-bin/ latent/probe/error-decomposition schema,
  row ids/order/expected/template match frozen E13, all values finite, no
  extra/missing run files. Any G0 failure -> NO-GO.
- **Tier 1:**
  - **T1a:** arithmetic `ema_multi - ce_final` paired mean > 0 AND 95% CI
    lower bound > **+0.02**.
  - **T1b:** arithmetic `ema_multi - ce_dense` point mean > 0 AND 95% CI
    lower bound > 0.
  - **T1c:** date `ema_multi - ce_final` non-inferiority: point mean >= 0 AND
    95% CI lower bound > **-0.02**; AND date `ema_multi - ce_dense` point
    mean >= 0.
  - **T1d health:** every run finite/complete; extraction >= .95 for each
    family in every run; online `h_V` (all arms) and target `z_V`/predictor
    `p_V` (EMA arms) effective_rank >= 3.0 and energy_fraction >= .05; no
    NaN/collapse flags.
  - **T1e target sanity:** mean target `z_0` ridge probe accuracy for
    arithmetic step-0 intermediate result >= 0.50 (informative); both target
    and online probe reported; near chance label exactly "target view
    uninformative". Target uninformative -> T1e fails -> Tier 1 fails.
  - **Tier 1 = T1a AND T1b AND T1c AND T1d AND T1e.**
- **Tier 2 (JEPA-specific):** arithmetic `ema_multi - comparator` paired mean
  > 0 AND 95% CI lower bound > 0 for EACH comparator `sigreg_only`,
  `margin_aux`, `ema_single`, `ema_multi_shuffled`; **Tier 2 = all four.**
- **Outcome / interpretation (no post-hoc changes):**
  - **PASS** iff G0 AND Tier 1 AND Tier 2: supports the full pre-registered
    EMA solution-view JEPA hypothesis over CE controls and all JEPA-specific
    controls (research-only; still no product/capability claim).
  - **TIER1_ONLY** iff G0 AND Tier 1 AND NOT Tier 2: `ema_multi` clears the
    CE-control accuracy/non-inferiority/health/probe gates but does not beat
    every JEPA-specific control; supports only the CE-control statement, not
    a JEPA-specific mechanism claim.
  - **TIER2_ONLY** iff G0 AND Tier 2 AND NOT Tier 1: beats JEPA-specific
    controls but fails CE-control/non-inferiority/health/probe; partial
    diagnostic only, no primary win claim.
  - **NO-GO** otherwise (including any G0 failure): hypothesis not supported
    on E13; E13 remains consumed; no tuning.
  - No release, capability, ASI/RSI or Terminal-Bench claim follows; this is a
    local-only research gate with no product claim and no claim of a
    capability or default-promotion win. No product wiring, default promotion
    or public publishing is performed (local-only, default-off).

## Frozen code SHAs (LF-normalized SHA-256; CRLF -> LF)
- `research/jepa_applied_round17_eval.py`: `468b81716eee70397ca6ff885e1c88e27a7dfa6740b2f9f1d7fa9b49abd71c87`
- `research/jepa_applied_round17_skill_fallback.py`: `c82420ee7f4a4780f44e48e8b14d128683c8167ed47661640b20ed081278f3aa`
- `research/jepa_applied_round17_aggregate.py`: `20ee3f08411e1778b32a85b6ef6de494265092b3c099a3b3c236fae15072adeb`
- `research/jepa_applied_round17_eval_manifest.json`: `51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3`
- `research/jepa_applied_round17_e13_prompt_hashes.json`: `40cd675fc8494da6136f293402a125edf6dc2871f7da443587d7cd6024c8fc74`
- `tests/test_jepa_applied_round17_contracts.py`: `d3bdcf81e2ea2a44dd055fc4006d88864eb467d7c759f1d0c33b73f4267e305d`

## Preparation verification (before any final run)
- E13 generated deterministically via `research/jepa_applied_round17_eval.py`;
  manifest and prompt hashes regenerated byte-identically and pinned above;
  canonical eval SHA
  `5d43e466fa47914d813d597992d9223f13cb8abc9bd33ded62d8b4ec0cf82f56`;
  deterministic checks 720/720 checked, 0/720 handled, 0/720 route
  mismatches; overlaps with source/aug/legacy/E1-E12 all 0; internal prompt/id
  unique 720/720.
- Model parameter counts/config invariants are verified through the Round17
  wrapper; CPU contract suite covers constants/config guards, R14 control
  recipe parity, param counts, same-seed init parity, EMA init/exactness/
  post-step timing and optimizer exclusion, gold isolation from online CE,
  step causality of `z_0`, manual loss equivalence, R14 control math
  equivalence, padding invariance, derangement shuffle pairing, shape/
  finiteness/collapse guards, ridge probe/ECE/error decomposition, evaluator
  metric schema, checkpoint round-trip, 2-step CPU smoke and batch-order
  parity across arms, main run-field guards, E13 manifest/prompt-hash pins and
  byte-identical regeneration, tamper rejection, aggregate paired-t gates/
  outcomes/contingency and end-to-end synthetic 70-run bundle, and frozen
  prereg pins. Exact pass count/time: `python -m pytest -q
  tests/test_jepa_applied_round17_contracts.py` -> **28 passed in 118.50s**
  (CPU, 2026-12-27); no Round17 training run completed and no E13 scoring
  was performed during preparation (results pending).
