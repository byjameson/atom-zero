# JEPA Applied Round10 result: NO-GO (3-layer predictor, fresh E6)

Date: 2026-12-24. Branch `research/jepa-applied-round10` (local-only, no
push). Prereg: `docs/JEPA_APPLIED_ROUND10_PREREG.md` frozen at commit
`e223d4e4` (parent `b1d9a7d0`, Applied Round8 PASS). Summary:
`research/results/jepa_applied_round10_summary.json` (SHA-256
`1cb50ff3af2c65d8456fa7c0563c42e0cbb8ace8db609d1d0003bc13f5443283`).

## Outcome

**NO-GO.** Gates G0/G1/G3/G4 are true; **G2 is false**. Strict G2 requires
`rolejepa_final - rolece_final >= .10` on both arith and date:
arith gap **+.0278** (< .10), date gap **+.1666** (>= .10), combined gap
+.0972. Ceiling not triggered (`rolece_final` family means < .90). The single
frozen change (3-layer JEPA predictor, 131,712 params instead of 2-layer
65,920; aux weight 1.0 unchanged) did not improve the JEPA-specific arith
gap; `rolejepa_final` arith fell from Round8's .8028 to .7491 while
`rolece_final` arith rose from .6630 to .7213. E6 is consumed; no tuning.

## Frozen setup (unchanged from prereg)

- One change vs Round8: `rolejepa_final` JEPA predictor 2-layer (65,920
  params) -> **3-layer** (`Linear 128->256->256->256->128`, 131,712 params;
  `jepa_predictor_layers=3`); everything else frozen (same-step teacher,
  `jepa_aux_nonfinal_weight=1.0`, `jepa_weight=2.0`, sigreg .1, steps=32000,
  dim=128, layers=2, ff=256, hidden=256, dec_hidden=256, batch=64, lr=2e-3
  cosine warmup=100 min_lr_ratio=.05, wd=.01, clip=1.0, ema=.99, tied
  embeddings, all-family training, date fraction .5, eval_batch=64, same
  Round5 train augmentation manifest).
- Fresh frozen E6 eval: split `skills_v24_applied_round10_eval_v1`, seed
  20261229, 720 rows (360 arith + 360 date); manifest file SHA-256
  `44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389`,
  canonical eval SHA `4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608`;
  zero overlap with source/aug/legacy/E1-E5; deterministic audit 0/720,
  route mismatches 0.
- Seeds **18, 19, 20**; all 12 final runs on Lium RTX 4090 pod
  `atomzero-jepa10` (node lunar-comet-da, $0.30/h); 39 artifacts
  (159,549,590 bytes: 12 run JSON, 12 train logs, 12 model checkpoints,
  3 teacher latent tensors). Pod destroyed 14:50 local; `lium ps` empty.
- Prereg contracts: 11 passed in 80.40s before any final run. G0 integrity
  true, problems [].

## Final metrics (exact means across seeds 18-20)

| Model | Params | Arith exact | Date exact | Extraction a/d | Sec mean |
|---|---:|---|---|---|---:|
| `rolece_dense` | 1,725,952 | .7176 [.7639, .6611, .7278] | .5926 [.5750, .5917, .6111] | 1.0000 / .9954 | 595.7 |
| `rolejepa_final` | 1,857,664 | .7491 [.7778, .6944, .7750] | .8259 [.7528, .9278, .7972] | .9991 / 1.0000 | 676.3 |
| `rolece_final` | 1,725,952 | .7213 [.7000, .7056, .7583] | .6593 [.7528, .6056, .6194] | .9991 / .9944 | 599.5 |
| `tokenlm` | 1,330,304 | .0555 [.0472, .0972, .0222] | .7398 [.7417, .7611, .7167] | .9870 / .9898 | 124.3 |

## Gates

- **G0 integrity/leakage:** true (`integrity_ok: true`, problems []; manifest/
  source/aug/E1-E5 SHAs, zero overlaps, deterministic audit, teacher-latent
  SHA equality, config `jepa_predictor_layers=3`, params rolejepa_final
  1,857,664, all 12 runs present).
- **G1 dense anchor:** true — `rolece_dense` .7176 arith / .5926 date
  (>= .50), extraction 1.0 / .9954 (>= .95).
- **G2 JEPA-specific gain (strict, each-family):** **false** —
  `rolejepa_final - rolece_final`: arith **+.0278** (per seed +.0778, -.0112,
  +.0167), date **+.1666** (per seed 0.0, +.3222, +.1778), combined +.0972;
  each-family rule false, combined rule false, ceiling not triggered.
- **G3 vs token LM:** true via combined rule — family gaps arith +.6936,
  date +.0861 (< .10 each), combined gap +.3898 (>= .10; both families >= 0).
- **G4 health:** true — collapse effective_rank 28.2985 (>= 3.0),
  energy_fraction .9147 (>= .05), mean_cosine .0861; extraction .9991 /
  1.0 (>= .95).

## Interpretation and next step

- Outcome acceptable and honestly recorded: the capacity hypothesis is
  rejected on frozen E6. The validated objective/weight 1.0 baseline remains
  Round8 (2-layer predictor, E4 strict G2 +.1398/+.2527). No frozen-eval
  tuning; E6 consumed; no task/branch reuse.
- Seed spread is large (`rolejepa_final` arith .6944-.7778, `rolece_final`
  arith .7000-.7583; date rolejepa .7528-.9278), so arith seed robustness
  remains the central issue. Round11 should revert the predictor to 2 layers
  and make a new single frozen change aimed at arith seed robustness on a
  fresh E7 split + fresh seeds 21-23, with the same strict G2 rule. No
  product wiring, capability, or ASI claim; `src/atomzero` untouched.

## Artifacts / archive

- Local artifacts:
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round10_artifacts`
  (39 files, 159,549,590 bytes: 12 run JSON, 12 train logs, 12 model
  checkpoints, 3 teacher latent tensors), remote driver log
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa10_remote_driver.log`.
- Storage Box archive: `/atomzero-archive/2026-12-24/jepa_applied_round10_artifacts`
  via `research/archive_to_storage.py` (size-verified per file; see
  `docs/STORAGE_2026-12-24.md`).
