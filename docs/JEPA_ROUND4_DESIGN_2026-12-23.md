# JEPA Applied Round 4 - design notes (2026-12-23)

Status: **design only / not frozen, no Round4 training run started**. Based on
Round3 NO-GO (`docs/JEPA_APPLIED_ROUND3.md`) and non-gating train/dev diagnosis
(`docs/JEPA_APPLIED_ROUND3_DIAGNOSIS.md`, temp
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_round4_diag.json`). Frozen eval
was not loaded for this design; future Round4 must keep the same eval manifest
SHA `aa30e93c...` and canonical eval SHA `1d54792e...`.

## Diagnosis summary

Dense anchor underfits train/augmented data (dev arith .625-.672, date
.297-.400; aug_fit arith .733-.800, date .425-.558; train_fit date .342-.458),
and 57-68% of dev date errors are `same_month_wrong_day` (usually 1-3 days off).
Round3 training CE was still noisy/declining at step 8000 and Round16 natural
date calibration improved through 6000 steps. Capacity and/or optimization
budget is the primary lever; more train-only rows alone is unlikely to fix G1.

## Options (exact params from build_model; runtime proxy from Round3 seconds)

Round3 baseline: `dim=96, heads=4, layers=2, ff=256, hidden=256, dec_hidden=256,
steps=8000`; params dense 1,290,752 / rolejepa 1,340,256 / rolece_final
1,290,752 / tokenlm 973,280; mean seconds 1383.9 / 1534.4 / 1339.6 / 306.7;
total 13,693 s = 3.80 h for 12 runs.

| Option | Change | Dense params | Ratio | Est. 12-run time |
|---|---|---:|---:|---:|
| A1 | dim128, ff384, hidden384, dec_hidden384, 8000 steps | 2,054,400 | 1.592x | ~6.0 h |
| A2 | dim128 only, 8000 steps | 1,725,952 | 1.337x | ~5.1 h |
| B1 | same arch, 16000 steps | 1,290,752 | 1.000x | ~7.6 h |
| B2 | same arch, 12000 steps | 1,290,752 | 1.000x | ~5.7 h |
| C1a | dim128, 12000 steps | 1,725,952 | 1.337x | ~7.6 h |
| C1b | dim128, 16000 steps | 1,725,952 | 1.337x | ~9.1-10.2 h |

## Recommended frozen config (proposal, not yet preregistered): C1b

- `dim=128, heads=4, layers=2, ff=256, hidden=256, dec_hidden=256,
  steps=16000`; all other training/gate/data settings identical to Round3.
- Expected params: dense 1,725,952; rolejepa_final 1,791,872; rolece_final
  1,725,952; tokenlm 1,330,304 (1.337/1.337/1.337/1.367x Round3).
- Rationale: doubles optimization exposure (dense date .3408 vs >=.50 needs a
  large jump) and widens latent/decoder dim modestly (96->128, head_dim 32),
  without changing depth (Round16 depth/width jump at fixed steps was worse on
  date). Expected dense date ~.46-.53; G1 may still fail -> honest NO-GO.
- Risks: G1 may remain below .50; G2 is fragile (Round3 passed only via combined
  gap .1130 with date gap -.0139 near the -.02 floor), longer training could
  raise rolece_final faster than rolejepa_final; capacity+steps are mixed
  (confound not attributable if NO-GO); runtime estimate 9-11 h on RTX 3050.
- Unchanged: frozen eval manifest/canonical SHA; source SHAs; split seed 17;
  Round3 train-only augmentation manifest SHA `f107c02a...` (23,360 train rows);
  model objectives, tied embeddings, teacher-latent SHA equality, run order
  dense -> jepa -> rolece_final -> tokenlm, seeds 0,1,2, 12 runs; G0-G4 exact
  thresholds/bands and aggregate gate code; local-only, no push.
- Next step to freeze: create branch `research/jepa-applied-round4` from Round3
  head `36121ec9`, adapt Round3 wrapper/aggregate to round=4 with frozen
  `dim=128`, `steps=16000`, updated `EXPECTED_PARAMS`, same augmentation/eval
  SHAs, write tests and prereg, verify no frozen-eval scoring before launch.
