# JEPA Applied Round 5 - Result (2026-12-24)

Status: **PASS (honest, frozen eval; pre-registered applied gate)**. Branch
`research/jepa-applied-round5` (local-only, no push). Frozen eval manifest SHA
`aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`, canonical
eval SHA `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`
(`integrity_ok: true`, `problems: []`). `src/atomzero` untouched; no product
wiring, capability or ASI claim. Per prereg, product integration remains
blocked until a separate product-wiring branch passes its own gate.

## What changed vs Round 4

Single frozen change (prereg commit `31c556c2`): **`steps=32000`** (Round4:
16000). Same `dim=128`, heads=4, layers=2, ff=256, hidden=256, dec_hidden=256,
batch=64, lr=2e-3 schedule, all other training/data/eval settings, same frozen
train-only augmentation manifest bytes (`f107c02a...`, 10,000 arith + 10,000
date rows, 23,360 total train rows), same frozen eval SHA, same seeds 0,1,2,
same run order and same G0-G4 thresholds/code. Expected/observed params:
`rolece_dense` 1,725,952; `rolejepa_final` 1,791,872; `rolece_final`
1,725,952; `tokenlm` 1,330,304. All 12 final runs executed uniformly on a Lium
RTX 4090 (`--device cuda`), artifacts downloaded, pod destroyed; total compute
~60 min (mean seconds per model 98.1-392.8 s).

## Aggregate gates (3 seeds, 360 eval examples per family)

| Gate | Result | Evidence |
|---|---|---|
| G0 integrity/leakage | true | `integrity_ok: true`, `problems: []` |
| G1 dense anchor >= .50 per family | true | `rolece_dense` exact arith **.7241**, date **.7231**; extraction .9963/.9981 |
| G2 rolejepa_final - rolece_final | true | family gaps arith **.0675**, date **.1399**; combined gap **.1037**; each-family rule **false**, combined rule **true** (each gap >= -.02); ceiling not triggered |
| G3 rolejepa_final vs tokenlm | true | gaps arith .7601, date .5575; combined .6588; each-family and combined rules true |
| G4 collapse/extraction | true | effective rank 26.5436, energy .9091, mean cosine .0921, extraction .9991/.9981 |

**Outcome: PASS** (all G0-G4 true per pre-registered rule). Honest note: G2
passed via the combined-gap rule (combined .1037 >= .10, both family gaps
positive), not via the each-family rule (arith gap .0675 < .10). No frozen-eval
tuning was done; the rule was frozen before the run.

## Model results (exact mean across seeds 0,1,2)

| Model | arith exact (seeds) | date exact (seeds) | seconds mean |
|---|---:|---:|---:|
| rolejepa_final | .8009 (.8222/.7667/.8139) | .8843 (.9806/.7333/.9389) | 392.8 |
| rolece_final | .7334 (.7667/.7417/.6917) | .7444 (.8722/.6694/.6917) | 350.9 |
| rolece_dense | .7241 (.7306/.7083/.7333) | .7231 (.8861/.6611/.6222) | 362.5 |
| tokenlm | .0408 (.0306/.0556/.0361) | .3268 (.3194/.3583/.3028) | 98.1 |

Round 4 comparison: dense .7574/.4926 -> .7241/.7231 (arith -0.0333, date
+0.2305); rolejepa .7972/.6537 -> .8009/.8843; rolece_final .6408/.5111 ->
.7334/.7444; tokenlm .0398/.1139 -> .0408/.3268. Round 5 cleared G1 on both
families and G2 via combined rule; G3/G4 stayed strong. All results are
recorded honestly with seed spread (dense date seeds .8861/.6611/.6222;
rolejepa date seeds .9806/.7333/.9389).

## Artifacts

- Summary: `research/results/jepa_applied_round5_summary.json` (SHA-256
  `d52e18f3002187b27c93621b4a2230e84a0ba9248c492f989cfb707c0d993ddc`)
- Per-run JSONs/logs: local
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round5_artifacts`;
  remote Lium pod `atomzero-jepa5` / `golden-matrix-38` destroyed after
  download (1.0 h ~$0.31; `lium ps` **no active pods**; balance
  $96.94869369309994).
- Prereg/scripts: `docs/JEPA_APPLIED_ROUND5_PREREG.md`,
  `research/jepa_applied_round5_skill_fallback.py`,
  `research/jepa_applied_round5_aggregate.py`,
  `research/jepa_applied_round5_aug_manifest.json`,
  `tests/test_jepa_applied_round5_contracts.py`.
- Note: an earlier Round5 attempt (same frozen config) was excluded because a
  driver validation bug (`round == 4` check) rejected a completed run and the
  pod was destroyed (~$0.04); the full 12-run final set was rerun from scratch
  with the fixed driver and all provenance/aggregate checks passed.

## Next

- Per prereg, a PASS on this applied branch does not wire product code by
  itself: a separate **product-wiring branch + frozen gate** is required before
  any `src/atomzero` integration or capability claim (and G2's combined-rule
  pass should be treated as fragile; re-check with the product gate).
- No ASI/capability claim; local-only repo, no push.
