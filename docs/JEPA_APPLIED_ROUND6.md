# JEPA Applied Round 6 - Result (2026-12-24)

Status: **NO-GO (honest, frozen eval; pre-registered strict applied gate)**.
Branch `research/jepa-applied-round6` (local-only, no push). Frozen E2 eval
manifest SHA `2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c`,
canonical eval SHA
`abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62`
(`integrity_ok: true`, `problems: []`). `src/atomzero` untouched; no product
wiring, capability or ASI claim. Per prereg, product integration remains
blocked (separate product-wiring gate already NO-GO; feature stays default-off).

## What changed vs Round 5

Single frozen change (prereg commit `f9a5880a`): **`jepa_target=teacher_next`**
for `rolejepa_final` instead of the same-step teacher latent. For valid step
`t` of row `i` with length `L_i`, the detached MSE target is
`teacher_latents[i, min(t + 1, L_i - 1)]`; final steps use their same-step
latent and padded steps are excluded. 1-step `date` rows are unchanged;
2-step `arith` rows shift step 0 to the next teacher latent.

Everything else frozen identical to Round5: `steps=32000`, `dim=128`,
heads=4, layers=2, ff=256, hidden=256, dec_hidden=256, batch=64, lr=2e-3
cosine schedule, weight_decay=.01, grad_clip=1.0, ema_decay=.99, tied
embeddings, train_sampling=all_families, date_sample_fraction=.5, jepa_weight
2.0, sigreg_weight .1; same frozen train-only augmentation manifest bytes
(`f107c02a...`, canonical `992f48fc...`, 10,000 arith + 10,000 date rows,
23,360 total train rows); same model order and gate code. Fresh fixed seeds
**6,7,8** (no seed switching/selection; not 0,1,2 or product 3,4,5) and a fresh
frozen E2 eval split (`skills_v24_applied_round6_eval_v1`, seed `20261225`,
720 rows = 360 arith + 360 date; zero overlap with source/aug/legacy
eval/product E1). Expected/observed params: `rolece_dense` 1,725,952;
`rolejepa_final` 1,791,872; `rolece_final` 1,725,952; `tokenlm` 1,330,304.

All 12 final runs executed uniformly on a Lium RTX 4090 pod (`--device cuda`),
artifacts downloaded, pod destroyed. Training wall ~115 min (driver 03:47:48 to
05:42:31 local); mean seconds per model: rolejepa_final 739.1, rolece_final
674.2, rolece_dense 670.1, tokenlm 151.5. Note: an initial 4 s failed driver
attempt (missing `skill_v24_router.py`) completed no run and is excluded; the
env check was fixed before any of the 12 final runs.

## Aggregate gates (3 seeds, 360 eval examples per family)

| Gate | Result | Evidence |
|---|---|---|
| G0 integrity/leakage | true | `integrity_ok: true`, `problems: []`, latent/target/config checks pass |
| G1 dense anchor >= .50 per family | true | `rolece_dense` exact arith **.7121**, date **.6352**; extraction .9991/.9879 |
| G2 strict JEPA gain >= .10 both families | **false** | family gaps arith **-.0139**, date **+.1870**; combined **.0866**; each-family rule false; combined rule false; ceiling not triggered |
| G3 rolejepa_final vs tokenlm | true | gaps arith .6593, date .1305; combined .3949; both rules true |
| G4 collapse/extraction | true | effective rank 21.1203, energy .9061, mean cosine .0955; extraction .9991/.9954 |

**Outcome: NO-GO** (G0,G1,G3,G4 true; **G2 false** per pre-registered rule:
each-family gap >= .10 required on both arith and date; combined-only does not
pass and the combined gap itself is below .10). No frozen-eval tuning was done;
the result is recorded as-is, one attempt.

## Model results (exact mean across seeds 6,7,8)

| Model | arith exact (seeds 6/7/8) | date exact (seeds 6/7/8) | seconds mean |
|---|---:|---:|---:|
| rolejepa_final | .7139 (.8083/.7694/.5639) | .8185 (.7750/.9167/.7639) | 739.1 |
| rolece_final | .7278 (.7528/.7361/.6944) | .6315 (.5611/.5806/.7528) | 674.2 |
| rolece_dense | .7121 (.7556/.6639/.7167) | .6352 (.6111/.6306/.6639) | 670.1 |
| tokenlm | .0546 (.0500/.0500/.0639) | .6880 (.6889/.6889/.6861) | 151.5 |

Per-seed G2 gaps (rolejepa_final - rolece_final):
- arith: +.0555 (s6), +.0333 (s7), **-.1305 (s8)**; mean **-.0139**
- date: +.2139 (s6), +.3361 (s7), +.0111 (s8); mean **+.1870**
- combined exact: rolejepa_final .7662 vs rolece_final .6796; gap .0866.

Extraction rates: rolejepa_final .9991/.9954, rolece_final .9991/.9944,
rolece_dense .9991/.9879, tokenlm .9926/.9935. Trivial baselines: arith
majority .0111, copy-first 0.0000, copy-last .0056; date majority .0056,
copy-date 0.0000.

## Interpretation

The single frozen change (`teacher_next`) did **not** beat the matched
final-CE control on arith: rolejepa_final arith mean .7139 vs rolece_final
.7278 (gap -0.0139), driven by seed 8 (.5639) where both rolejepa_final and
rolece_dense dropped; date gap stayed strong (+.1870), so the failure is
specifically the arith family. Round5 (same-step teacher) had arith gap .0675
and date gap .1399; Round6 (next-step teacher) has arith gap -.0139 and date
gap +.1870. G3 (vs token LM) and G4 (collapse/extraction) stayed healthy
(extraction ~.999/.995, effective rank 21.1). The next-step target is not a
reliable arith gain under the pre-registered strict rule; no claim beyond
NO-GO is made.

## Artifacts

- Summary: `research/results/jepa_applied_round6_summary.json` (SHA-256
  `3ac9f5ffbb04bc12aae9c17773da855a2b99c467a108f0e418332224c181b60f`)
- Run artifacts (39 files, 151.3 MB): local
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round6_artifacts`
  (12 run JSON, 12 train logs, 12 model checkpoints, 3 teacher latent tensors
  of 25.3 MB each); remote pod `atomzero-jepa6` / `gentle-matrix-73`
  destroyed 05:45:13 local (2.0 h at $0.32/h ≈ $0.64); `lium ps` after delete
  showed only the parallel audit pod; balance **$95.27939724701658**.
- Prereg/scripts: `docs/JEPA_APPLIED_ROUND6_PREREG.md`,
  `research/jepa_applied_round6_skill_fallback.py`,
  `research/jepa_applied_round6_aggregate.py`,
  `research/jepa_applied_round6_eval.py`,
  `research/jepa_applied_round6_eval_manifest.json`,
  `tests/test_jepa_applied_round6_contracts.py` (10 passed in 70.13 s before
  any final run; our rerun 10 passed in 63.40 s).

## Next

- Do not retune Round6's frozen E2; it is consumed.
- Revert-to-same-step or alternate teacher targets must be a new pre-registered
  branch with a **fresh** frozen eval split and fresh seeds; address the arith
  family gap specifically (rolece_final is a strong control on arith; seed
  variance is large).
- No product wiring/capability/ASI claim; local-only repo, no push.
