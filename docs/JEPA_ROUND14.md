# JEPA Round14 result: real-token dense-teacher latent JEPA (PASS)

Branch `research/jepa-round14` (from Round13 NO-GO `5b619ef9`), frozen
prereg/code/manifest `7f7a3922`. All 12 pre-registered runs completed on the
local RTX 3050 one at a time; every run verified the frozen manifest SHA and
canonical eval SHA
`70f08356ba58e4a35bc302209d7423a751d3a24f3579cd54297670cb6a35d252`. Summary:
`research/results/jepa_round14_summary.json`.

## Outcome

**PASS** - G1, G2, G3 and G4 all true. `rolejepa_final` with predictor MLP MSE
to frozen per-step `rolece_dense` teacher hidden states plus 0.1 SIGReg and
final-answer CE only reached mean exact **.6339** vs `rolece_final` **.4017**
(JEPA-specific gap **+.2322** >= .10) and vs `tokenlm` **.0478** (+.5861 >=
.10), while the dense teacher anchor `rolece_dense` reached **.8187**. This is
the first pre-registered real-token JEPA-specific PASS in the research branch.
It is still a small research model (1.34M trainable params) on a generated
arith-only task; no product integration, release gate, or capability claim
follows without a separate applied gate.

Task: deterministic arith-only generated source from pinned
`research/skill_acquisition_v24.py` arith_train, fresh seed 1414, 12000
unique rows, templates a1-a8, both multiplication operands <=9; canonical
generated-source SHA
`dfe2dd84116b546d3036d5fa95f7598e0832c8e09f80d24621f9e7a549645532`; no
skills_v24 data/mix/holdout file opened. Deterministic stratified 70/15/15
split (8400 train / 1800 dev / 1800 eval), split v2 seed 14, normalized
prompt/id overlap 0, all strata covered. Frozen config: steps=1000, batch=64,
dim=96, heads=4, layers=2, ff=256, hidden=256, dec_hidden=256, max_seq=128,
max_answer_tokens=12, lr=2e-3, 100-step warmup + cosine to 0.05*base,
weight_decay=.01, grad_clip=1, ema_decay=.99, sigreg_weight=.1, jepa_weight=2.0,
jepa_target=teacher, tie_embeddings=true, seeds 0,1,2.

| model (3 seeds mean) | params total/trainable | sec/run | exact | extraction |
|---|---:|---:|---:|---:|
| rolejepa_final | 1,340,256 / 1,340,256 | 163.9 | .6339 | 1.000 |
| rolece_final | 1,290,752 / 1,290,752 | 141.8 | .4017 | 1.000 |
| rolece_dense | 1,290,752 / 1,290,752 | 142.6 | .8187 | 1.000 |
| tokenlm | 973,280 / 973,280 | 41.7 | .0478 | .9998 |

Per-seed exact: rolejepa_final [.5439, .7633, .5944]; rolece_final [.3822,
.4378, .3850]; rolece_dense [.7661, .8789, .8111]; tokenlm [.0478, .0628,
.0328]. Collapse at eval: rolejepa_final effective_rank 3.6400,
energy_fraction .5882, mean_cosine .4108; rolece_final 3.5251 / .6197 / .3790;
rolece_dense 5.6087 / .5692 / .4292.

Teacher-latent provenance: `rolece_dense` runs saved per-step rollout hidden
states for all train examples only (`teacher_latents_r14_s{0,1,2}.pt`) and
recorded `saved_train_latents_sha256`; each `rolejepa_final` run loaded the
same-seed file and recorded the identical `teacher_latents_sha256` (aggregate
verified equality per seed). Frozen-choice calibration came from train-derived
dev pilot only (teacher w2 .5900 vs rolece_final .3817, gap +.2083; pilot rank
3.47, energy .6211).

## Gate evaluation

- **G1** TRUE: rolece_dense exact .8187 >= .50, extraction 1.0 >= .95.
- **G2** TRUE: rolejepa_final - rolece_final = +.2322 >= .10; ceiling not
  triggered (.4017 < .90).
- **G3** TRUE: rolejepa_final - tokenlm = +.5861 >= .10.
- **G4** TRUE: collapse effective_rank 3.6400 >= 3.0 (pilot-calibrated
  non-collapse floor), energy_fraction .5882 >= .05, extraction 1.0 >= .95.

## Reading and next step

Dense per-step teacher hidden states are a much stronger JEPA latent target
than the prior EMA text/encoder and state-code targets on this real-token
arith executor: with no dense token CE, rolejepa_final learned substantially
more than final-CE only and stayed healthy (rank 3.64, energy .5882). The gap
remains far from the dense teacher (.6339 vs .8187), so next research should
test generalization to additional generated task families (for example
date/template composition or multi-step arithmetic) under a fresh pre-registered
split and eval SHA, and keep product integration behind a separate applied
gate. Aggregation path metadata was corrected (`research/jepa_round14_eval_manifest.json`
and Round14 prereg label) before aggregation; no eval data or hyperparameters
were changed.
