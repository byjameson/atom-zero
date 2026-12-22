# Pre-registration: JEPA Round14 - dense-teacher latent JEPA on real-token arith

Frozen 2026-12-22, before any trained Round14 model is evaluated on the frozen
eval split, on branch `research/jepa-round14` (from Round13 NO-GO `5b619ef9` in
the separate temp worktree).

Round13 was NO-GO: rolejepa_final with EMA text-encoder latent target reached
.4215 vs rolece_final .3804 (gap +.0411 < .10) while dense anchor .8122.
Round14 keeps the real BPE-token arith task but tests JEPA-style latent targets
from a dense-CE teacher (`rolece_dense`) trained on the same train split:
teacher per-step hidden states are frozen latent targets for rolejepa_final's
predictor MLP; no dense token CE is given to rolejepa_final (final-answer CE
only + predictor latent MSE + SIGReg).

## Frozen source / split

- Deterministic generated arith source from pinned `research/skill_acquisition_v24.py`
  `arith_train` (script SHA-256
  `388b64bf0a2b7c07e05a087466c39509eb5d0c85954c6e7f3d50de6d82d8f462`),
  seed **1414**, 12000 unique rows, templates a1-a8, both first-step
  multiplication operands <= 9; canonical generated-source SHA-256
  `dfe2dd84116b546d3036d5fa95f7598e0832c8e09f80d24621f9e7a549645532`.
  No skills_v24 data/mix/holdout file is opened.
- Tokenizer `data/chat_en_bpe8k.json` SHA
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
- Fresh deterministic stratified split: `SPLIT_VERSION =
  skills_v24_arith_generated_stratified_v2`, seed 14, 70/15/15 ->
  8400 train / 1800 dev / 1800 eval; normalized prompt/id overlap 0, all strata
  covered. Frozen manifest `research/jepa_round14_eval_manifest.json`, canonical
  eval tensor SHA-256
  `70f08356ba58e4a35bc302209d7423a751d3a24f3579cd54297670cb6a35d252`.

## Pilot evidence (train-derived dev only, before freeze)

Same seed-0 config, 1000 steps, dev600 (no frozen eval):
- rolece_dense `.8267`, rolece_final `.3817`.
- State-code latent target (frozen random embedding per integer result):
  w1 `.4617` (+.0800), w0.2 `.3733`, w2 `.3800` (below .10).
- Tied token-embedding mean target: `.4117` (below .10).
- Teacher predictor w1 `.4783` (+.0966); teacher w2 **`.5900` (+.2083)**;
  teacher direct (no predictor) w1 `.4467`; pilot teacher w2 collapse
  effective_rank 3.47, energy .6211, extraction 1.0.
- Frozen choice: `jepa_target=teacher`, `jepa_weight=2.0`, predictor MLP;
  G1 floor .50; G4 rank floor 3.0 (pilot-calibrated non-collapse floor).

## Models / frozen hyperparameters

Common: steps=1000, batch=64, dim=96, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3, warmup=100,
min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0, ema_decay=.99,
sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher, tie_embeddings=true,
train_sampling=all_arith, eval_batch=64, seeds 0,1,2, one local RTX 3050 job
at a time.

1. `rolece_dense`: dense per-step result-token CE (learnability anchor and
   teacher). After training (train split only) saves per-step rollout hidden
   states for every train example to temp `teacher_latents_r14_s{seed}.pt`;
   run JSON records `saved_train_latents_sha256`.
2. `rolejepa_final`: final-answer token CE only + predictor MLP
   `jepa_predictor(h_t)` MSE to the same-seed frozen dense-teacher per-step
   hidden states (all valid steps, detached) + 0.1 SIGReg; loads the matching
   teacher latents file; run JSON records `teacher_latents_sha256`.
3. `rolece_final`: identical architecture; final-answer CE only (no JEPA).
4. `tokenlm`: matched causal token transformer; final-answer CE only.

Teacher latents are computed only from `train_examples` (never eval/dev); the
aggregate verifies for each seed that non-empty `saved_train_latents_sha256`
(rolece_dense) equals `teacher_latents_sha256` (rolejepa_final).

## Gates / decision

Primary metric: strict final-answer exact match on frozen 1800-row eval split,
mean over seeds 0,1,2.

- G1 dense anchor learns: rolece_dense exact >= .50 and extraction >= .95.
- G2 JEPA-specific gain: rolejepa_final - rolece_final exact >= .10; ceiling
  rule if rolece_final >= .90 -> NO-GO/INCONCLUSIVE; no eval tuning.
- G3 vs token LM: rolejepa_final >= tokenlm + .10.
- G4 health: rolejepa_final collapse effective_rank >= 3.0, energy_fraction >=
  .05, extraction >= .95.

PASS all; PARTIAL G1+G2; else NO-GO. Results committed regardless; no product
integration or capability claim without separate applied/release gate.

## Frozen run order / commands

Run from worktree `jepa_round13_wt` (branch `research/jepa-round14`), one GPU
job at a time, artifacts in temp `jepa_round13_artifacts/`:

1. rolece_dense seeds 0,1,2 with `--save-train-latents
   <art>/teacher_latents_r14_s{s}.pt --out <art>/run_rolece_dense_s{s}.json`
   (must finish before rolejepa_final same seed).
2. rolejepa_final seeds 0,1,2 with `--jepa-target teacher --jepa-weight 2.0
   --teacher-latents <art>/teacher_latents_r14_s{s}.pt`.
3. rolece_final seeds 0,1,2.
4. tokenlm seeds 0,1,2.

Common args: `--steps 1000 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256
--hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3
--warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0
--ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher
--data-dir data --eval-manifest research/jepa_round14_eval_manifest.json
--device cuda --log-every 500`.

Aggregate: `python research/jepa_round14_aggregate.py --artifacts <art> --out
research/results/jepa_round14_summary.json`.
