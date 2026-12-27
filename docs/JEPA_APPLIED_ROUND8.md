# JEPA Applied Round 8 - Result (2026-12-24)

Status: **PASS (honest, frozen E4 eval; pre-registered strict applied gate)**.
Branch `research/jepa-applied-round8` (local-only, no push). Frozen E4 eval
manifest SHA `1932c8ea7fd5935607ba566c3cae2ce93ee6976e08fd28bd5840a53909253738`,
canonical eval SHA
`0d3b92755010744492c09267fb5f1fd4d500d982e79e5d2e8e1a2b29eedaf008`
(`integrity_ok: true`, `problems: []`). `src/atomzero` untouched; no product
wiring, capability or ASI claim. Per prereg, product integration remains
blocked until a separate product-wiring gate passes (the existing product gate
was NO-GO; feature stays default-off).

## What changed vs Round 7

Single frozen change (parent Round7 commit `c0757500`, prereg commit
`2b4169d9`): add an **intermediate-step auxiliary same-step JEPA loss** on
non-final valid steps for `rolejepa_final`, config key
`jepa_aux_nonfinal_weight=1.0`:

```
jepa_r8 = (sum_valid m_t + sum_valid_nonfinal m_t) / N_valid_steps
```

where `m_t = mean_dims MSE(predictor(h_t), teacher_latents[i, t])` (same-step
teacher target, detached, no shift). Non-final valid steps carry weight 2
(base 1 + auxiliary 1), final valid steps carry weight 1, the denominator is
the **unweighted** valid-step count, and padded steps are excluded. Date rows
have 1 valid step (non-final set empty), so the date loss is mathematically
identical to Round7; 2-step arith rows get an extra same-step MSE term on
step 0. Everything else frozen identical to Round7: `steps=32000`, `dim=128`,
heads=4, layers=2, ff=256, hidden=256, dec_hidden=256, batch=64, lr=2e-3
cosine schedule (warmup=100, min_lr_ratio=.05), weight_decay=.01, grad_clip=1.0,
ema_decay=.99, tied embeddings, train_sampling=all_families,
date_sample_fraction=.5, jepa_weight=2.0, sigreg_weight=.1; same frozen
train-only augmentation manifest (`f107c02a...`, canonical `992f48fc...`,
10,000 arith + 10,000 date rows, 23,360 total train rows); same model
order/gate code; `teacher_next` rejected.

Fresh fixed seeds **12,13,14** (no seed switching/selection) and a fresh frozen
E4 eval split (`skills_v24_applied_round8_eval_v1`, seed `20261227`, 720 rows =
360 arith + 360 date; zero overlap with source train/dev/eval, Round5 aug,
legacy Round5 eval, product E1, Round6 E2 and Round7 E3). Expected/observed
params unchanged: `rolece_dense` 1,725,952; `rolejepa_final` 1,791,872;
`rolece_final` 1,725,952; `tokenlm` 1,330,304.

All 12 final runs executed uniformly on a Lium RTX 4090 pod `atomzero-jepa8`
(`cosmic-wolf-92`, 118.42.22.196:20310, $0.25/h; `--device cuda`), artifacts
downloaded, pod destroyed. Driver wall 09:11:08-09:56:30 (45m22s); mean seconds
per model: rolejepa_final 294.4, rolece_final 252.6, rolece_dense 257.1,
tokenlm 85.4. Note: an earlier pod `da50f908` launched 09:01 lost host SSH at
09:02:53 before completing any run; it was destroyed at 09:09 (~$0.04) and
excluded. The final pod passed `check_env.py` (`CHECK_OK` 09:11:04) with
`tokenizers==0.23.3` and `skill_v24_router.py` in the bundle and ran all 12
runs from scratch.

## Aggregate gates (3 seeds, 360 eval examples per family)

| Gate | Result | Evidence |
|---|---|---|
| G0 integrity/leakage | true | `integrity_ok: true`, `problems: []`, latent/config/target checks pass |
| G1 dense anchor >= .50 per family | true | `rolece_dense` exact arith **.7222**, date **.6472**; extraction .9991/.9898 |
| G2 strict JEPA gain >= .10 both families | **true** | family gaps arith **.1398**, date **.2527**; combined .1963; each-family rule true; combined rule true; ceiling not triggered; `round8_strict_g2: true` |
| G3 rolejepa_final vs tokenlm | true | gaps arith .7482, date .2018; combined .475; both rules true |
| G4 collapse/extraction | true | effective rank 31.9462, energy .9200, mean cosine .0818; extraction .9981/1.0000 |

