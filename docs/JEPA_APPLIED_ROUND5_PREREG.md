# Pre-registration: Applied Round5 - steps=32000 latent skill fallback (same dim=128, same train-only augmentation)

Frozen 2026-12-23 23:07, before any Round5 trained run and before any Round5
scoring of the frozen Round1 eval, on branch `research/jepa-applied-round5`
in temp worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round5_wt`
(base commit `0d3f11fa`, Applied Round4 NO-GO; local-only; no push).

## Motivation and single change vs Round4

Round4 (`docs/JEPA_APPLIED_ROUND4.md`) was NO-GO: G0/G2/G3/G4 true, **G1
false** (`rolece_dense` arith **.7574** >= .50, date **.4926** < .50 by only
.0074). G2 now passed both each-family and combined rules (gaps arith .1564,
date .1426), and every family improved strongly vs Round3 (dense .6602/.3408
-> .7574/.4926; rolejepa .6870/.4333 -> .7972/.6537; rolece_final .4472/.4472
-> .6408/.5111). Training CE was still noisy/low at step 16000 (dense last CE
.054-.078, rolece_final .131-.199), consistent with remaining optimization
headroom.

**Single frozen change vs Round4:** `steps = 32000` (Round4: 16000; 2x).
Everything else is unchanged: `dim=128`, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, batch=64, lr=2e-3 cosine schedule with warmup=100 and
min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0, ema_decay=.99,
sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher, tied embeddings,
train_sampling=all_families, date_sample_fraction=.5, eval_batch=64; models
`rolece_dense`, `rolejepa_final`, `rolece_final`, `tokenlm`; seeds 0,1,2; run
order per seed dense -> rolejepa_final -> rolece_final -> tokenlm. Expected and
verified params unchanged: `rolece_dense` 1,725,952; `rolejepa_final`
1,791,872; `rolece_final` 1,725,952; `tokenlm` 1,330,304.

## Frozen data / augmentation / eval

- Source files/SHAs unchanged: arith_train `96da686e...`, date_train
  `2a6792e6...`, skills_v24 manifest `670692cd...`, tokenizer `158f9fc2...`
  (full SHAs in Round4 prereg).
- Round5 aug manifest is byte-identical to Round3/Round4:
  `research/jepa_applied_round5_aug_manifest.json` SHA-256
  `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`
  (canonical `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`);
  rows SHA arith `10e7a462...`, date `c1afa276...`; 10,000 arith + 10,000 date
  rows, total_train_rows 23,360; zero source/dev/eval prompt overlap.
- Frozen eval manifest file SHA
  `aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`, canonical
  eval SHA `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`;
  no dev/eval tuning; holdout/mix never opened. Split version/seed unchanged.

## Frozen script hashes (LF working files)

- `research/jepa_applied_round5_skill_fallback.py`
  `74f70fe75e714278bed5b3d24e03db4cfa5fe058d2e537dedb545f96cc0ab0b0`
- `research/jepa_applied_round5_aggregate.py`
  `111f518205da9af0f8c5071d1732670db29766f51c4bc8a9249d4411618578bb`
- `tests/test_jepa_applied_round5_contracts.py`
  `7f114bfd27fd7943d60f489ce1af448d78e5a9600d2076dd820a2c19116d2fe2`
- Unchanged frozen modules: r1 `7ae6abc4...`, r2 skill `7227ea18...`, r2
  aggregate `6058b9d5...`, r3 skill `33ca4951...`, r3 aggregate `4ddb90bf...`,
  r4 skill `24bdc990...`, r4 aggregate `26b5c7cf...`.

## Compute transport

Final 12 runs execute uniformly on a Lium RTX 4090 pod (`Pytorch (Cuda + DinD)`)
using the same `--device cuda` CLI flags; artifacts (`run_<model>_s<seed>.json`
and train logs) are copied back to the prereg local artifact directory
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round5_artifacts`,
the pod is destroyed immediately and `lium ps` verified empty, then the
aggregate command runs locally on the downloaded JSONs. Same frozen code,
config, data, eval and gates; no local partial runs are used. (Transport is
explicitly frozen here, per the Round4 addendum precedent.)

## Gates G0-G4 and decision rule (unchanged)

G0 integrity/leakage: source/eval/aug SHAs, splits, zero overlap, teacher-latent
SHA equality per seed, config/params/aug provenance, no holdout/mix. G1 dense
anchor: `rolece_dense` exact >= .50 per family and extraction >= .95 per
family. G2: `rolejepa_final - rolece_final` exact >= .10 per family OR combined
>= .10 with each family >= -.02; ceiling rule rolece_final family mean >= .90.
G3: `rolejepa_final - tokenlm` >= .10 per family OR combined >= .10 with each
family >= 0. G4: rolejepa collapse effective_rank >= 3.0, energy_fraction >=
.05, extraction >= .95 per family. Outcome: PASS iff G0-G4 all true (product
wiring still blocked until separate product gate); PARTIAL if G0+G1+G2 true
but G3 or G4 fails; NO-GO otherwise. Results committed honestly regardless;
no frozen-eval tuning.

## Frozen commands

Worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round5_wt`
(branch `research/jepa-applied-round5`); artifacts
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round5_artifacts`.

Per-run template (seed s in 0,1,2; model m; `--teacher-latents
<art>/teacher_latents_aug_round5_s{s}.pt` for rolejepa_final;
`--save-train-latents <art>/teacher_latents_aug_round5_s{s}.pt` for
rolece_dense; `--save-model <art>/model_{m}_aug_s{s}.pt`):

```powershell
python research/jepa_applied_round5_skill_fallback.py --model rolece_dense --seed 0 --steps 32000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --aug-manifest research/jepa_applied_round5_aug_manifest.json --device cuda --log-every 250 --save-train-latents <art>/teacher_latents_aug_round5_s0.pt --save-model <art>/model_rolece_dense_aug_s0.pt --out <art>/run_rolece_dense_s0.json
```

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round5_aggregate.py --artifacts <art> --out research/results/jepa_applied_round5_summary.json --data-dir data
```

## Preparation verification (before any final run)

- `py_compile` ok; `pytest tests/test_jepa_applied_round5_contracts.py -q`:
  **7 passed in 30.36s** (deterministic generator/manifest SHAs/overlap;
  augmented train examples; manifest tamper rejection; frozen constants/gate
  code reuse; aggregate synthetic PASS; gate logic; steps=32000/dim=128/round=5
  enforced).
- `--freeze-aug` reproduced the frozen manifest byte-identically (SHA
  `f107c02a...`).
- No Round5 training run or Round5 frozen-eval scoring was done in preparation.
