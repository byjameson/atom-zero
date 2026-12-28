# JEPA Applied Round18 Prereg (frozen)

Status: **FROZEN** before any Round18 model training or E14 scoring. Local-only
research protocol; default-off; **no product path, capability, ASI/RSI,
Terminal-Bench or release claim**. Results are pending: no Round18 training
run or E14 frozen-eval scoring was launched during preparation; all 60 run
JSONs and aggregate summary are pending an approved GPU/Lium run. The result
doc after an approved run will be `docs/JEPA_APPLIED_ROUND18_RESULT_PENDING.md`
(placeholder now).

## Base and frozen lineage
- Worktree branch: `research/jepa-applied-round18`, worktree
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round18_wt`,
  branched from documented Round17 tip `7a9deb76` (Round17 G0 NO-GO result
  commit; frozen R14/R15/R16/R17 files unchanged).
- Round17 closed NO-GO because frozen G0 failed on all 10 `ema_multi_shuffled`
  seeds (`p_V.effective_rank_ok` false; mean effective rank ~1.6339 < 3.0),
  with no Tier1/Tier2 evaluation; descriptively `ema_multi` arith .2620 /
  date .6805 and target `z_0` probe .0125 ("target view uninformative").
  Round14/15/16 applied rounds closed NO-GO with strict arithmetic gap below
  .10. Those E1-E13 splits and legacy Round5 eval are **consumed**; no
  previous eval is re-scored, tuned on, or reused for selection.
- **E14 is consumed by this round: exactly one attempt, no frozen-eval
  tuning, no post-hoc seed/recipe/gate changes, no reruns after scoring.**
- Frozen controls `ce_final`/`ce_dense`/`sigreg_only`/`margin_aux` keep the
  Round17/Round14 recipes unchanged (1,725,952 params; frozen Round5
  train-only augmentation manifest `research/jepa_applied_round5_aug_manifest.json`,
  file SHA-256
  `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`,
  canonical SHA-256
  `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`;
  3,360 original + 20,000 augmented = 23,360 train rows). All arms record
  frozen config key `jepa_target=solution_teacher` uniformly.

## Train-only preflight and pre-registered fallback (before freezing)
- Non-gated train-only preflight (`research/jepa_applied_round18_preflight.py`,
  JSON `research/results/jepa_applied_round18_preflight.json`, evidence
  `docs/preflight/JEPA_APPLIED_ROUND18_PREFLIGHT.md`) used only frozen
  `skills_v24` train arithmetic rows (1,680 rows) and existing frozen R14
  dense-teacher checkpoints (`jepa14_artifacts/model_rolece_dense_aug_s30..34.pt`);
  **E14 manifest was never read by preflight**.
- Exact R17 ridge probe (5 folds, lambda 1.0, standardized, rounded integer
  exact; majority baseline mean .020833) mean over 5 checkpoints:
  hidden-state gold-view `z_0` **.013690**; hidden-state masked-view `.027619`;
  pre-registered fallback decoder-query outcome-state gold-view `z_0`
  **.014762**; decoder-query masked-view `.023095`. Teacher-forced step-0
  result-token exact on same rows: masked row exact `1.000000`, gold row
  exact `.832262`.
- **Both gold-view probes are clearly below .50**, so the pre-registered
  fallback is applied: target state is the frozen dense-CE teacher
  decoder-query outcome state `u_t = dec_ln(h_t + dec_cell([h_t, tok(BOS)]))`
  on the same gold solution view (and same state on masked view for the
  `masked_teacher` control).
- **Reported issue (not silently changing gates):** frozen T1e threshold
  **0.50 is kept unchanged**; preflight indicates the scalar linear ridge
  probe is near the ~2% majority floor for both hidden and decoder-query
  gold-view states even though the dense teacher's own teacher-forced step-0
  result-token exact rate is high. This is flagged for independent audit
  before launch; no E14 data was used to change gates.

## Single frozen formulation: FSV-JEPA (frozen solution-view JEPA)
1. **Online/context view v_o (unchanged CE path):** same masked step inputs as
   R17 (`parse_trace`: result span and carried prior results are `<mask>`).
   `h_seq = model.rollout(prompt, step_ids, step_mask)`; CE_final is unchanged
   R14 final-valid-step gold result-token CE via `decode_logits`; dense per-step
   CE for `ce_dense` only. Gold step tokens are not read by online rollout/CE.
2. **Target branch (frozen dense-CE teacher, stop-grad, no EMA):** the
   same-seed frozen `ce_dense` checkpoint's full shared module
   `(encoder, cell, ln, dec_cell, dec_ln)` = **1,725,952** parameters is copied
   into `FrozenTeacherTrunk`, requires_grad=False, eval mode, forward under
   `torch.no_grad()`. No optimizer step/EMA update touches it
   (`target_updates=0`, `ema_updates=0`). Loading consumes no RNG.
3. **Target views and outcome state:** target hidden states are computed
   step-causally from the prompt and either the gold solution steps
   (`sol_teacher`: prompt + `step_gold_ids`/`gold_mask`; step `t` attends only
   to steps `0..t`) or masked steps (`masked_teacher`: prompt + `step_ids`/
   `step_mask`). The target state is the decoder-query outcome state
   `z_t = dec_ln^T(h_t^T + dec_cell^T([h_t^T, tok^T(BOS)]))`, identical to the
   first result-token decoder state in `decode_logits`; `z_0` is unaffected by
   future view steps. At eval target metrics for `sol_teacher` use the
   example's own gold view; `masked_teacher` uses its masked view.
4. **Predictor P_phi:** existing 2-layer non-residual MLP
   `128 -> 256 -> GELU -> 128` (**65,920** params) on valid-step online hidden
   states `h_V`; no residual, no rollout/role embeddings.
5. **Objective:** `L = CE_final + 2.0 * L_align + 0.1 * L_info` with
   `L_align = mean over valid steps t < lengths[i] of (1/128) * ||P(h_online) -
   stopgrad(z_target)||^2` (equal weight per valid step), `L_info =
   SIGReg(h_V) + SIGReg(p_V)` where `p_V = P(h_V)`; SIGReg is frozen
   `atomzero.jepa.sigreg` (256 deterministic directions, 17 knots, t_max 3.0).
   Padded steps contribute nothing; CE_final unchanged.
6. **Frozen parameter counts and optimizer:** trainable total
   `sol_teacher`/`masked_teacher` = **1,791,872** = 1,725,952 shared + 65,920
   predictor; frozen target = **1,725,952** (encoder+cell+ln+dec_cell+dec_ln),
   excluded from AdamW and keeping `.grad is None`; total state = **3,517,824**.
   Controls `ce_final`/`ce_dense`/`sigreg_only`/`margin_aux` = **1,725,952**
   trainable, 0 frozen; total state 1,725,952. Run JSON `params`/`trainable`
   record trainable total; `frozen_target_params` records 1,725,952 (target) or
   0; `total_state_params` records 3,517,824 or 1,725,952; `param_breakdown`
   trainable sums to trainable total and frozen sums to 1,725,952
   (`target_trunk`) or empty. Run JSON also records
   `target_state=decoder_query_outcome`, `trunk_sha256`,
   `dense_teacher_checkpoint_sha256`, `dense_teacher_trunk_sha256`,
   `target_trunk_sha256`, `target_updates=0`, `target_expected_updates=0`.
7. **Frozen recipe/config:** steps 32000, batch 64, dim 128, heads 4, layers
   2, ff 256, hidden 256, dec_hidden 256, max_seq 128, max_answer_tokens 12,
   lr 2e-3, warmup_steps 100, min_lr_ratio .05, weight_decay .01, grad_clip
   1.0, ema_decay .99 (legacy base key retained, no target EMA),
   tie_embeddings true, date_sample_fraction .5,
   `jepa_target=solution_teacher`, `jepa_weight=2.0`, `sigreg_weight=0.1`,
   `margin_aux_weight=0.2`, `margin_aux_target=1.0`, non-residual 2-layer
   predictor. CLI/trainer fail closed on seed outside 60-69, unknown arm,
   residual flag, `jepa_weight != 2.0`, `sigreg_weight != 0.1`,
   `margin_aux_weight != 0.2`, `jepa_target != solution_teacher`, target arm
   without same-seed Round18 `ce_dense` checkpoint, control arm with dense
   checkpoint flag, wrong teacher model/round/scheme/seed/trunk hash, missing
   gold keys/shape mismatch/non-finite loss/param-count drift.

## Frozen arms (10 fresh seeds each: 60, 61, 62, 63, 64, 65, 66, 67, 68, 69)
All arms use same frozen Round5 train-only augmentation (23,360 rows), same
optimizer/recipe, same source data; same-seed initial shared module weights
identical across all arms (teacher checkpoint load consumes no RNG). Batch
sampling uses `random.Random(seed*101 + 17)` with same draw order (32 arith
then 32 date per step) for every arm.
- `ce_final` (model `rolece_final`, 1,725,952): CE_final only.
- `ce_dense` (model `rolece_dense`, 1,725,952): dense per-step CE only;
  saves `artifacts/model_ce_dense_s{seed}.pt` used as same-seed teacher target
  by target arms.
- `sigreg_only` (model label `rolejepa_final`, 1,725,952; no predictor/target):
  `CE_final + 0.1 * SIGReg(h_V)`.
- `margin_aux` (model label `rolejepa_final`, 1,725,952; no predictor/target/
  SIGReg): `CE_final + 0.2 * mean ReLU(1.0 - gold_margin)` over final-answer
  tokens.
- `sol_teacher` (**PRIMARY**; 1,791,872 trainable + 1,725,952 frozen): frozen
  dense-CE teacher decoder-query outcome target on the **gold solution view**;
  `CE_final + 2.0 * L_align + 0.1 * (SIGReg(h_V) + SIGReg(p_V))`.
- `masked_teacher` (same params): identical frozen teacher/outcome state/loss
  but target view is the **masked context view**; isolates the privileged
  solution-view mechanism from generic latent distillation.
- Retired from R17: `ema_single`, `ema_multi`, `ema_multi_shuffled`
  (EMA target family; shuffled pairing structurally collapses predictor rank).
  Seven R17 arms become six Round18 arms; no EMA arm remains.

## Frozen evaluation: E14
- Split version `skills_v24_applied_round18_eval_v1`; fresh split seed
  **20261237**; fresh model seeds **60-69** (10 seeds; 6 arms x 10 seeds =
  **60 runs**, one attempt).
- Construction: deterministic fresh 720 prompt-only rows = 360 arith + 360
  date from frozen `skills_v24` templates a1-a8/d1-d4 and same per-template
  quotas as E10-E13 (arith a1 46, a2 48, a3 46, a4 43, a5 44, a6 44, a7 45,
  a8 44; date d1 150, d2 152, d3 29, d4 29). Generator templates/date pool and
  template RNG scheme `sha256("<split_version>|<seed>|<family>|<template>")[:8]`
  big-endian.
- E14 manifest: `research/jepa_applied_round18_eval_manifest.json`, file
  SHA-256
  `2260434078d2930cf0fa6365b65f0d9058cdfe3c256a176976c5e92fc4d3089d`,
  canonical eval SHA-256
  `bf864b4044b6f071c291eb7db76a2484c5871361489614236a02626654a2464a`.
- E14 prompt hashes: `research/jepa_applied_round18_e14_prompt_hashes.json`,
  file SHA-256
  `200eb449c1a4819579331a96e6ffa3d3263b08f91cf94d2c64bed3f810ef9a66`
  (360 arith + 360 date = 720 unique normalized-prompt hashes).
- Zero-overlap evidence (enforced fail-closed by manifest audit and
  re-verified by evaluator/trainer/aggregate/tests): overlap with `skills_v24`
  source train/dev/eval = 0; frozen Round5 train-only augmentation = 0;
  legacy Round5 frozen eval = 0; consumed prompt-hash references E1, E2, E3,
  E4, E5, E6, E7, E8, E9, E10, E11, E12 and **E13** = 0 each; internal prompt
  overlap = 0; internal id overlap = 0; 720/720 unique prompts/ids;
  deterministic routing audit 720 checked, 0 handled, 0 route mismatches.
  Consumed E13 reference is
  `research/jepa_applied_round17_e13_prompt_hashes.json` (SHA-256
  `40cd675fc8494da6136f293402a125edf6dc2871f7da443587d7cd6024c8fc74`, source
  manifest `research/jepa_applied_round17_eval_manifest.json` SHA-256
  `51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3`,
  canonical SHA-256
  `5d43e466fa47914d813d597992d9223f13cb8abc9bd33ded62d8b4ec0cf82f56`).
- Deterministic regeneration (`build_e14_manifest`/`write_e14_manifest` and
  `write_e14_prompt_hashes`) must be byte-identical to pinned files; any
  manifest/prompt-hash/source/aug/helper tamper fails closed. Trainer E14
  loader verifies pinned manifest file SHA, full provenance/leakage/helper
  checks and canonical eval SHA via `research/jepa_applied_round18_eval.py`
  before training/scoring. Passing `--eval-manifest ""` opts into diagnostic
  mode; aggregate accepts only `frozen_eval=true` runs.
- Source pins (unchanged): `skills_v24/arith_train.jsonl`
  `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509`;
  `skills_v24/date_train.jsonl`
  `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8`;
  `skills_v24/manifest.json`
  `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf`;
  `chat_en_bpe8k.json`
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.

## Run matrix, commands, budget and time estimate
60 runs total, independent across arms/seeds. Run artifacts:
`artifacts/run_{arm}_s{seed}.json`, `artifacts/model_{arm}_s{seed}.pt`;
target arms require same-seed `artifacts/model_ce_dense_s{seed}.pt`. Frozen
driver order per seed: `ce_dense`, `ce_final`, `sigreg_only`, `margin_aux`,
`sol_teacher`, `masked_teacher` (ce_dense must run first). Equivalent command
sequence for seed `s` in `60 61 62 63 64 65 66 67 68 69`:

```bash
for s in 60 61 62 63 64 65 66 67 68 69; do
  for arm in ce_dense ce_final sigreg_only margin_aux sol_teacher masked_teacher; do
    extra=""
    if [ "$arm" = "sol_teacher" ] || [ "$arm" = "masked_teacher" ]; then
      extra="--dense-teacher-checkpoint artifacts/model_ce_dense_s${s}.pt"
    fi
    python research/jepa_applied_round18_skill_fallback.py \
      --arm "$arm" --seed "$s" --steps 32000 --batch 64 --device cuda \
      --jepa-target solution_teacher --jepa-weight 2.0 --sigreg-weight 0.1 \
      --margin-aux-weight 0.2 $extra \
      --aug-arith 10000 --aug-date 10000 \
      --eval-manifest research/jepa_applied_round18_eval_manifest.json \
      --aug-manifest research/jepa_applied_round5_aug_manifest.json \
      --save-model "artifacts/model_${arm}_s${s}.pt" \
      --out "artifacts/run_${arm}_s${s}.json"
  done
