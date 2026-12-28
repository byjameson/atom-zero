# JEPA Applied Round 7 - Result (2026-12-24)

Status: **PASS (honest, frozen E3 eval; pre-registered strict applied gate)**.
Branch `research/jepa-applied-round7` (local-only, no push). Frozen E3 eval
manifest SHA `eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23`,
canonical eval SHA
`96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a`
(`integrity_ok: true`, `problems: []`). `src/atomzero` untouched; no product
wiring, capability or ASI claim. Per prereg, product integration remains
blocked until a separate product-wiring gate passes (the existing product gate
was NO-GO; feature stays default-off).

## What changed vs Round 6

Single frozen change (parent Round6 commit `131d0f45`, prereg commit
`14878c31`): revert `rolejepa_final`'s JEPA target from `teacher_next` back to
the **same-step teacher latent** (`jepa_target="teacher"`), i.e. the frozen
Round1/Round5 same-step path. Everything else frozen identical to Round6:
`steps=32000`, `dim=128`, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, batch=64, lr=2e-3 cosine schedule (warmup=100, min_lr_ratio
.05), weight_decay=.01, grad_clip=1.0, ema_decay=.99, tied embeddings,
train_sampling=all_families, date_sample_fraction=.5, jepa_weight=2.0,
sigreg_weight=.1; same frozen train-only augmentation manifest bytes
(`f107c02a...`, canonical `992f48fc...`, 10,000 arith + 10,000 date rows,
23,360 total train rows); same model order/gate code.

Fresh fixed seeds **9,10,11** (no seed switching/selection) and a fresh frozen
E3 eval split (`skills_v24_applied_round7_eval_v1`, seed `20261226`, 720 rows =
360 arith + 360 date; zero overlap with source train/dev/eval, Round5 aug,
legacy Round5 eval, product E1 and Round6 E2). Expected/observed params:
`rolece_dense` 1,725,952; `rolejepa_final` 1,791,872; `rolece_final`
1,725,952; `tokenlm` 1,330,304. Same-step semantics: JEPA loss targets the
same-step teacher latent with padded steps excluded; the trainer accepts only
`teacher` for `rolejepa_final` (no next-step shift).

All 12 final runs executed uniformly on a Lium RTX 4090 pod (`--device cuda`),
artifacts downloaded, pod destroyed. Driver wall ~1h43m (06:39:04-08:21:44
local); mean seconds per model: rolejepa_final 664.5, rolece_final 600.3,
rolece_dense 604.9, tokenlm 142.9. Note: two earlier pod launch attempts
failed before any run completed (tokenizers 1.0.0 API mismatch on the first;
missing `skill_v24_router.py` in the bundle on the second); both pods were
destroyed immediately (~$0.00) and excluded. The final pod pinned
`tokenizers==0.23.3`, included the router, passed `check_env.py` (`CHECK_OK`)
and ran all 12 runs from scratch.

## Aggregate gates (3 seeds, 360 eval examples per family)

| Gate | Result | Evidence |
|---|---|---|
| G0 integrity/leakage | true | `integrity_ok: true`, `problems: []`, latent/config/target checks pass |
| G1 dense anchor >= .50 per family | true | `rolece_dense` exact arith **.6713**, date **.7305**; extraction .9991/.9972 |
| G2 strict JEPA gain >= .10 both families | **true** | family gaps arith **.1278**, date **.1278**; combined .1278; each-family rule true; combined rule true; ceiling not triggered; `round7_strict_g2: true` |
| G3 rolejepa_final vs tokenlm | true | gaps arith .7231, date .1454; combined .4343; both rules true |
| G4 collapse/extraction | true | effective rank 33.0861, energy .9234, mean cosine .0787; extraction 1.0000/1.0000 |

**Outcome: PASS** (G0-G4 all true; strict each-family G2 satisfied on fresh E3;
ceiling rule not triggered). No frozen-eval tuning was done; one attempt;
results recorded as-is.