**Outcome: PASS** (G0-G4 all true; strict each-family G2 satisfied on fresh E4;
ceiling rule not triggered). No frozen-eval tuning was done; one attempt;
results recorded as-is.

## Model results (exact mean across seeds 12,13,14)

| Model | arith exact (seeds 12/13/14) | date exact (seeds 12/13/14) | seconds mean |
|---|---:|---:|---:|
| rolejepa_final | .8028 (.7806/.7611/.8667) | .8870 (.9250/.8250/.9111) | 294.4 |
| rolece_final | .6630 (.7472/.6000/.6417) | .6343 (.5861/.6778/.6389) | 252.6 |
| rolece_dense | .7222 (.7611/.7000/.7056) | .6472 (.6056/.6500/.6861) | 257.1 |
| tokenlm | .0546 (.0444/.0667/.0528) | .6852 (.6528/.7333/.6694) | 85.4 |

Per-seed G2 gaps (rolejepa_final - rolece_final):
- arith: +.0334 (s12), +.1611 (s13), +.2250 (s14); mean **+.1398**
- date: +.3389 (s12), +.1472 (s13), +.2722 (s14); mean **+.2527**
- combined exact: rolejepa_final .8449 vs rolece_final .6486; gap .1963.

Extraction rates: rolejepa_final .9981/1.0000, rolece_final .9991/.9981,
rolece_dense .9991/.9898, tokenlm .9880/.9917. Trivial baselines: arith
majority .0167 (answer 104), copy-first .0028, copy-last .0056; date majority
.0056, copy-date 0.0000. G4 collapse: rolejepa_final effective rank 31.9462,
energy fraction .9200, mean cosine .0818 (rolece_final 14.6079/.8698/.1286;
rolece_dense 29.0554/.8904/.1087); healthy, no collapse.

## Interpretation

On a fresh E4 eval split with fresh seeds 12,13,14, the Round7 same-step
teacher baseline plus the small auxiliary non-final-step same-step JEPA loss
passed the unchanged strict G2 rule: each-family gaps arith **+.1398**, date
**+.2527** (both >= .10; combined .1963; ceiling not triggered). `rolejepa_final`
reached .8028/.8870 (vs Round7 .7722/.8806) with extraction .9981/1.0000 and
healthy effective rank 31.9; the matched final-CE control sat lower
(.6630/.6343), the dense anchor at .7222/.6472, tokenlm .0546/.6852.

Honest fragility notes: on arith, only 2 of 3 seeds individually clear .10
(s12 +.0334, s13 +.1611, s14 +.2250), the seed-mean clears at +.1398; date gap
clears .10 on all 3 seeds. This gives two consecutive strict-G2 PASS results on
two distinct fresh splits (E3 Round7, E4 Round8) for the same-step teacher
design, with Round8 adding only a single extra same-step MSE term on non-final
steps. E4 is now consumed and must not be tuned on. No product wiring,
capability or ASI claim follows from this research PASS; product integration
remains gated separately (existing product gate NO-GO, feature default-off).

## Artifacts

- Summary: `research/results/jepa_applied_round8_summary.json` (SHA-256
  `405c6ecea1ecfa416443b60d81d65458c7ee9ee2cbf53f00f6ab9ca09f5cdcec`)
- Run artifacts (39 files, 158,676,957 bytes / 151.3 MB): local
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round8_artifacts`
  (12 run JSON, 12 train logs, 12 model checkpoints, 3 teacher latent tensors);
  remote pod `atomzero-jepa8` / `cosmic-wolf-92` destroyed 10:00:18 local
  (50m at $0.25/h ≈ $0.21); `lium ps` after delete: "No active pods"; balance
  **$94.21646094311659**.
- Prereg/scripts: `docs/JEPA_APPLIED_ROUND8_PREREG.md`,
  `research/jepa_applied_round8_skill_fallback.py`,
  `research/jepa_applied_round8_aggregate.py`,
  `research/jepa_applied_round8_eval.py`,
  `research/jepa_applied_round8_eval_manifest.json`,
  `research/jepa_applied_round8_e3_prompt_hashes.json`,
  `tests/test_jepa_applied_round8_contracts.py` (11 passed in 58.83 s before
  any final run; rerun 81.00 s).

## Next

- E4 is consumed; do not tune on it. Any further JEPA branch needs a fresh E5
  eval split and fresh seeds 15-17 with a new prereg; candidate directions:
  consolidate the strict-G2 margin (e.g. auxiliary non-final weight variants
  are **not** allowed on E4) or architecture/objective improvements built on
  the validated same-step teacher baseline.
- Product integration remains blocked until a separate product-wiring branch
  passes its own pre-registered gate; feature stays default-off; no capability
  or ASI claim; local-only repo, no push.
