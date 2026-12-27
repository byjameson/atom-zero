# Pre-registration: JEPA Round16 - multi-family arith+date dense-teacher latent JEPA

Frozen 2026-12-22, before any trained Round16 model is evaluated on the frozen
eval split, on branch `research/jepa-round16` (from Round15 PASS `2ce1d204` in
the separate temp worktree `jepa_round16_wt`). Local-only; no push.

## Round14/15 PASS context

Round14 (`research/jepa-round14`, docs/JEPA_ROUND14.md) and Round15
(`research/jepa-round15`, docs/JEPA_ROUND15.md) passed all pre-registered
gates on real-token generated arith (dense teacher latent JEPA):

| Round | rolejepa_final | rolece_final | rolece_dense | tokenlm | G2 gap |
| --- | --- | --- | --- | --- | --- |
| 14 (seed 1414 / split 14) | .6339 | .4017 | .8187 | .0478 | +.2322 |
| 15 (seed 1515 / split 15) | .6108 | .3689 | .7904 | -- | +.2419 |

Round16 tests whether the same dense-teacher latent JEPA effect generalizes
across **two generated families, arith + date**, trained mixed, on truly fresh
data and fresh seeds. No skills_v24 data/mix/holdout file is opened; no frozen
eval runs were made during preparation (pilot was train/dev only).

## Frozen source / split / seeds / SHAs

- Generator script `research/skill_acquisition_v24.py` SHA-256
  `388b64bf0a2b7c07e05a087466c39509eb5d0c85954c6e7f3d50de6d82d8f462`.
- Fresh `GEN_SEED = 1616`, 6000 unique rows per family, 12000 total:
  - **arith**: `arith_train` templates `a1`-`a8`, first-step multiplication
    operands <= 9, one fresh RNG(1616); canonical generated-source SHA-256
    `164e641975b11749d3a035def78e2ffa55fcb3785b28ee2836e02000cc58b6fe`.
  - **date**: `date_prompt` templates `d1`-`d4`, `holdout=False`, fresh
    RNG(1616) for same-month stream and RNG(1617) for cross-month stream,
    combined with RNG(1618) shuffle; canonical generated-source SHA-256
    `c9bedcc003aa06b0ab9473a0d7ad78d1dd5fe053e992b8f111fd33a55c774d4a`.
    See "Pilot calibration / data adjustment" below for the date pool and
    4800 same-month + 1200 cross-month mixture.