## Model results (exact mean across seeds 9,10,11)

| Model | arith exact (seeds 9/10/11) | date exact (seeds 9/10/11) | seconds mean |
|---|---:|---:|---:|
| rolejepa_final | .7722 (.7500/.7972/.7694) | .8806 (.8750/.8417/.9250) | 664.5 |
| rolece_final | .6444 (.6167/.7222/.5944) | .7528 (.8111/.7167/.7306) | 600.3 |
| rolece_dense | .6713 (.6500/.6806/.6833) | .7305 (.7972/.7222/.6722) | 604.9 |
| tokenlm | .0491 (.0583/.0528/.0361) | .7352 (.6944/.7472/.7639) | 142.9 |

Per-seed G2 gaps (rolejepa_final - rolece_final):
- arith: +.1333 (s9), +.0750 (s10), +.1750 (s11); mean **+.1278**
- date: +.0639 (s9), +.1250 (s10), +.1944 (s11); mean **+.1278**
- combined exact: rolejepa_final .8264 vs rolece_final .6986; gap .1278.

Extraction rates: rolejepa_final 1.0000/1.0000, rolece_final 1.0000/.9972,
rolece_dense .9991/.9972, tokenlm .9889/.9917. Trivial baselines: arith
majority .0111, copy-first .0056, copy-last .0028; date majority .0056,
copy-date 0.0000. G4 collapse: rolejepa_final effective rank 33.0861, energy
fraction .9234, mean cosine .0787 (healthy, no collapse).

## Interpretation

Reverting the single Round6 change (`teacher_next` -> same-step `teacher`)
restored and improved the JEPA-specific gain on fresh E3 with fresh seeds
9,10,11: both family gaps cleared the strict .10 bar (arith +.1278, date
+.1278), whereas Round6 on E2 failed strict G2 (arith -.0139, date +.1870).
rolejepa_final reached .7722/.8806 with extraction 1.0/1.0 and healthy
effective rank 33.1; the dense anchor and matched final-CE control sat lower
(.6713/.7305 and .6444/.7528). The same-step teacher target is therefore the
validated design on this pipeline under the frozen strict rule. Round6 E2
remains NO-GO and consumed; Round7 E3 is now consumed. No product wiring,
capability or ASI claim follows from this research PASS; product integration
remains gated separately (existing product gate NO-GO, default-off).

## Artifacts

- Summary: `research/results/jepa_applied_round7_summary.json` (SHA-256
  `f6227de7ed3c43c5f5bc06b3932f13de36aa078015486fc4598dc7389d82e214`)
- Run artifacts (39 files, 151.3 MB): local
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round7_artifacts`
  (12 run JSON, 12 train logs, 12 model checkpoints, 3 teacher latent tensors
  of 25.3 MB each); remote pod `atomzero-jepa7` / `golden-comet-d9`
  destroyed 08:25:57 local (1.8 h at $0.22/h ≈ $0.40); `lium ps` after delete
  showed only the parallel audit pod; balance **$94.58221383331103**.
- Prereg/scripts: `docs/JEPA_APPLIED_ROUND7_PREREG.md`,
  `research/jepa_applied_round7_skill_fallback.py`,
  `research/jepa_applied_round7_aggregate.py`,
  `research/jepa_applied_round7_eval.py`,
  `research/jepa_applied_round7_eval_manifest.json`,
  `research/jepa_applied_round7_e2_prompt_hashes.json`,
  `tests/test_jepa_applied_round7_contracts.py` (10 passed in 58.18 s before
  any final run).

## Next

- E3 is consumed; do not tune on it. Any further JEPA branch needs a fresh E4
  eval split and fresh seeds with a new prereg (e.g., depth extrapolation or
  architecture/objective improvements that build on the validated same-step
  teacher baseline).
- Product integration remains blocked until a separate product-wiring branch
  passes its own pre-registered gate; feature stays default-off; no capability
  or ASI claim; local-only repo, no push.
