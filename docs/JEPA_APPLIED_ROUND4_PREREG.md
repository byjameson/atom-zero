# Pre-registration: Applied Round4 - dim=128 + steps=16000 latent skill fallback (same train-only augmentation)

Frozen 2026-12-23, before any Round4 trained run and before any Round4 scoring
of the frozen Round1 eval, on branch `research/jepa-applied-round4` in temp
worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round4_wt`
(base commit `36121ec9`, Applied Round3 NO-GO; local-only; no push).

## Motivation and Round3 train/dev diagnosis

Applied Round3 aggregate was NO-GO: G0/G2/G3/G4 true, **G1 false**
(`rolece_dense` frozen-eval exact arith **.6602**, date **.3408**; threshold
>= .50 per family). Non-gating train/dev diagnosis (`docs/JEPA_APPLIED_ROUND3_DIAGNOSIS.md`,
no frozen eval loaded) showed the dense anchor still underfits: dev arith
.625-.672 / date .297-.400, aug_fit arith .733-.800 / date .425-.558, train_fit
date .342-.458, and 57-68% of dev date errors are `same_month_wrong_day`
(usually 1-3 days off); training CE was still noisy/declining at step 8000.
Capacity and optimization budget are the primary lever. Round3 design note
(`docs/JEPA_ROUND4_DESIGN_2026-12-23.md` in main) selected option C1b.

## Frozen single-change specification (C1b)

Compared to Round3, **only two hyperparameters change together**:
`dim=128` (Round3 96; heads=4 -> head_dim 32) and `steps=16000` (Round3 8000).
This is a pre-registered confounded capacity+optimization option: if the
outcome is NO-GO it is recorded honestly; if PASS, attribution to capacity vs
steps is not claimed. Everything else is byte-for-byte the same frozen code,
data, augmentation manifest, eval, seeds, run order, and gates:

- Model: dim=128, heads=4, layers=2, ff=256, hidden=256, dec_hidden=256,
  max_seq=128, max_answer_tokens=12, tied embeddings; models
  `rolece_dense`, `rolejepa_final`, `rolece_final`, `tokenlm`; seeds 0,1,2.
- Training: steps=16000, batch=64, lr=2e-3, warmup=100, min_lr_ratio=.05,
  weight_decay=.01, grad_clip=1.0, ema_decay=.99, sigreg_weight=.1,
  jepa_weight=2.0, jepa_target=teacher, train_sampling=all_families,
  date_sample_fraction=.5, eval_batch=64.
- Expected params (verified from `r1.build_model` + default config):
  `rolece_dense` 1,725,952; `rolejepa_final` 1,791,872; `rolece_final`
  1,725,952; `tokenlm` 1,330,304 (1.337/1.337/1.337/1.367x Round3).
- Estimated local RTX 3050 time for 12 runs: ~9.1-10.2 hours (one job at a
  time); no remote GPU is used unless local run is impossible (local-only
  artifacts).

## Frozen source files / SHAs / schema

Only these four source files plus the frozen Round1 eval manifest are inputs:

| File | SHA-256 |
| --- | --- |
| `data/skills_v24/arith_train.jsonl` | `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509` |
| `data/skills_v24/date_train.jsonl` | `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8` |
| `data/skills_v24/manifest.json` | `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf` |
| `data/chat_en_bpe8k.json` | `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339` |

Holdout/mix files are never opened. Frozen eval manifest is unchanged from
Round1/2/3: `research/jepa_applied_round1_eval_manifest.json` file SHA-256
`aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2` (LF working
copy), canonical eval SHA-256
`1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`. The same
70/15/15 stratified split (`skills_v24_train_stratified_applied_v1`, seed 17)
is used; only the `train` part (1680+1680 rows) is augmented.

## Unchanged frozen train-only augmentation (`skills_v24_train_aug_round3_v1`)

Round4 reuses the exact Round3 augmentation bytes and generator code:
`research/jepa_applied_round4_aug_manifest.json` is byte-identical to Round3's
manifest (file SHA-256 `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`,
canonical SHA-256
`992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`), rows SHA
arith `10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274`,
date `c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473`.
Counts: 10,000 unique arith (a1-a8 1,250 each: 1,000 std + 250 ext) + 10,000
unique date (d1 4,200, d2 4,200, d3 800, d4 800; 244-date train-only pool);
total_train_rows = 3360 + 20000 = 23,360 (arith 11,680, date 11,680); zero
source/dev/eval prompt overlap.

## Frozen script hashes (LF working files)

- `research/jepa_applied_round4_skill_fallback.py`
  `fcd64eaf99e3b963f3bea0cfb6dd657e95d737269725d2607f2898e1f469198f`
- `research/jepa_applied_round4_aggregate.py`
  `ece1d6c61c1a654a59cac01b45f074a06cc65f526e22b71c2c3539dfb2acf6a0`
- `tests/test_jepa_applied_round4_contracts.py`
  `f32a07881bce969b91ed78009f420db7e7455a7acafc2cd9a42bb466b09cd8cb`
- Frozen Round1 eval code unchanged: `research/jepa_applied_round1_skill_fallback.py`
  `7ae6abc4819f0a8240b0f71d78dba8a71400f19654845c7ce93bde467f79bed6`.
- Round2 generator/aggregate unchanged:
  `research/jepa_applied_round2_skill_fallback.py`
  `7227ea1859a9f741103e2246b92d7d6ba1b8ed3b73e268ea6a36e73ca0581e2a`,
  `research/jepa_applied_round2_aggregate.py`
  `6058b9d595c5b5f708a69856306184c91044c8a3841fbbeaf3178e78aff06792`.
- Round3 generator/aggregate unchanged:
  `research/jepa_applied_round3_skill_fallback.py`
  `33ca4951613e551ac0172d06d54b7a28a1e3c9037f31498c4e1c26f7591a3de4`,
  `research/jepa_applied_round3_aggregate.py`
  `4ddb90bf0982d42ad0a335160d505cde5dbb35550c8780820657fa757375977e`.

## Gates G0-G4 and decision bands (unchanged from Round1/Round2/Round3)

Gates apply to the frozen 720-row eval (360/family), 3-seed mean unless noted;
Round4 aggregate reuses the exact Round2 `summarize_runs`/`compute_gates`
functions. Any SHA/config/leak/integrity mismatch invalidates the run -> NO-GO.

- **G0 integrity/leakage:** source file SHAs match table; split counts/quotas
  match; train/dev/eval normalized prompt/id overlap 0; eval manifest file SHA
  and canonical eval SHA match every run; Round4 config (steps=16000, dim=128,
  expected params) and augmentation manifest SHA, canonical SHA, rows SHA,
  counts, and zero source/dev/eval overlap verified from every run JSON; no
  holdout/mix file opened; teacher-latent SHA equality per seed; frozen config
  identical across arms/seeds.
- **G1 dense anchor learns:** `rolece_dense` exact **>= .50 per family** and
  extraction **>= .95 per family**.
- **G2 JEPA-specific gain (primary):** `rolejepa_final - rolece_final` exact
  **>= .10 per family**, **or** combined rule: combined mean gap **>= .10**
  and each family gap **>= -.02**. Ceiling rule: if `rolece_final` family mean
  **>= .90**, that family's G2 is uninformative -> NO-GO/INCONCLUSIVE; no eval
  tuning. If both families ceiling -> NO-GO.
- **G3 vs token LM:** `rolejepa_final - tokenlm` exact **>= .10 per family**,
  **or** combined gap **>= .10** with each family gap **>= 0**.
- **G4 health + extraction:** `rolejepa_final` collapse `effective_rank >= 3.0`,
  `energy_fraction >= .05`, extraction **>= .95 per family**. Product
  integration/safety remains blocked unless PASS; product eval is not run on
  this branch and no product code changes.

**Outcome rule (honest bands):** **PASS** if G0-G4 all true (product wiring
remains blocked until a separate product-wiring branch passes its own gate);
**PARTIAL** if G0+G1+G2 true but G3 or G4 fails (record and stop); **NO-GO**
otherwise (including G1 anchor failure, ceiling, leakage, or collapse).
Results are committed regardless of outcome; no frozen-eval tuning.

## Frozen commands

Run from worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round4_wt`
(branch `research/jepa-applied-round4`), artifacts in
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round4_artifacts`
(`<art>`; create it first). No Round4 training runs have been launched at
freeze.

Augmentation manifest regeneration (deterministic; must reproduce file SHA
`f107c02a...`):

```powershell
python research/jepa_applied_round4_skill_fallback.py --freeze-aug --data-dir data --aug-manifest research/jepa_applied_round4_aug_manifest.json
```

Per-run command template (seed s in 0,1,2; model m; pass `--teacher-latents
<art>/teacher_latents_aug_round4_s{s}.pt` for `rolejepa_final`; pass
`--save-train-latents <art>/teacher_latents_aug_round4_s{s}.pt` for
`rolece_dense`; pass `--save-model <art>/model_{m}_aug_s{s}.pt` for
rolejepa_final/rolece_final):

```powershell
python research/jepa_applied_round4_skill_fallback.py --model rolece_dense --seed 0 --steps 16000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --aug-manifest research/jepa_applied_round4_aug_manifest.json --device cuda --log-every 250 --save-train-latents <art>/teacher_latents_aug_round4_s0.pt --save-model <art>/model_rolece_dense_aug_s0.pt --out <art>/run_rolece_dense_s0.json
```

Order per seed: `rolece_dense` (save latents) -> `rolejepa_final`
(`--teacher-latents <art>/teacher_latents_aug_round4_s{s}.pt --save-model
<art>/model_rolejepa_final_aug_s{s}.pt`) -> `rolece_final` (`--save-model
<art>/model_rolece_final_aug_s{s}.pt`) -> `tokenlm`; repeat s=0,1,2.

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round4_aggregate.py --artifacts <art> --out research/results/jepa_applied_round4_summary.json --data-dir data
```

## Preparation verification (before any final run)

- `python -m py_compile research/jepa_applied_round4_skill_fallback.py
  research/jepa_applied_round4_aggregate.py
  tests/test_jepa_applied_round4_contracts.py`: passed.
- `python -m pytest tests/test_jepa_applied_round4_contracts.py -q`: 7 passed
  (deterministic generator + manifest SHAs + zero source/dev/eval overlap;
  arith std ranges match v24 + extended ranges; all 23,360 train examples
  parse with unique ids; manifest tamper rejection; frozen constants/gate
  code reuse; aggregate load_runs provenance rejection + synthetic PASS main;
  synthetic gate logic G0-G4 thresholds/bands/ceiling; frozen steps=16000,
  dim=128, round=4, expected params enforced).
- `--freeze-aug` reproduced the frozen manifest byte-identically (file SHA
  `f107c02a...`).
- No Round4 training run and no Round4 frozen-eval accuracy evaluation was run
  in preparation; `research/results/jepa_applied_round4_summary.json` and
  `docs/JEPA_APPLIED_ROUND4.md` are not created until after final runs.