- Tokenizer `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
- Deterministic stratified split per family/template:
  `SPLIT_VERSION = skills_v24_generated_multifamily_stratified_v4`,
  `SPLIT_SEED = 16`, 70/15/15 -> **4200 train / 900 dev / 900 eval per family**
  (total 8400 / 1800 / 1800; 12000 source rows). Strata: arith
  `template|steps` (8 strata), date `template` (4 strata). Normalized prompt
  overlap 0, id overlap 0, jaccard 0.0, all strata coverage matched.
- Frozen manifest `research/jepa_round16_eval_manifest.json` (round 16,
  SHA-256 `de8181b2816568a6ea5def4ba868b2f5d05a0b16a83a274794ff5c1b1e525fe8`),
  canonical eval tensor SHA-256 over both families
  `13e3d71fb2468935bf998b7b57fdba821e741dce93058f1acd2d0b70bfe592e4`
  (differs from Round14 `70f08356...` and Round15 `613eb1f8...`).
- Frozen state script `research/jepa_round16_state_latent.py` SHA-256
  `a6a0849fd74a861c491bf5dbd8ddd7c4fd664cfc4f6fb9b5e3d88f4b1399a343`;
  aggregate `research/jepa_round16_aggregate.py` SHA-256
  `6d23a88568cb116b5679f644b3978e0f98665c1793eecc25d47930a8acaa02ac`.

## Tokenizer length check (both families, all splits)

Computed on the frozen generated data with `data/chat_en_bpe8k.json`
(vocab 8193 with `<mask>` id 8192):
- arith: max prompt 40, max masked step 7, max final answer 2 tokens
  (+EOS = 3), max token-LM stream 60.
- date: max prompt 33, max masked step 18, max final answer 8 tokens
  (+EOS = 9), max token-LM stream 63.

Defaults `max_seq = 128` and `max_answer_tokens = 12` fit both families with
margin, so **no tokenizer-driven change** was needed; both are applied
identically to all 4 models.

## Pilot calibration / data adjustment (dev only; never frozen eval)

All calibration and pilot evaluations used only the train-derived **dev**
split (seed 0, full 900+900 dev rows unless noted). No frozen eval rows were
evaluated. The default Round14/15 budget (`steps=1000`) and natural date data
were tested first and failed learnability:

| Probe (dev only, seed 0) | arith exact | date exact | notes |
| --- | --- | --- | --- |
| natural date, 36-date pool, steps=1000 | .4700 | .0233 | dense anchor; arith < .50, date collapsed |
| natural date, steps=3000 | .8844 | .1989 | date still too hard |
| natural date, steps=6000 | .8856 | .3478 | date still < .50 |
| natural date, 24-date pool, steps=3000 | .8778 | .2022 | pool size not the blocker |
| natural date, 75% date batches, steps=3000 | .7144 | .2367 | not enough |
| natural date, dim128/4-layer/ff384, steps=3000 | .9056 | .1033 | larger model worse at same budget |
| natural date, lr=4e-3, steps=3000 | .8922 | .1156 | higher lr worse |
| short offsets (days<=30, weeks<=4), 8 years, steps=1000 | .4678 | .0400 | still hard; strata coverage failed |
| same-month only, 19 years, steps=1000 | .1478* | .8811 | date very learnable; *arith hurt by 75% date batches; also ceiling risk at longer training |
| mix 50% same-month / 50% cross-month, steps=3000 | .8556 | .3189 | too hard; pre-template-strata coverage failed |
| **frozen calibration: mix 80/20, steps=3000** | **.8578** | **.7833** | coverage matched; dense extraction 1.000/.9956 |

Root causes found before freeze: (1) raw `TRAIN_DATES` (12 dates) x `d1`-`d4`
has at most 3240 unique date prompts, below the required 6000 unique rows;
(2) with the Round14/15 budget and natural full-range date offsets, the dense
anchor clearly cannot learn date (month/year-carry arithmetic), while
same-month-only date is learnable but risks the `rolece_final` ceiling at
longer training; (3) `steps=1000` also left mixed-family arith at ~.47.

Frozen date calibration (recorded in the manifest generator metadata):
- Date pool = `TRAIN_DATES` month-days in 19 non-leap, non-holdout years
  `(2003, 2005, 2006, 2007, 2009, 2010, 2011, 2013, 2014, 2015, 2017, 2018,
  2019, 2021, 2022, 2023, 2025, 2026, 2027)` = **228 base dates**, disjoint
  from `HOLDOUT_DATES` (2029); rows still generated by pinned
  `date_prompt(..., holdout=False)`.
- Deterministic mixture: **4800 same-month** (result month == base month) +
  **1200 cross-month** unique date rows, shuffled and assigned ids; total 6000
  unique date prompts. Frozen template counts: train d1/d2/d3/d4 =
  1740/1533/490/437, eval = 373/328/105/94.
- Date stratum key is `template` (per family/template stratification), giving
  4 date strata and 8 arith strata; all strata covered in every split.
- Frozen hyperparameter change from Round14/15: **`steps = 3000`** (from
  1000) for all 4 models; all other model defaults unchanged. Batch family
  mix remains balanced (`date_sample_fraction = 0.5`, i.e. 32 arith + 32 date
  per batch of 64), `train_sampling = all_families`.

### Frozen train/dev pilot numbers (seed 0, dev only, never eval)

| model (seed 0) | arith exact | date exact | arith extraction | date extraction | collapse |
| --- | --- | --- | --- | --- | --- |
| rolece_dense | .8578 | .7833 | 1.0000 | .9956 | eff_rank 17.96, energy .8410 |
| rolejepa_final | .8856 | .8222 | .9978 | .9922 | eff_rank 18.86, energy .8949, mean_cos .1044 |
| rolece_final | .6600 | .7433 | 1.0000 | .9900 | -- |

Pilot dev gaps: rolejepa_final - rolece_final = **+.2256 arith**, **+.0789
date**, combined **+.1523** (combined rule would pass; each-family rule passes
arith, date below .10). Pilot teacher-latent provenance matched exactly:
`rolece_dense` saved latents SHA-256 == `rolejepa_final` loaded latents SHA-256
`4b706417f32f7f21ca2c76b38aafb81417e794ee69e6d635888835d72b2e95ab`.
Pilot artifacts (dev-only, `diagnostic: true`, `frozen_eval: false`):
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_round16_artifacts\pilot_round16_*.json`
and `pilot_teacher_latents_r16_s0.pt`; tokenlm was not piloted (final runs
only). These pilot numbers are calibration evidence, not gate results.

## Models / frozen hyperparameters

