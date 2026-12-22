# JEPA Round15 result: fresh-seed replication of dense-teacher latent JEPA (PASS)

Branch `research/jepa-round15` (from Round14 PASS `17b0ee6d`), frozen
prereg/code/manifest `ebdb800b`. All 12 pre-registered runs completed on the
local RTX 3050 one at a time; every run verified the frozen manifest SHA and
canonical eval SHA
`613eb1f8f48302e740ebe390a01e58ee540589eb899f73a116665bb9c1a1a7b7`. Summary:
`research/results/jepa_round15_summary.json`.

## Outcome

**PASS** - G1, G2, G3 and G4 all true on a truly fresh generated seed/split.
`rolejepa_final` with predictor MLP MSE to frozen per-step `rolece_dense` teacher
hidden states plus 0.1 SIGReg and final-answer CE only reached mean exact
**.6108** vs `rolece_final` **.3689** (JEPA-specific gap **+.2419** >= .10) and
vs `tokenlm` **.0459** (+.5649 >= .10), while the dense teacher anchor
`rolece_dense` reached **.7904**. This replicates Round14's PASS (+.2322 gap on
seed 1414) on an independent generated source and eval split. Research-only:
small model on a generated arith-only task; no product integration, release
gate, or capability claim follows without a separate applied gate.

Task: deterministic arith-only generated source from pinned
`research/skill_acquisition_v24.py` arith_train, fresh seed 1515, 12000 unique
rows, templates a1-a8, both multiplication operands <=9; canonical
generated-source SHA
`df15e3e12e5f8bdff45e0b5aeb7e1f820df96b3b249d01074b0c85d324602f02`; no
skills_v24 data/mix/holdout file opened. Deterministic stratified 70/15/15
split (8400 train / 1800 dev / 1800 eval), split v3 seed 15, normalized
prompt/id overlap 0, all strata covered. Frozen config identical to Round14:
steps=1000, batch=64, dim=96, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3, 100-step warmup +
cosine to 0.05*base, weight_decay=.01, grad_clip=1, ema_decay=.99,
sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher, tie_embeddings=true,
seeds 0,1,2.

| model (3 seeds mean) | params total/trainable | sec/run | exact | extraction |
|---|---:|---:|---:|---:|
| rolejepa_final | 1,340,256 / 1,340,256 | 163.6 | .6108 | 1.000 |
| rolece_final | 1,290,752 / 1,290,752 | 168.0 | .3689 | 1.000 |
| rolece_dense | 1,290,752 / 1,290,752 | 139.1 | .7904 | .9998 |
| tokenlm | 973,280 / 973,280 | 41.3 | .0459 | .9996 |

Per-seed exact: rolejepa_final [.4406, .7811, .6106]; rolece_final [.3144,
.3717, .4206]; rolece_dense [.7456, .8567, .7689]; tokenlm [.0578, .0467,
.0333]. Collapse at eval: rolejepa_final effective_rank 3.6607,
energy_fraction .5897, mean_cosine .4095; rolece_final 3.4653 / .6481 / .3505;
rolece_dense 5.5165 / .5815 / .4168.

Teacher-latent provenance: `rolece_dense` runs saved per-step rollout hidden
states for all train examples only (`teacher_latents_r15_s{0,1,2}.pt`) and
recorded `saved_train_latents_sha256`; each `rolejepa_final` run loaded the
same-seed file and recorded the identical `teacher_latents_sha256` (aggregate
verified equality per seed).

## Gate evaluation

- **G1** TRUE: rolece_dense exact .7904 >= .50, extraction .9998 >= .95.
- **G2** TRUE: rolejepa_final - rolece_final = +.2419 >= .10; ceiling not
  triggered (.3689 < .90).
- **G3** TRUE: rolejepa_final - tokenlm = +.5649 >= .10.
- **G4** TRUE: collapse effective_rank 3.6607 >= 3.0, energy_fraction .5897 >=
  .05, extraction 1.0 >= .95.

## Reading and next step

The dense-teacher latent JEPA effect is stable across two independent fresh
sources/splits: Round14 +.2322 (jepa .6339, dense .8187) and Round15 +.2419
(jepa .6108, dense .7904), with healthy collapse metrics and full extraction.
The model still trails the dense teacher by ~.18, so next research should test
generalization to an additional generated family (for example the generated
date offset task with disjoint templates/dates) under a fresh pre-registered
split/eval SHA, or test teacher-latent weighting/architecture improvements. No
product integration without a separate applied gate.
