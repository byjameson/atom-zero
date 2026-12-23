# JEPA Applied Round 3 - non-gating train/dev diagnosis (2026-12-23)

Purpose: diagnose the Round3 NO-GO (G1 dense anchor date .3408 < .50) on
train/dev/augmented-train samples only, **without loading or scoring the frozen
eval** (diagnostic flag true, frozen_eval false). Script (temp, not committed):
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_round4_diag.py`; output:
`...\opencode\jepa_round4_diag.json`; checkpoints from
`...\opencode\jepa_applied_round3_artifacts`. Non-gating; no eval tuning.

## Results (exact rates; dev 360/family, train_fit/aug_fit 120/family)

| checkpoint | dev arith | dev date | train_fit arith | train_fit date | aug_fit arith | aug_fit date |
|---|---:|---:|---:|---:|---:|---:|
| rolece_dense s0 | .6722 | .2972 | .8917 | .3417 | .8000 | .4250 |
| rolece_dense s1 | .6694 | .4000 | .8417 | .4583 | .8000 | .5583 |
| rolece_dense s2 | .6250 | .3278 | .7917 | .4583 | .7333 | .4333 |
| rolejepa_final s0 | .6917 | .5139 | .8333 | .4917 | .7917 | .4917 |
| rolejepa_final s1 | .6833 | .4611 | .7917 | .5500 | .7417 | .6000 |
| rolejepa_final s2 | .6833 | .4083 | .8250 | .4667 | .7167 | .4750 |
| rolece_final s0 | .4472 | .3639 | .4667 | .4167 | .5000 | .5083 |
| rolece_final s1 | .4333 | .5139 | .5583 | .5667 | .4500 | .5583 |
| rolece_final s2 | .4472 | .4056 | .5083 | .4667 | .5167 | .4667 |

Dense date error buckets (dev 360): s0 same_month_wrong_day 243, exact 107,
same_year_wrong_month 10; s1 207/144/9; s2 231/118/11. Day-precision errors
(same month, wrong day) are 57-68% of all dev date rows in every seed.

Dense dev date by template: s0 d1 .3400, d2 .2105, d3 .4483, d4 .3793; s1
.4133/.3355/.5517/.5172; s2 .3467/.2829/.2414/.5517. Dense dev date by
operation: s0 days-after .340/days-before .211/weeks-add .448/weeks-sub .379;
s1 .413/.336/.552/.517; s2 .347/.283/.241/.552.

## Findings for Round 4 planning (before any prereg freeze)

- Dense is still **underfitting train and augmented-train data**, not merely
  failing to generalize: aug_fit arith .733-.800, aug_fit date .425-.558;
  train_fit date .342-.458. Steps=8000 with 23,360 rows (batch 64) did not
  saturate even sampled training rows, while dev rates roughly track eval
  rates. Capacity / optimization budget (width/depth or steps/schedule) is the
  primary lever; more train-only rows alone is unlikely to fix G1.
- Date errors are mostly one-off day arithmetic errors (`same_month_wrong_day`)
  across d1/d2/d3; d2 is weakest in two seeds. The model is not off by months or
  formatting; extraction is 1.0.
- rolejepa_final and rolece_final both have higher train_fit date than dense in
  several seeds, so role/JEPA wiring affects date learning; but G1 requires the
  dense anchor to pass >= .50 both families before G2/G3 can matter.
- Any Round4 change must be frozen in a new prereg before final runs, keep the
  same frozen eval manifest/canonical SHA (`aa30e93...` / `1d54792e...`) and
  train-only augmentation discipline; dev-only pilot diagnostics are allowed
  for choosing a capacity/steps config, frozen eval scores are not used for
  tuning.
- Candidate Round4 direction (not frozen yet): one capacity/optimization
  revision shared by all four models (e.g. wider/deeper backbone and/or longer
  steps with the same frozen data/manifest), then 12 runs x 3 seeds on the same
  frozen eval and identical G0-G4 gates.
- No product integration or capability claim: Round3 remains NO-GO on frozen
  eval; `src/atomzero` untouched.