Common (all 4 models, seeds 0,1,2): steps=3000, batch=64, dim=96, heads=4,
layers=2, ff=256, hidden=256, dec_hidden=256, max_seq=128,
max_answer_tokens=12, lr=2e-3, warmup=100, min_lr_ratio=.05,
weight_decay=.01, grad_clip=1.0, ema_decay=.99, sigreg_weight=.1,
jepa_weight=2.0, jepa_target=teacher, tie_embeddings=true,
train_sampling=all_families, date_sample_fraction=0.5, eval_batch=64, one
local RTX 3050 job at a time.

1. `rolece_dense`: dense per-step result-token CE anchor (arith 2 steps, date
   1 step). After training (train split only) saves per-step rollout hidden
   states for every train example to temp `teacher_latents_r16_s{seed}.pt`;
   run JSON records `saved_train_latents_sha256`.
2. `rolejepa_final`: final-answer token CE only + predictor MLP
   `jepa_predictor(h_t)` MSE to the same-seed frozen dense-teacher per-step
   hidden states (all valid steps, detached) + 0.1 SIGReg; loads the matching
   teacher latents file; run JSON records `teacher_latents_sha256`.
3. `rolece_final`: identical architecture; final-answer CE only (no JEPA).
4. `tokenlm`: matched causal token transformer; final-answer CE only.

Teacher-latent save/load provenance requirement: teacher latents are computed
only from `train_examples` (never eval/dev); the aggregate verifies for each
seed that non-empty `saved_train_latents_sha256` (`rolece_dense`) equals
`teacher_latents_sha256` (`rolejepa_final`). The aggregate also verifies the
frozen manifest SHAs, input source SHAs, eval SHA, config, counts and
per-family rows.

## Gates / decision (mirroring Round14/15)

Primary metric: strict final-answer exact match on the frozen **900-row
eval split per family** (1800 total), mean over seeds 0,1,2. All gate
thresholds apply per family unless the combined rule is stated.

- G1 dense anchor learns: `rolece_dense` exact >= .50 per family and
  extraction >= .95 per family.
- G2 JEPA-specific gain: `rolejepa_final - rolece_final` exact >= .10 per
  family, **or** combined rule: combined mean gap >= .10 and each family gap
  >= -.02. Ceiling rule per family: if `rolece_final` family mean >= .90 that
  family's G2 is uninformative -> NO-GO/INCONCLUSIVE; no eval tuning.
- G3 vs token LM: `rolejepa_final - tokenlm` exact >= .10 per family, or
  combined rule: combined gap >= .10 and each family gap >= 0.
- G4 health: `rolejepa_final` collapse effective_rank >= 3.0,
  energy_fraction >= .05, extraction >= .95 per family.

PASS all; PARTIAL G1+G2; else NO-GO. Results committed regardless; no product
integration or capability claim without separate applied/release gate. No
skills_v24 data/mix/holdout files are opened and no eval tuning is allowed.

## Frozen run order / commands

Run from worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_round16_wt`
(branch `research/jepa-round16`), one GPU job at a time, artifacts in
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_round16_artifacts`:

1. rolece_dense seeds 0,1,2 with `--save-train-latents
   <art>/teacher_latents_r16_s{s}.pt --out <art>/run_rolece_dense_s{s}.json`
   (must finish before rolejepa_final same seed).
2. rolejepa_final seeds 0,1,2 with `--jepa-target teacher --jepa-weight 2.0
   --teacher-latents <art>/teacher_latents_r16_s{s}.pt --out
   <art>/run_rolejepa_final_s{s}.json`.
3. rolece_final seeds 0,1,2 with `--out <art>/run_rolece_final_s{s}.json`.
4. tokenlm seeds 0,1,2 with `--out <art>/run_tokenlm_s{s}.json`.

Common args: `--steps 3000 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256
--hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3
--warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0
--ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher
--data-dir data --eval-manifest research/jepa_round16_eval_manifest.json
--device cuda --log-every 500`.

Example rolece_dense command (seed 0):
`python research/jepa_round16_state_latent.py --model rolece_dense --seed 0
--steps 3000 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256
--dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3
--warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0
--ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher
--data-dir data --eval-manifest research/jepa_round16_eval_manifest.json
--device cuda --log-every 500 --save-train-latents
<art>/teacher_latents_r16_s0.pt --out <art>/run_rolece_dense_s0.json`.

Aggregate: `python research/jepa_round16_aggregate.py --artifacts <art> --out
research/results/jepa_round16_summary.json`.
