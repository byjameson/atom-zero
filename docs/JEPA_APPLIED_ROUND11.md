# JEPA Applied Round11 result: NO-GO (residual 2-layer predictor, fresh E7)

Date: 2026-12-24. Branch `research/jepa-applied-round11` (local-only, no push).
Prereg: `docs/JEPA_APPLIED_ROUND11_PREREG.md` frozen before any Round11
training or E7 scoring at commit `c2aa9237`; pre-run guard fix at `c7d090c5`.
Base parent: `2496707b` (Round10 NO-GO). Frozen code/config/data/E7/gates were
not modified after freeze. No frozen-eval tuning; E7 is consumed by this round.
`src/atomzero` untouched; no product wiring, capability, or ASI claim.

## Outcome

**NO-GO.** Gates G0/G1/G3/G4 are true; **G2 is false**. Strict G2 requires
`rolejepa_final - rolece_final >= .10` separately on arith and date: arith gap
**+.0379** (< .10), date gap **+.1463** (>= .10). The combined-only rule is not
accepted, and the ceiling rule was not triggered (`rolece_final` arith .7584,
date .6741, both < .90).

## Frozen setup

- Single frozen change: Round8 validated 2-layer predictor baseline plus a
  residual connection, `pred = h + jepa_predictor(h)` (2-layer 65,920-parameter
  predictor); same-step teacher target; `jepa_aux_nonfinal_weight=1.0`; all
  other frozen config unchanged (`steps=32000`, `dim=128`, batch 64, etc.).
- Fresh frozen eval **E7** (`research/jepa_applied_round11_eval.py`): split
  `skills_v24_applied_round11_eval_v1`, seed `20261230`, 720 rows
  (360 arith + 360 date; a1-a8/d1-d4 quotas). Manifest
  `research/jepa_applied_round11_eval_manifest.json` LF SHA-256
  `b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd`;
  canonical eval SHA-256
  `5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f`.
- Exclusion references: E6 prompt-hash file LF SHA-256
  `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`;
  E7 prompt-hash file LF SHA-256
  `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`.
  Zero overlap with source/aug/legacy/E1-E6; deterministic audit 0/720
  handled, 0/720 route mismatches.
- Fresh seeds: **21, 22, 23**; 12 final runs (4 models x 3 seeds), uniformly
  on a Lium RTX4090 pod (`Pytorch (Cuda + DinD)`) with `--device cuda`,
  `tokenizers==0.23.3`, and `research/skill_v24_router.py`. Pod destroyed after
  download; `lium ps` verified empty.

## Final metrics (exact means across seeds 21-23)

| Model | Params | Arith exact [seeds] | Date exact [seeds] | Extraction a/d |
|---|---:|---|---|---|
| `rolece_dense` | 1,725,952 | .7093 [.7611, .6861, .6806] | .6852 [.6694, .6917, .6944] | 1.0000 / .9898 |
| `rolejepa_final` | 1,791,872 | .7963 [.8583, .7750, .7556] | .8204 [.7972, .8000, .8639] | 1.0000 / .9981 |
| `rolece_final` | 1,725,952 | .7584 [.7667, .7667, .7417] | .6741 [.6417, .6028, .7778] | 1.0000 / .9926 |
| `tokenlm` | 1,330,304 | .0602 [.0556, .0500, .0750] | .7046 [.7278, .7139, .6722] | .9917 / .9889 |

## Gates

- **G0 integrity/leakage:** true (`integrity_ok: true`, problems []; manifest
  and E6/E7 reference SHAs, zero overlaps, deterministic audit, teacher-latent
  SHA equality, residual predictor present (2-layer, 65,920 params),
  `rolejepa_final` 1,791,872 params, all 12 runs present).
- **G1 dense anchor:** true - `rolece_dense` .7093 arith / .6852 date
  (>= .50); extraction 1.0 / .9898 (>= .95).
- **G2 JEPA-specific gain (strict, each-family):** **false** -
  `rolejepa_final - rolece_final`: arith **+.0379** (per seed +.0916, +.0083,
  +.0139), date **+.1463** (per seed +.1555, +.1972, +.0861); arith fails the
  >= .10 threshold, so G2 fails despite date passing. Ceiling not triggered.
- **G3 vs token LM:** true via each-family rule - family gaps arith +.7361,
  date +.1158 (both >= .10).
- **G4 health:** true - collapse effective_rank 26.8998 (>= 3.0),
  energy_fraction .9146 (>= .05), mean_cosine .0867; extraction 1.0 / .9981
  (>= .95).

## Pre-run bugfix (honest note)

The first live launch at 15:32 on pod `atomzero-jepa11` failed after 7.5 s at
the first `rolece_dense` seed-21 step with
`RuntimeError: Round11 requires residual JEPA predictor`: the residual-marker
guard in `round11_compute_loss` was checked before the `use_latent` path, so
non-latent controls (`rolece_dense`/`rolece_final`) were rejected. No training
step completed, no run JSON/model was produced, E7 was never scored, and the
pod was destroyed (~$0.01, `lium ps` empty). Fix `c7d090c5` requires the
residual marker only on the latent teacher path (`use_latent and
mode == "teacher"`) and adds regression
`test_non_latent_control_loss_does_not_require_residual_marker`. Frozen
E7/data/manifest/config/change/gates were unchanged. Contracts after fix:
**13 passed in 81.28 s** (`tests/test_jepa_applied_round11_contracts.py`).

## Interpretation and next step

The residual wiring hypothesis is rejected on frozen E7 under strict G2:
although date improved strongly, arith seed exactness remained fragile
(rolejepa .7556-.8583; two seeds nearly tied `rolece_final`), and no
frozen-eval tuning or seed selection is permitted. This is an honest NO-GO,
not a product/capability result. E7 is consumed and will not be reused.
Round12 should use a fresh E8 split plus fresh seeds 24-26 and one new frozen
change aimed at arith robustness - either the validated Round8 2-layer
predictor with weight 1.0 baseline or a separately frozen residual-line
hypothesis - with the same strict per-family G2 rule and ceiling rule.

## Artifacts / archive

- Local artifacts:
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round11_artifacts`
  (39 files, 158,756,730 bytes: 12 run JSON, 12 train logs, 12 model
  checkpoints, 3 teacher latent tensors); aggregate summary
  `research/results/jepa_applied_round11_summary.json`; driver/watch logs
  `jepa11_remote_driver.log`, `jepa11_watch.log`.
- Storage Box archive: `/atomzero-archive/2026-12-24/jepa_applied_round11_artifacts`
  via `research/archive_to_storage.py` (size-verified per file; see
  `docs/STORAGE_2026-12-24.md`).
