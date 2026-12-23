# JEPA Applied Round 3 - Result (2026-12-23)

Status: **NO-GO (honest, frozen eval)**. Branch `research/jepa-applied-round3`
(local-only, no push). Frozen eval manifest SHA
`aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`, canonical
eval SHA `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`
(`integrity_ok: true`, `problems: []`). `src/atomzero` untouched on main; no
product integration or capability claim.

## What changed vs Round 2

Same four model variants, same frozen eval, same thresholds; training data and
budget changed: train-only augmentation expanded to 10000 arithmetic + 10000
date examples (balanced, train-derived templates, frozen eval untouched),
steps 8000 (was 3500 in Round 2). Prereg:
`docs/JEPA_APPLIED_ROUND3_PREREG.md`; aug manifest SHA
`f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2` (canonical
`992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`). 12 runs
(4 models x seeds 0,1,2) on the local RTX 3050; wall per model mean 306.7-1534.4 s.

## Aggregate gates (3 seeds, 360 eval examples per family)

| Gate | Result | Evidence |
|---|---|---|
| G0 integrity/leakage | true | `integrity_ok: true`, no problems |
| G1 dense anchor >= .50 per family | **false** | `rolece_dense` exact arith **.6602**, date **.3408** |
| G2 rolejepa_final - rolece_final | true | gaps arith .2398, date -.0139; combined gap .1130 >= .10; each-family rule false, combined rule true; ceiling rule not triggered |
| G3 rolejepa_final vs tokenlm | true | gaps arith .6546, date .3944; each-family and combined rules pass (combined .5245) |
| G4 collapse/extraction | true | effective rank 11.9466, energy .8915, mean cosine .1080, extraction 1.0/1.0 |

**Outcome: NO-GO.** G1 remains the only failing gate: the dense anchor passes
the .50 bar on arithmetic (.6602) but misses it on date (.3408), so the dense
family anchor rule is not satisfied on both families.

## Model results (exact mean across seeds 0,1,2)

| Model | arith exact (seeds) | date exact (seeds) | combined | seconds mean |
|---|---:|---:|---:|---:|
| rolejepa_final | .6870 (.7028/.7000/.6583) | .4333 (.4806/.4500/.3694) | .5602 | 1534.4 |
| rolece_final | .4472 (.4222/.4472/.4722) | .4472 (.4444/.4750/.4222) | .4472 | 1339.6 |
| rolece_dense | .6602 (.6944/.6750/.6111) | .3408 (.2917/.3639/.3667) | .5004 | 1383.9 |
| tokenlm | .0324 (.0417/.0250/.0306) | .0389 (.0500/.0333/.0333) | .0357 | 306.7 |

Round 2 comparison: dense .4231/.1195, rolejepa .3944/.1907, rolece
.1972/.1065, tokenlm .0120/.0102. Round 3 raised every model family and both
families substantially (dense arith +.2371, date +.2213; rolejepa arith +.2926,
date +.2426; rolece arith +.2500, date +.3407; tokenlm +.0204/+.0287), and the
rolejepa-vs-tokenlm separation replicated (G3 true). The rolejepa-vs-rolece
date gap was slightly negative (-.0139), so G2 passed only via the combined-gap
rule, not the each-family rule. Frozen eval was not tuned; no eval examples were
used for training. G4 collapse metrics stayed healthy (rolejepa effective rank
11.9466, energy .8915, mean cosine .1080; extraction 1.0 both families).

## Artifacts

- Summary: `research/results/jepa_applied_round3_summary.json` (branch commit)
- Per-run JSONs, models, teacher latents and `train.log`:
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round3_artifacts`
- Prereg/generator/aggregate: `docs/JEPA_APPLIED_ROUND3_PREREG.md`
  (`2c53b287...`), `research/jepa_applied_round3_skill_fallback.py`
  (`33ca4951...`), `research/jepa_applied_round3_aggregate.py`
  (`4ddb90bf...`), `research/jepa_applied_round3_aug_manifest.json`
  (`f107c02a...`); summary SHA `95db6bb7...`.

## Next (Round 4 ideas, to be pre-registered before any run)

- G1 is still the blocker; diagnose the dense anchor's date gap (train/dev
  fit vs eval exact, date template error breakdown, seed 2 lower .3667) without
  touching the frozen eval, then pre-register one change at a time (e.g.
  targeted train-only date template coverage or longer training) and compare
  against the same frozen eval.
- Any product integration stays blocked until a pre-registered applied gate
  PASSes; JEPA remains a research branch compared against main Atom Zero only
  through future frozen gates.
