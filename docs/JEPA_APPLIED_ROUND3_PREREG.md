# Pre-registration: Applied Round3 - broader train-only augmentation + longer training for latent skill fallback

Frozen 2026-12-23, before any Round3 trained run and before any scoring of the
frozen Round1 eval by Round3 models, on branch `research/jepa-applied-round3`
in temp worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round3_wt`
(base commit `64cd82c8`, Applied Round2 NO-GO; local-only; no push).

## Motivation and Round2 train/dev diagnosis

Applied Round2 aggregate was NO-GO: G0/G2/G3/G4 true, **G1 false**
(`rolece_dense` frozen-eval exact arith **.4231**, date **.1195**; threshold
>= .50 per family). G2 passed via combined rule (gaps arith .1972, date .0842,
combined .1408), so G1 (dense anchor learnability) is the only failing gate.

Non-gating train/dev diagnosis was run on the saved Round2 checkpoints
(`model_*_aug_s0.pt`; dev + balanced original/augmented train samples only,
frozen eval never loaded in diagnosis; script kept in temp, not committed):

| checkpoint (seed 0) | dev arith | dev date | train_fit arith | train_fit date | aug_fit arith | aug_fit date |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `rolece_dense_aug_s0` | .3944 | .1861 | .6250 | .2667 | .5667 | .2167 |
| `rolejepa_final_aug_s0` | .2389 | .2750 | .3917 | .3917 | .4083 | .3250 |
| `rolece_final_aug_s0` | .1778 | .1417 | .2917 | .2833 | .2917 | .2417 |

Findings:
- The dense anchor is **not** saturating train rows (train_fit .625 arith /
  .267 date, well below Round1's 1.000/.52-.70), i.e. with 13,360 train rows
  and 3,500 steps the model is data/step-limited rather than purely
  memorizing; both original train and augmented train accuracy remain low.
- Date errors on dev are overwhelmingly day-precision errors: for
  `rolece_dense_aug_s0`, 272/360 errors are `same_month_wrong_day`, 21 are
  `same_year_wrong_month`, 67 exact; many predictions are off by only 1-3
  days (e.g. 84 days after 2026-05-04 -> 2026-07-26 vs 2026-07-27). By
  template dense date exact: d1 .220, d2 .145, d3 .172, d4 .241; by operation:
  days-after .220 (33/150), days-before .145 (22/152), add-weeks .172 (5/29),
  subtract-weeks .241 (7/29).
- Round2 arith dense exact per template ranged from .3116 (a3) to .5303 (a6);
  arith also needs broader coverage/longer training to clear .50 per family.
- Round2 date augmentation under-covered d3/d4 (only 256/257 rows vs 1773/1714
  for d1/d2 because template was chosen uniformly at random) and used only a
  28-date pool (12 TRAIN_DATES + 16 extras). Round16's train/dev calibration
  also showed natural full-range date arithmetic is hard at 3,000-6,000 steps
  (natural date dev .1989 at 3,000 and .3478 at 6,000), so Round3 increases
  date template/pool diversity and training steps without changing the model,
  objective, frozen eval, or thresholds.

## Frozen source files / SHAs / schema

Only these four source files plus the frozen Round1 eval manifest are inputs:

| File | SHA-256 |
| --- | --- |
| `data/skills_v24/arith_train.jsonl` | `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509` |
| `data/skills_v24/date_train.jsonl` | `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8` |
| `data/skills_v24/manifest.json` | `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf` |
| `data/chat_en_bpe8k.json` | `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339` |

Holdout/mix files are never opened. Frozen eval manifest is unchanged from
Round1/Round2: `research/jepa_applied_round1_eval_manifest.json` file SHA-256
`aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2` (LF working
copy), canonical eval SHA-256
`1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`. The same
70/15/15 stratified split (`skills_v24_train_stratified_applied_v1`, seed 17)
is used; only the `train` part (1680+1680 rows) is augmented.

## Frozen train-only augmentation (`skills_v24_train_aug_round3_v1`)

Generator: `research/jepa_applied_round3_skill_fallback.py`; deterministic,
one independent `random.Random(seed)` per template/stream. Prompt-only
exclusion set = normalized prompts of ALL 4800 original source rows
(train+dev+eval, both families); generated prompts are also globally unique
across both families and buckets. No labels from dev/eval are read or used.

- **Arith, 10,000 rows** (`arith-aug-00000..09999`), templates a1-a8 each
  balanced at 1,250 rows = 1,000 std + 250 ext:
  - std bucket (8,000 rows): seeds `5242 + template_index` (a1..a8 ->
    5242..5249), operand ranges a=4..24, b=3..19, c=2..40 (identical to
    `v24.arith_train`, verified by test for the same RNG state).
  - ext bucket (2,000 rows): seeds `5252 + template_index` (a1..a8 ->
    5252..5259), extended operand/difficulty ranges a=4..30, b=3..24,
    c=2..60; same v24 prompt/trace templates; skip value <= 0.
  - Each row has `bucket` = `std`/`ext`, `split="train_aug"`.
- **Date, 10,000 rows** (`date-aug-00000..09999`), explicit template quotas:
  d1 4,200 / d2 4,200 / d3 800 / d4 800 (~42/42/8/8, matching the frozen
  source/eval template proportions while increasing d3/d4 ~3.1x over Round2).
  Seeds `5260 + template_index` (d1..d4 -> 5260..5263). Date pool =
  `TRAIN_DATES` month-days across 19 non-leap years
  (2003, 2005, 2006, 2007, 2009, 2010, 2011, 2013, 2014, 2015, 2017, 2018,
  2019, 2021, 2022, 2023, 2025, 2026, 2027) = 228 dates, plus the 16 Round2
  extra train dates = **244 dates** (disjoint from `HOLDOUT_DATES` 2029).
  Rows use pinned `v24.date_prompt(template, rng, pool, holdout=False)` with
  natural offset ranges (days 2..120, weeks 1..16); `bucket="natural"`,
  `split="train_aug"`.
- Frozen augmentation manifest
  `research/jepa_applied_round3_aug_manifest.json`: file SHA-256
  `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`,
  canonical SHA-256
  `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`,
  rows SHA arith
  `10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274`,
  date `c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473`.
  Counts: arith 10,000 unique (each a1-a8 1,250; std 1,000/template, ext
  250/template); date 10,000 unique (d1 4,200, d2 4,200, d3 800, d4 800);
  source prompt overlap 0 and dev/eval prompt overlap 0 per family.
- Training example order: original train examples as returned by Round1
  `load_split_examples` (arith then date) followed by augmented arith rows then
  augmented date rows (`total_train_rows = 3360 + 20000 = 23360`; arith
  11,680, date 11,680). No train/eval prompt overlap (0).

## Frozen script hashes (LF working files)

- `research/jepa_applied_round3_skill_fallback.py`
  `33ca4951613e551ac0172d06d54b7a28a1e3c9037f31498c4e1c26f7591a3de4`
- `research/jepa_applied_round3_aggregate.py`
  `4ddb90bf0982d42ad0a335160d505cde5dbb35550c8780820657fa757375977e`
- `tests/test_jepa_applied_round3_contracts.py`
  `91a4f0eea82946ca1149d98071c33db0bb8de63de8c885cb0a1d7e8d54b61b58`
- Frozen Round1 eval code unchanged (per Round1 prereg):
  `research/jepa_applied_round1_skill_fallback.py`
  `7ae6abc4819f0a8240b0f71d78dba8a71400f19654845c7ce93bde467f79bed6`.
- Round2 generator/aggregate unchanged:
  `research/jepa_applied_round2_skill_fallback.py`
  `7227ea1859a9f741103e2246b92d7d6ba1b8ed3b73e268ea6a36e73ca0581e2a`,
  `research/jepa_applied_round2_aggregate.py`
  `c0f8f2571bd3896cd957e63ae659b5c8965011cef5977886101aa3baf3421beb`.

## Frozen run config (identical model/objective/sampling to Round2 except steps)

steps=**8000** (Round2: 3500; 2.29x), batch=64, dim=96, heads=4, layers=2,
ff=256, hidden=256, dec_hidden=256, max_seq=128, max_answer_tokens=12,
lr=2e-3, warmup=100, min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0,
ema_decay=.99, sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher,
tie_embeddings=true, train_sampling=all_families, date_sample_fraction=.5,
eval_batch=64; models rolece_dense / rolece_final / rolejepa_final / tokenlm;
seeds 0,1,2. Expected params unchanged: rolece_dense 1,290,752;
rolejepa_final 1,340,256; rolece_final 1,290,752; tokenlm 973,280.
Dev/test pilot on frozen eval is NOT allowed; no dev-pilot grid is run
because steps=8000 and augmentation are frozen now. Run order per seed:
rolece_dense (save teacher latents), rolejepa_final (load same teacher
latents), rolece_final, tokenlm. Estimated total local RTX 3050 time for all
12 runs is ~4.4-5.5 hours (Round2 was ~1.9 hours); one job at a time.

## Gates G0-G4 and decision bands (unchanged from Round1/Round2)

Gates apply to the frozen 720-row eval (360/family), 3-seed mean unless noted;
Round3 aggregate reuses the exact Round2 `summarize_runs`/`compute_gates`
functions. Any SHA/config/leak/integrity mismatch invalidates the run -> NO-GO.

- **G0 integrity/leakage:** source file SHAs match table; split counts/quotas
  match; train/dev/eval normalized prompt/id overlap 0; eval manifest file SHA
  and canonical eval SHA match every run; Round3 augmentation manifest SHA,
  canonical SHA, rows SHA, counts, and zero source/dev/eval overlap verified
  from every run JSON; no holdout/mix file opened; teacher-latent SHA equality
  per seed; frozen config identical across arms/seeds; per-family row
  counts/templates consistent.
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
  `energy_fraction >= .05`, extraction **>= .95 per family**. (Product
  integration/safety remains blocked unless PASS; product eval is not run on
  this branch and no product code changes.)

**Outcome rule (honest bands):** **PASS** if G0-G4 all true (product wiring
remains blocked until a separate product-wiring branch passes its own gate);
**PARTIAL** if G0+G1+G2 true but G3 or G4 fails (record and stop); **NO-GO**
otherwise (including G1 anchor failure, ceiling, leakage, or collapse).
Results are committed regardless of outcome; no frozen-eval tuning. If G1
fails again, record NO-GO honestly and do not launch Round4 on eval-driven
tweaks.

## Frozen commands

Run from worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round3_wt`
(branch `research/jepa-applied-round3`), artifacts in
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round3_artifacts`
(`<art>`; create it first). No Round3 training runs have been launched at
freeze.

Augmentation manifest regeneration (deterministic; must reproduce file SHA
`f107c02a...`):

```powershell
python research/jepa_applied_round3_skill_fallback.py --freeze-aug --data-dir data --aug-manifest research/jepa_applied_round3_aug_manifest.json
```

Per-run command template (seed s in 0,1,2; model m; pass `--teacher-latents
<art>/teacher_latents_aug_round3_s{s}.pt` for `rolejepa_final`; pass
`--save-train-latents <art>/teacher_latents_aug_round3_s{s}.pt` for
`rolece_dense`; pass `--save-model <art>/model_{m}_aug_s{s}.pt` for
rolejepa_final/rolece_final):

```powershell
python research/jepa_applied_round3_skill_fallback.py --model rolece_dense --seed 0 --steps 8000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --aug-manifest research/jepa_applied_round3_aug_manifest.json --device cuda --log-every 250 --save-train-latents <art>/teacher_latents_aug_round3_s0.pt --save-model <art>/model_rolece_dense_aug_s0.pt --out <art>/run_rolece_dense_s0.json
```

Order per seed: `rolece_dense` (save latents) -> `rolejepa_final`
(`--teacher-latents <art>/teacher_latents_aug_round3_s{s}.pt --save-model
<art>/model_rolejepa_final_aug_s{s}.pt`) -> `rolece_final` (`--save-model
<art>/model_rolece_final_aug_s{s}.pt`) -> `tokenlm`; repeat s=0,1,2.

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round3_aggregate.py --artifacts <art> --out research/results/jepa_applied_round3_summary.json --data-dir data
```

## Preparation verification (before any final run)

- `python -m py_compile research/jepa_applied_round3_skill_fallback.py
  research/jepa_applied_round3_aggregate.py
  tests/test_jepa_applied_round3_contracts.py`: passed.
- `python -m pytest tests/test_jepa_applied_round3_contracts.py -q`: 7 passed
  (deterministic generator + manifest SHAs + zero source/dev/eval overlap;
  arith std ranges match v24 + extended ranges; all 23,360 train examples
  parse with unique ids; manifest tamper rejection; frozen constants/gate
  code reuse; aggregate load_runs provenance rejection + synthetic PASS main;
  synthetic gate logic G0-G4 thresholds/bands/ceiling).
- `--freeze-aug` reproduced the frozen manifest byte-identically (file SHA
  `f107c02a...`).
- No Round3 training run and no Round3 frozen-eval accuracy evaluation was run
  in preparation; `research/results/jepa_applied_round3_summary.json` and
  `docs/JEPA_APPLIED_ROUND3.md` are not created until after final runs.