done
python research/jepa_applied_round18_aggregate.py \
  --artifacts artifacts --out round18_summary.json \
  --manifest research/jepa_applied_round18_eval_manifest.json --data-dir data
```

Or sharded driver: `python run_round18.py --seeds 60 61 62 63 64` and
`python run_round18.py --seeds 65 66 67 68 69` on two pods (recommended for
TTL safety; 30 runs each ~7.5-8 h wall) or one pod with all 60 runs (~15-16 h
estimated, requiring TTL >= 18 h). Per-seed estimate from R17 measured
seconds: controls ~790-850s, target arms ~1,030-1,050s (6 arms ~5,385s =
1.5 h/seed; 10 seeds ~15 GPU-h). Cost ~$4.50-4.90 at RTX 4090 ~$0.30/h;
budget guard at most 20 pod-hours and $6.00 total pod spend; destroy pods
immediately after artifact download and completion (verify `lium ps` empty).
Environment pins: `tokenizers==0.23.3`, CUDA RTX 4090; `check_env.py` must
report ok true before launch. No network/model change after launch; only
code identical to pinned SHAs. No E14 tuning, no seed dropping/adding, no
reruns after scoring. No GPU/Lium training was launched during preparation.

## Frozen metrics (computed by evaluator, validated fail-closed by aggregate)
- Existing exact / extraction / verifier-pass / per-template metrics and
  generated-answer rows (R14 path unchanged).
- Arithmetic error decomposition over failed generated arithmetic rows:
  priority-ordered mutually exclusive categories
  `non_integer_or_missing`, `plus_minus_1`, `off_by_10`,
  `equals_step0_intermediate`, `copied_prompt_operand`, `same_length_digit`,
  `other_integer`; counts, fractions, by-template counts validated.
- Matched-pair contingency: `sol_teacher` vs each of the 5 other arms, per
  family, matched by row id per seed and pooled over 10 seeds (3,600 pairs per
  family): both_correct, primary_only_correct, comparator_only_correct,
  both_wrong, total (plus per-seed counts).
- Calibration/margin metrics on unchanged R14 teacher-forced final-answer
  token logits: top1-top2 margin mean/median/fraction < 0.5 nat, gold NLL,
  top1 accuracy, Brier, sequence confidence, sequence correct, sequence ECE
  over 10 equal-mass bins, teacher-forced sequence accuracy.
- Latent metrics over valid-step eval hidden states: effective_rank,
  energy_fraction, mean_cosine (frozen `collapse_metrics`) for `h_V` (all
  arms), `z_V` (target branch, target arms; arm's target view), `p_V = P(h_V)`
  (target arms); thresholds effective_rank >= 3.0 and energy_fraction >= .05,
  all finite.
- Ridge probes: deterministic 5-fold closed-form ridge regression from 128-d
  online `h_0` (masked view) and target `z_0` (arm's target view; gold step-0
  view for `sol_teacher`, masked for `masked_teacher`) to scalar gold
  arithmetic step-0 intermediate result (360 arithmetic E14 rows); folds
  `int(sha256(id).hexdigest(),16) % 5`; standardized per train fold (std clamp
  1e-6); targets centered; lambda 1.0; rounded-integer exact accuracy;
  majority baseline and rounded MAE reported. Target sanity rule: mean across
  10 seeds of target `z_0` ridge accuracy >= 0.50 is **informative**; near
  chance is mean <= max(0.20, mean majority + 0.05); if not informative and
  near chance label is exactly **"target view uninformative"**; else
  **"weakly informative"**. Both target and online probes reported.
  Tier1(e) requires primary `sol_teacher` target informative. Preflight
  issue (scalar probe near floor) is recorded above; threshold unchanged .50.
- Loss component logging: `ce_final`/`ce_dense` -> `{"ce"}`; `sigreg_only` ->
  `{"ce","sigreg"}`; `margin_aux` -> `{"ce","margin_aux"}`; target arms ->
  `{"ce","align","sigreg_h","sigreg_p","sigreg"}` with `sigreg = sigreg_h +
  sigreg_p` (finite, nonnegative).

## Gates (frozen before any E14 scoring; fail-closed)
Paired per-seed differences `d_i = metric(sol_teacher, seed_i) -
metric(comparator, seed_i)` over n=10 seeds; two-sided 95% t CI
`mean(d) +/- t_{0.975,9} * sd(d)/sqrt(10)` with **t_{0.975,9} = 2.262**
(hardcoded `T_CRIT_975_DF9`). Gate comparisons use unrounded values.
- **G0 integrity/provenance (fail-closed):** exactly 60 expected run files,
  all complete (steps_configured = steps_completed = 32000),
  `diagnostic=false`, `frozen_eval=true`, round=18, scheme, target_state,
  arm/model/seed, E14 manifest/file/canonical/split pins, input/aug SHAs,
  augmentation provenance, per-arm param counts/breakdown, optimizer audit
  (optimizer numel = trainable total, 0 target tensors in optimizer, target
  grads None after train, ema_updates=0/expected=0, target_updates=0/
  expected=0), target trunk provenance (target arms:
  `dense_teacher_checkpoint_sha256 == same-seed ce_dense saved_model_sha256`;
  `dense_teacher_trunk_sha256 == target_trunk_sha256 == same-seed ce_dense
  trunk_sha256`; controls empty target fields), loss-part schema, family
  bucket/template schema, calibration/ECE-bin/latent/probe/error-decomposition
  schema, row ids/order/expected/template match frozen E14, all values
  finite, latent health (`h_V` all arms; `z_V`/`p_V` target arms) finite
  effective_rank >= 3.0 and energy_fraction >= .05, no extra/missing run
  files. Any G0 failure -> **NO-GO**.
- **G1 anchor/sanity:** all runs complete/finite and extraction >= .95 per
  family in every run; `ce_dense` arithmetic mean exact >= .50; ceiling:
  `ce_final` and `ce_dense` family means both < .90 on arithmetic and date
  (control saturation; ceiling failure -> NO-GO/no uplift claim).
- **Tier 1:**
  - **T1a:** arithmetic `sol_teacher - ce_final` paired mean > 0 AND 95% CI
    lower bound > **+0.02**.
  - **T1b:** arithmetic `sol_teacher - ce_dense` point mean > 0 AND 95% CI
    lower bound > 0.
  - **T1c:** date `sol_teacher - ce_final` non-inferiority: point mean >= 0
    AND 95% CI lower bound > **-0.02**; AND date `sol_teacher - ce_dense`
    point mean >= 0.
  - **T1d health:** every run finite/complete; extraction >= .95 for each
    family in every run; `h_V` (all arms), `z_V`/`p_V` (target arms)
    effective_rank >= 3.0 and energy_fraction >= .05; no NaN/collapse flags.
  - **T1e target sanity:** mean target `z_0` ridge probe accuracy for
    arithmetic step-0 intermediate result for primary `sol_teacher` >= 0.50
    (informative); both target and online probes reported; near-chance label
    exactly "target view uninformative"; target uninformative -> T1e fails.
  - **Tier 1 = T1a AND T1b AND T1c AND T1d AND T1e.**
- **Tier 2 (JEPA-specific):** arithmetic `sol_teacher - comparator` paired
  mean > 0 AND 95% CI lower bound > 0 for EACH comparator `sigreg_only`,
  `margin_aux`, `masked_teacher`; **Tier 2 = all three.**
- **Outcome / interpretation (no post-hoc changes):**
  - **PASS** iff G0 AND G1 AND Tier 1 AND Tier 2: supports the FSV-JEPA
    formulation over CE controls and all JEPA-specific controls (research-only;
    no product/capability claim).
  - **TIER1_ONLY** iff G0 AND G1 AND Tier 1 AND NOT Tier 2: clears
    CE-control accuracy/non-inferiority/health/probe gates but does not beat
    every JEPA-specific control; supports only the CE-control statement.
  - **TIER2_ONLY** iff G0 AND G1 AND Tier 2 AND NOT Tier 1: beats JEPA-specific
    controls but fails CE-control/non-inferiority/health/probe; partial
    diagnostic only, no primary win claim.
  - **NO-GO** otherwise (including any G0 or G1 failure): hypothesis not
    supported on E14; E14 remains consumed; no tuning.
  - No release, capability, ASI/RSI or Terminal-Bench claim follows; local-only
    research gate with no product claim and no default-promotion win (no claim
    of capability, release or product benefit). No product wiring, default
    promotion or public publishing (local-only, default-off).

## Frozen code SHAs (LF-normalized SHA-256; CRLF -> LF)
- `research/jepa_applied_round18_eval.py`: `4227b15df949efa441472aea2f05a9f430e099a2a5389a6e5d169112cd082a65`
- `research/jepa_applied_round18_skill_fallback.py`: `5441e9edb28bd285bcbf4beed7b538cb8a0640a75b57badc98a5e3e26338770f` (post-run provenance fix; pre-run SHA was `331b3e87946845a751a6f06bb62044cbbbcfc5e61b3c1bde5ad9a15ce2ebb538`)
- `research/jepa_applied_round18_aggregate.py`: `437d1ca556402b1ea1ede2330e7e0964234311fc75a319e8c4803377c6ee1745`
- `research/jepa_applied_round18_driver.py`: `39e77067dcfeacb88830ca6e58e5bde1a6652c2125a48b4e8fe62e0432a1fe4f`
- `research/jepa_applied_round18_bundle.py`: `0fee3b877c5e3bffebcf3ee83b27763836adfef567b9dfe38db8c7f568299632`
- `research/jepa_applied_round18_preflight.py`: `198432d33fcf129b5d0abe1c2ca501b2975d8e7fa457c1a275653e8842e48cbb`
- `research/jepa_applied_round18_eval_manifest.json`: `2260434078d2930cf0fa6365b65f0d9058cdfe3c256a176976c5e92fc4d3089d`
- `research/jepa_applied_round18_e14_prompt_hashes.json`: `200eb449c1a4819579331a96e6ffa3d3263b08f91cf94d2c64bed3f810ef9a66`
- `research/results/jepa_applied_round18_preflight.json`: `99f1558ff84c543c9e28e940c02ca2bba98cd940e7b5d85894dad3b2ca704642`
- `tests/test_jepa_applied_round18_contracts.py`: `2813d592e4e69915b1166fed44e1e740cf79c27b6cb296c250a5ba8f4008008e` (post-run provenance regression test; pre-run SHA was `1e5b460671be346ff35f958dd2d0e9af0bb8d8add0a3cda04fe8f6bcfc00a728`)

## Preparation verification (before any final run)
- E14 generated deterministically via `research/jepa_applied_round18_eval.py`;
  manifest and prompt hashes regenerated byte-identically and pinned above;
  canonical eval SHA
  `bf864b4044b6f071c291eb7db76a2484c5871361489614236a02626654a2464a`;
  deterministic checks 720/720 checked, 0/720 handled, 0/720 route
  mismatches; overlaps with source/aug/legacy/E1-E13 all 0; internal prompt/id
  unique 720/720.
- Preflight evidence recorded in
  `docs/preflight/JEPA_APPLIED_ROUND18_PREFLIGHT.md` and JSON above; fallback
  applied before freeze; no E14 training/scoring performed before freeze.
- CPU contract suite covers constants/config guards, R14 control recipe
  parity, param counts, same-seed init parity, teacher checkpoint
  loading/hash/seed guards, frozen target/optimizer exclusion, no EMA
  updates, gold isolation, step causality, manual loss equivalence, padding
  invariance, step-causality/outcome-query formula, shape/finiteness guards,
  checkpoint round-trip, 2-step CPU smoke all arms, evaluator metrics,
  E14 pins/tamper/regen/zero overlap with E13, aggregate G0/G1/Tier1/Tier2/
  contingency/provenance and synthetic 60-run bundle, driver/bundle/preflight
  checks, and frozen prereg pins. Exact pass count/time:
  `python -m pytest -q tests/test_jepa_applied_round18_contracts.py` ->
  **15 passed** (CPU, 2026-12-28; initial 63.83s, final re-run 73.71s); no
  Round18 training run completed and no E14 scoring was performed during
  preparation (results pending).

## Post-run provenance repair (after all 60 runs; no recipe/gate change)

- **Defect found during aggregate integrity checks:** every run JSON's
  `trunk_sha256` field (and the saved checkpoint metadata field
  `online_trunk_sha256`) was copied from `model.online_trunk_sha256`, which
  `build_round18_model` set from the initial random weights at build time and
  the trainer never refreshed after training. Aggregate G0 compared that
  field to the live checkpoint state_dict and failed closed on all 60 runs.
- **What was not affected:** saved model `state_dict`s, metrics, per-prompt
  eval rows, recipes, seeds, gates, frozen E14 data, target-teacher hashes
  (target arms recorded the actual dense-CE checkpoint trunk hash correctly),
  and all control-arm behavior. Every run's `saved_model_sha256` matched its
  downloaded checkpoint file.
- **Repair:** `research/results/jepa_applied_round18_trunk_provenance_repair.json`
  records, for all 60 runs, the raw run-JSON SHA-256, the SHA-256 of the
  canonical full checkpoint state_dict, the recomputed online-trunk SHA-256
  from that unmodified state_dict, and the old/new `trunk_sha256`. The repair
  rewrote **only** the `trunk_sha256` field in the combined run JSONs; raw
  copies are preserved in `...\opencode\jepa18_artifacts_raw`. All 60
  checkpoints had stale metadata (60/60), confirming the defect was a metadata
  refresh omission, not checkpoint corruption. Target teacher identity was
  re-verified per seed across shards from checkpoint state (30/30 target runs
  match their `ce_dense` teacher trunk).
- **Generator fix + regression test:** training now refreshes
  `model.online_trunk_sha256 = module_trunk_sha256(model)` after the training
  loop before `round18_info` and checkpoint save; the frozen-code SHA pins
  above are updated to the post-fix files (pre-run SHAs retained in the pins).
  The new regression assertion in
  `test_round18_training_frozen_target_and_checkpoint_roundtrip` proves the
  recorded online hash equals post-training weights, differs from the init
  hash, and survives trained-checkpoint round-trip validation.
- **Outcome unchanged:** corrected aggregate exited `0` with
  `integrity_ok=true` on unchanged artifacts and reports **NO-GO** (see
  `docs/JEPA_APPLIED_ROUND18.md`). No frozen-eval tuning or retraining.
