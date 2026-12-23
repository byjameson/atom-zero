# JEPA Applied Round 2 — Result (2026-12-23)

Status: **NO-GO (honest, frozen eval)**. Branch `research/jepa-applied-round2`
(local-only, no push). Frozen eval manifest SHA
`aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`, canonical
eval SHA `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`.
`src/atomzero` untouched on main; no product integration or capability claim.

## What changed vs Round 1

Same model architectures, same frozen eval, same thresholds; only training data
changed: train-only augmentation (6000 arith + 4000 date from v24 templates,
dev/eval prompt overlap 0), steps 3500 (was 1500 in Round 1). Prereg:
`docs/JEPA_APPLIED_ROUND2_PREREG.md`.

## Aggregate gates (3 seeds, 300 eval examples per family)

| Gate | Result | Evidence |
|---|---|---|
| G0 integrity/leakage | true | `integrity_ok: true`, no problems |
| G1 dense anchor >= .50 per family | **false** | `rolece_dense` exact arith **.4231**, date **.1195** |
| G2 rolejepa_final - rolece_final | true | gaps arith .1972, date .0842; combined gap .1408 >= .10 with each family >= -.02; ceiling rule not triggered |
| G3 rolejepa_final vs tokenlm | true | gaps arith .3824, date .1805; each-family and combined rules pass |
| G4 collapse/extraction | true | effective rank 10.3168, energy .8774, mean cosine .1215, extraction .9991-1.0 |

**Outcome: NO-GO.**

## Model results (exact mean across seeds 0,1,2)

| Model | arith exact | date exact | seconds mean |
|---|---:|---:|---:|
| rolejepa_final | .3944 | .1907 | 699.2 |
| rolece_final | .1972 | .1065 | 627.5 |
| rolece_dense | .4231 | .1195 | 823.8 |
| tokenlm | .0120 | .0102 | 139.9 |

Round 1 comparison: dense .1240/.0167, rolejepa_final .0935/.0176, rolece_final
.0213/.0250, tokenlm .0046/.0129. Train-only augmentation substantially raised
all role-based models (dense arith +.299, date +.103; rolejepa arith +.301,
date +.173) and the rolejepa-vs-rolece/tokenlm separation replicated, but the
pre-registered dense anchor threshold (>= .50 per family) was not met on either
family, so the outcome stays NO-GO. Frozen eval was not tuned; Round 1/2 eval
examples were not used for training.

## Artifacts

- Summary: `research/results/jepa_applied_round2_summary.json`
- Per-run JSONs, models, teacher latents and `train.log`:
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round2_artifacts`
- Prereg/generator/aggregate: `docs/JEPA_APPLIED_ROUND2_PREREG.md`,
  `research/jepa_applied_round2_skill_fallback.py`,
  `research/jepa_applied_round2_aggregate.py`
- Script SHA `7227ea18...`, aggregate SHA `c0f8f257...`, manifest file SHA
  `91e37483...`, canonical eval SHA `6ad45550...` (frozen before 12 runs).

## Next (Round 3 ideas, to be pre-registered before any run)

- G1 is the only failing gate; need dense anchor >= .50 both families without
  touching frozen eval. Candidate: broader train-only coverage of date
  templates/arith operand ranges and/or longer steps, plus train/dev
  overfitting diagnosis on Round 2 checkpoints before another run.
- Any product integration stays blocked until a pre-registered applied gate
  PASSes.
