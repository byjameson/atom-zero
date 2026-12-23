# Addendum: Applied Round4 compute transport (Lium RTX 4090)

Frozen 2026-12-23 22:20 (local time), before any final Round4 run completed
and before any Round4 frozen-eval scoring. Branch
`research/jepa-applied-round4` (frozen config commit `bf969b1a`). Local-only
repo, no push.

## What changes

Only the **compute transport** changes: the 12 final Round4 runs will execute
uniformly on a rented Lium RTX 4090 pod (`Pytorch (Cuda + DinD)` template)
instead of the local RTX 3050, because the local run was too slow
(`rolece_dense` seed 0 reached step 12500/16000 after 2349.2 s; estimated
8.5-11 h for all 12 runs). The local partial run was stopped at 22:19 and its
train log is preserved separately as
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round4_artifacts_local_partial`;
it produced no final run JSON, was never scored on frozen eval, and is
excluded from aggregation.

## What does NOT change

- Frozen prereg `docs/JEPA_APPLIED_ROUND4_PREREG.md` (commit `bf969b1a`) and
  all frozen script/test hashes (`jepa_applied_round4_skill_fallback.py`
  `fcd64eaf...`, `jepa_applied_round4_aggregate.py` `ece1d6c6...`,
  `test_jepa_applied_round4_contracts.py` `f32a0788...`).
- Config: `dim=128, steps=16000`; all other model/training hyperparameters;
  models `rolece_dense`, `rolejepa_final`, `rolece_final`, `tokenlm`; seeds
  0,1,2; identical per-seed run order dense -> jepa -> rolece_final -> tokenlm;
  `--device cuda` (same CLI flags as prereg).
- Frozen data/inputs: source file SHAs, split seed 17, Round4 augmentation
  manifest bytes/SHA (`f107c02a...`), frozen eval manifest/ canonical eval
  SHA (`aa30e93c...` / `1d54792e...`); no dev/eval tuning; no holdout/mix files.
- Gates G0-G4, thresholds, bands, aggregate code and decision rule unchanged.

## Final run / aggregate commands

Workdir on pod: `/workspace/jepa4` (same files/hashes uploaded from the frozen
worktree; data files copied with SHA verification). Artifacts on pod:
`/workspace/jepa4/artifacts`. The same 12 commands are run via a sequential
driver, then all 12 `run_<model>_s<seed>.json` files are copied back to the
prereg local artifact directory
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round4_artifacts`,
and the prereg aggregate command is run locally on those downloaded run JSONs:

```powershell
python research/jepa_applied_round4_aggregate.py --artifacts <art> --out research/results/jepa_applied_round4_summary.json --data-dir data
```

The Lium pod is destroyed immediately after the 12 runs complete and artifacts
are downloaded; `lium ps` must be empty and balance recorded. This addendum is
committed before the first remote run; results are recorded honestly whatever
the outcome.
