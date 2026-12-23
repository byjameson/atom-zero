# JEPA Applied Round1 — learned latent skill fallback (NO-GO)

Date: 2026-12-23. Branch `research/jepa-applied-round1` (worktree
`jepa_applied_round1_wt`, prereg commit `6f183386`, base `03f0681c`).
All 12 pre-registered final runs completed on local RTX 3050; frozen 720-row
train-derived eval (360/family) scored once per run; no eval tuning.

## Frozen inputs / integrity

- Source rows: `data/skills_v24/arith_train.jsonl`
  `96da686e...` (2400 rows), `date_train.jsonl` `2a6792e6...` (2400 rows),
  `manifest.json` `670692cd...`, tokenizer `chat_en_bpe8k.json` `158f9fc2...`.
  Holdout/mix files were removed from the worktree and never opened.
- Split `skills_v24_train_stratified_applied_v1` seed 17 (70/15/15 per
  family/template): arith 1680/360/360, date 1680/360/360 (train/dev/eval).
- Eval manifest SHA `aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`;
  canonical eval SHA
  `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`.
- Config: steps=2500, batch=64, dim=96, heads=4, layers=2, ff=256, hidden=256,
  dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3,
  warmup=100, min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0,
  ema_decay=.99, sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher,
  tie_embeddings=true, seeds 0,1,2; params rolece_dense/rolece_final
  1,290,752, rolejepa_final 1,340,256, tokenlm 973,280.
- G0 integrity: **true** (`problems: []`; teacher-latent SHA per seed matched
  between rolece_dense save and rolejepa_final load; frozen config identical;
  eval rows/templates consistent).

## Aggregate result: NO-GO

| Model | arith exact | date exact | arith extraction | date extraction |
| --- | ---: | ---: | ---: | ---: |
| rolejepa_final | .0935 | .0176 | .9519 | .9620 |
| rolece_final | .0213 | .0250 | .9204 | .9667 |
| rolece_dense | .1240 | .0167 | .9731 | .9898 |
| tokenlm | .0046 | .0129 | .9306 | .9880 |

Per-seed rolejepa_final arith .1083/.0944/.0778, date .0111/.0167/.0250;
rolece_final arith .0222/.0250/.0167, date .0250/.0250/.0250;
rolece_dense arith .1194/.1333/.1194, date .0250/.0111/.0139.

Gates (pre-registered thresholds):

- **G0 integrity/leakage: TRUE**.
- **G1 dense anchor learns: FALSE** (need exact >= .50 per family; got
  .1240 arith / .0167 date; dense extraction >= .95 ok).
- **G2 JEPA-specific gain: FALSE** (family gaps arith +.0722, date -.0074;
  combined +.0324 < .10; ceiling rule not triggered).
- **G3 vs token LM: FALSE** (family gaps arith +.0889, date +.0047; combined
  +.0468 < .10; each-family rule not met).
- **G4 health: TRUE** (collapse effective_rank 26.364 >= 3.0, energy_fraction
  .8897 >= .05, extraction >= .95 per family).

**Outcome: NO-GO.** G1 dense anchor is far below threshold, so the frozen
config does not learn the real `skills_v24` split even with dense per-step
supervision; G2/G3 gaps are also below threshold. No product integration is
justified; `src/atomzero` remains unchanged.

Trivial baselines on the frozen eval: majority arith 0.0194 (answer "56"),
majority date 0.0139 (2026-07-24); copy-first/last prompt integer 0.0;
copy prompt date 0.0.

## Simulated product evaluation (`product_eval.json`, CPU)

- `deterministic_tool_noninterference`: router matrix 29/29; deterministic
  probes unchanged; base/safety/format probes fallback invocations 0/20;
  720 eval rows deterministic-unhandled, route mismatches 0, prompt-only
  masked-step mismatches 0 -> `noninterference_ok: true`.
- Product metrics match run rows (run_row_mismatches 0 except rolejepa date
  seed1 = 1 and rolece_final date seeds0/1 = 2 each out of 360; fallback_exact
  per family equals aggregate values; extraction .9519/.9611 rolejepa,
  .9204/.9630 rolece_final).
- **Latency budget: FAILED** (`latency_ok: false`): CPU median/p95 for tiny
  executor exceeded pre-registered median <= 50 ms and p95 <= 150 ms
  (rolejepa_final mean median 53.3 ms / mean p95 376.3 ms; rolece_final mean
  median 55.9 ms / p95 482.9 ms); per-seed delta rule also failed for seed 2
  (+119.1% median, +116.6% p95). Deterministic tool path itself is ~0.023 ms
  median, so the budget miss is from the CPU tiny-model fallback path
  (Python/torch per-call overhead) on this machine.
- `product_checks.all_ok: false`; `integrity_ok: false` (latency budget
  problem recorded). Secondary holdout50 hook stayed disabled/non-gating.

## Train-only diagnosis (hypothesis, non-gating)

The 1.3M model trained 2500 steps (~95 epochs over 1680 fixed train rows per
family) reached final train CE 0.158 but only .124/.017 exact on the frozen
eval even for dense, whereas Round16's generated 6000-row/family stream
reached .8855/.7615 dense. The split distributions (train vs dev number/day
ranges, template quotas) are balanced, and the truncated real prompts require
multi-digit arithmetic/date operations; the likely failure is overfitting to a
small fixed train set with limited generalization capacity/budget, not eval
leakage or config drift. Round17 should re-pre-register on a train-only
diagnosis basis (e.g., larger/on-the-fly train-only data augmentation or a
narrower task) before any product integration attempt.

## Artifacts

- `jepa_applied_round1_artifacts/` (12 run JSONs, logs, teacher latents,
  model checkpoints, `product_eval.json`, `product_eval.log`).
- `research/results/jepa_applied_round1_summary.json` (committed on branch).
- Pre-registration: `docs/JEPA_APPLIED_ROUND1_PREREG.md`.
- No capability/ASI claim; result is a NO-GO recorded in full.

## Train/dev overfitting diagnosis (non-gating, completed)

Script `research/jepa_applied_round1_train_dev_diag.py` (commit `bc018a12`)
evaluated the saved Round1 checkpoints on the deterministic train-derived dev
split (360/family) and a balanced train_fit sample (120/family); the frozen
eval split was not loaded. Result JSON:
`research/results/jepa_applied_round1_train_dev_diag.json`.

| Model | train_fit exact arith/date | dev exact arith/date | dev extraction arith/date |
| --- | --- | --- | --- |
| rolejepa_final (mean 3 seeds) | **1.0000 / 0.7000** | 0.0824 / 0.0213 | 0.9518 / 0.9685 |
| rolece_final (mean 3 seeds) | **1.0000 / 0.5194** | 0.0278 / 0.0120 | 0.9195 / 0.9778 |

Per-seed train_fit date for rolejepa_final 0.5417/0.8167/0.7417; rolece_final
0.3833/0.6583/0.5167. The models memorize seen train rows (arith 100% exact)
but do not generalize to unseen dev rows (arith ~3-8%, date ~1-2%), confirming
the small fixed train set (1680 rows/family, 2500 steps) overfitting hypothesis
for Round17. Dev is train-derived and non-gating; frozen eval numbers remain
the only gate.
