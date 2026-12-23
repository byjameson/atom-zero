# JEPA Applied Round 4 - Result (2026-12-23)

Status: **NO-GO (honest, frozen eval)**. Branch `research/jepa-applied-round4`
(local-only, no push). Frozen eval manifest SHA
`aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`, canonical
eval SHA `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`
(`integrity_ok: true`, `problems: []`). `src/atomzero` untouched on main; no
product integration or capability claim.

## What changed vs Round 3

Same four model variants, same frozen eval, same thresholds, same train-only
augmentation manifest bytes and 23,360 training rows. Prereg (`bf969b1a`) froze
config C1b: **`dim=128, steps=16000`** (Round3: dim=96, steps=8000; heads=4 ->
head_dim 32; all other hyperparameters/seeds/run order unchanged). Expected and
observed params: `rolece_dense` 1,725,952; `rolejepa_final` 1,791,872;
`rolece_final` 1,725,952; `tokenlm` 1,330,304. The only other change was compute
transport: local partial run was stopped and excluded, and the 12 final runs ran
uniformly on a Lium RTX 4090 pod under pre-registered addendum `26f1bb2f`
(config/scripts/data/eval/gates unchanged; same `--device cuda` commands).
Total 12-run compute was ~30 min (mean seconds per model 47-198 s).

## Aggregate gates (3 seeds, 360 eval examples per family)

| Gate | Result | Evidence |
|---|---|---|
| G0 integrity/leakage | true | `integrity_ok: true`, `problems: []` |
| G1 dense anchor >= .50 per family | **false** | `rolece_dense` exact arith **.7574**, date **.4926** |
| G2 rolejepa_final - rolece_final | true | gaps arith .1564, date .1426; combined .1496; each-family and combined rules true; ceiling not triggered |
| G3 rolejepa_final vs tokenlm | true | gaps arith .7574, date .5398; combined .6487; each-family and combined rules true |
| G4 collapse/extraction | true | effective rank 16.2849, energy .8965, mean cosine .1049, extraction 1.0/0.9991 |

**Outcome: NO-GO.** G1 remains the only failing gate: the dense anchor clears
the .50 bar on arithmetic (.7574) but misses it on date (.4926, 0.0074 below
the threshold), so the dense family anchor rule is not satisfied on both
families. No frozen-eval tuning; result recorded honestly.

## Model results (exact mean across seeds 0,1,2)

| Model | arith exact (seeds) | date exact (seeds) | seconds mean |
|---|---:|---:|---:|
| rolejepa_final | .7972 (.7972/.7917/.8028) | .6537 (.8417/.5917/.5278) | 197.6 |
| rolece_final | .6408 (.6250/.7056/.5917) | .5111 (.6333/.4917/.4083) | 176.4 |
| rolece_dense | .7574 (.7056/.7639/.8028) | .4926 (.6111/.4917/.3750) | 178.3 |
| tokenlm | .0398 (.0333/.0444/.0417) | .1139 (.0889/.1389/.1139) | 47.2 |

Round 3 comparison: dense .6602/.3408 -> .7574/.4926; rolejepa .6870/.4333 ->
.7972/.6537; rolece_final .4472/.4472 -> .6408/.5111; tokenlm .0324/.0389 ->
.0398/.1139. Round 4 raised every family, implemented G2's each-family rule
(Round3 passed only combined), and narrowed the G1 gap substantially, but the
dense date anchor still misses .50. Seed variance on date is high
(rolece_dense .6111/.4917/.3750); no eval tuning was done. Frozen eval was not
tuned and no holdout/mix files were opened.

## Artifacts

- Summary: `research/results/jepa_applied_round4_summary.json` (SHA-256
  `ee7d5adbb658aebc1f52c0111a1b503a5c3ed99a0e628c32debed2604ad2457f`)
- Per-run JSONs/logs: local
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round4_artifacts`;
  remote Lium pod `atomzero-jepa4` destroyed after download (35 min ~$0.15;
  `lium ps` no active pods; balance $97.46267755418327).
- Prereg/addendum/scripts: `docs/JEPA_APPLIED_ROUND4_PREREG.md`,
  `docs/JEPA_APPLIED_ROUND4_PREREG_ADDENDUM.md`,
  `research/jepa_applied_round4_skill_fallback.py`,
  `research/jepa_applied_round4_aggregate.py`,
  `research/jepa_applied_round4_aug_manifest.json`,
  `tests/test_jepa_applied_round4_contracts.py`.

## Next (Round 5 ideas, to be pre-registered before any run)

- G1 is still the only blocker, now by 0.0074 on dense date; diagnose dense
  date errors on train/dev only (no frozen-eval tuning) and pre-register one
  change (e.g., train-only date-focused augmentation/schedule or longer
  training) evaluated against the same frozen eval/gates.
- Any product integration stays blocked until a pre-registered applied gate
  PASSes; JEPA remains a research branch compared against main Atom Zero only
  through future frozen gates.
