# Pre-registration: JEPA Round15 - fresh-seed replication of dense-teacher latent JEPA

Frozen 2026-12-22, before any trained Round15 model is evaluated on the frozen
eval split, on branch `research/jepa-round15` (from Round14 PASS `17b0ee6d` in
the separate temp worktree `jepa_round15_wt`).

## Round14 PASS context

Round14 (`research/jepa-round14`, docs/JEPA_ROUND14.md) passed all
pre-registered gates on real-token generated arith (seed 1414, split v2 seed
14, canonical eval SHA
`70f08356ba58e4a35bc302209d7423a751d3a24f3579cd54297670cb6a35d252`):
- `rolejepa_final` exact **.6339** vs `rolece_final` **.4017** (G2 gap
  **+.2322** >= .10) and vs `tokenlm` **.0478** (G3 gap **+.5861** >= .10).
- `rolece_dense` anchor exact **.8187** >= .50, extraction **1.000** >= .95
  (G1).
- Collapse effective_rank **3.6400** >= 3.0, energy_fraction **.5882** >= .05,
  extraction **1.000** >= .95 (G4).
- Teacher-latent provenance SHA equality held per seed (`rolece_dense`
  saved latents == `rolejepa_final` loaded latents).

Round15 is a **pure fresh-seed/split replication** of Round14: the same
architecture, hyperparameters, teacher-latent objective, seeds (0,1,2) and
gate thresholds/criteria, evaluated on a truly fresh generated source and a
fresh stratified split. No new architecture or hyperparameter changes are
introduced; this tests seed/data robustness of the Round14 PASS.

## Frozen source / split / seeds / SHAs

- Deterministic generated arith source from pinned `research/skill_acquisition_v24.py`
  `arith_train` (generator script SHA-256
  `388b64bf0a2b7c07e05a087466c39509eb5d0c85954c6e7f3d50de6d82d8f462`),
  fresh seed **1515**, 12000 unique rows, templates a1-a8, both first-step
  multiplication operands <= 9; canonical generated-source SHA-256
  `df15e3e12e5f8bdff45e0b5aeb7e1f820df96b3b249d01074b0c85d324602f02`
  (differs from Round14's
  `dfe2dd84116b546d3036d5fa95f7598e0832c8e09f80d24621f9e7a549645532`).
  No `skills_v24` data/mix/holdout file is opened.
- Tokenizer `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
- Fresh deterministic stratified split: `SPLIT_VERSION =
  skills_v24_arith_generated_stratified_v3`, seed **15**, 70/15/15 ->
  **8400 train / 1800 dev / 1800 eval** (12000 source rows); normalized
  prompt overlap 0, id overlap 0, jaccard 0.0, all strata coverage matched.
- Frozen manifest `research/jepa_round15_eval_manifest.json` (round 15, SHA-256
  `71f524c6d2bb49c6154068086688dc719d94fd9414871b5704f9e55a8a3f399f`),
  canonical eval tensor SHA-256
  `613eb1f8f48302e740ebe390a01e58ee540589eb899f73a116665bb9c1a1a7b7`
  (differs from Round14's
  `70f08356ba58e4a35bc302209d7423a751d3a24f3579cd54297670cb6a35d252`).
- Frozen state script `research/jepa_round15_state_latent.py` SHA-256
  `e47dc8e626efc924c638a722bde6f68ce41837721a65362e38abdd160efa7226`.

## Models / frozen hyperparameters (identical to Round14)

Common: steps=1000, batch=64, dim=96, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3, warmup=100,
min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0, ema_decay=.99,
sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher, tie_embeddings=true,
train_sampling=all_arith, eval_batch=64, seeds 0,1,2, one local RTX 3050 job
at a time.

1. `rolece_dense`: dense per-step result-token CE (learnability anchor and
   teacher). After training (train split only) saves per-step rollout hidden
   states for every train example to temp `teacher_latents_r15_s{seed}.pt`;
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
`teacher_latents_sha256` (`rolejepa_final`).

## Gates / decision (identical to Round14)

Primary metric: strict final-answer exact match on frozen 1800-row eval split,
mean over seeds 0,1,2.

- G1 dense anchor learns: rolece_dense exact >= .50 and extraction >= .95.
- G2 JEPA-specific gain: rolejepa_final - rolece_final exact >= .10; ceiling
  rule if rolece_final >= .90 -> NO-GO/INCONCLUSIVE; no eval tuning.
- G3 vs token LM: rolejepa_final >= tokenlm + .10.
- G4 health: rolejepa_final collapse effective_rank >= 3.0, energy_fraction >=
  .05, extraction >= .95.

PASS all; PARTIAL G1+G2; else NO-GO. Results committed regardless; no product
integration or capability claim without separate applied/release gate. No
skills_v24 data/mix/holdout files are opened and no eval tuning is allowed.

## Frozen run order / commands

Run from worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_round15_wt`
(branch `research/jepa-round15`), one GPU job at a time, artifacts in
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_round15_artifacts` (create
it if needed for logs):

1. rolece_dense seeds 0,1,2 with `--save-train-latents
   <art>/teacher_latents_r15_s{s}.pt --out <art>/run_rolece_dense_s{s}.json`
   (must finish before rolejepa_final same seed).
2. rolejepa_final seeds 0,1,2 with `--jepa-target teacher --jepa-weight 2.0
   --teacher-latents <art>/teacher_latents_r15_s{s}.pt --out
   <art>/run_rolejepa_final_s{s}.json`.
3. rolece_final seeds 0,1,2 with `--out <art>/run_rolece_final_s{s}.json`.
4. tokenlm seeds 0,1,2 with `--out <art>/run_tokenlm_s{s}.json`.

Common args: `--steps 1000 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256
--hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3
--warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0
--ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher
--data-dir data --eval-manifest research/jepa_round15_eval_manifest.json
--device cuda --log-every 500`.

Example rolece_dense command (seed 0):
`python research/jepa_round15_state_latent.py --model rolece_dense --seed 0
--steps 1000 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256
--dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3
--warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0
--ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher
--data-dir data --eval-manifest research/jepa_round15_eval_manifest.json
--device cuda --log-every 500 --save-train-latents
<art>/teacher_latents_r15_s0.pt --out <art>/run_rolece_dense_s0.json`.

Aggregate: `python research/jepa_round15_aggregate.py --artifacts <art> --out
research/results/jepa_round15_summary.json`.
