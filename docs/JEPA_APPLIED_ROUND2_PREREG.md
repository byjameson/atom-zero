# Pre-registration: Applied Round2 - train-only template augmentation for latent skill fallback

Frozen 2026-12-23, before any Round2 trained run and before any scoring of the
frozen Round1 eval by Round2 models, on branch `research/jepa-applied-round2`
in temp worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round2_wt`
(base commit `e218204b`, Applied Round1 NO-GO; local-only; no push).

## Motivation

Applied Round1 aggregate was NO-GO (G1/G2/G3 false): dense anchor only
.1240 arith / .0167 date exact, while its train_fit exact was 1.000 arith /
.52-.70 date vs dev .03-.08 / .01-.02 (train/dev diagnosis commit
`e218204b`). Round2 keeps the model, objective, frozen eval manifest and
compute budget identical to Round1, and changes ONLY the training data:
the 3360 frozen train rows are augmented with 10,000 deterministic
train-only synthetic rows generated from the same v24 templates.

## Frozen source files / SHAs / schema

Only these four source files plus the frozen Round1 eval manifest are inputs:

| File | SHA-256 |
| --- | --- |
| `data/skills_v24/arith_train.jsonl` | `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509` |
| `data/skills_v24/date_train.jsonl` | `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8` |
| `data/skills_v24/manifest.json` | `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf` |
| `data/chat_en_bpe8k.json` | `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339` |

Holdout/mix files are not present in this worktree and are never opened.
Frozen eval manifest is unchanged from Round1:
`research/jepa_applied_round1_eval_manifest.json` file SHA-256
`aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`,
canonical eval SHA-256
`1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`.
The same 70/15/15 stratified split (`skills_v24_train_stratified_applied_v1`,
seed 17) is used; only the `train` part (1680+1680 rows) is augmented.

## Frozen train-only augmentation (`skills_v24_train_aug_round2_v1`)

Generator: `research/skill_acquisition_v24.py` template functions
`arith_train` (a1-a8) and `date_prompt` (d1-d4, holdout=False). Prompt-only
exclusion set = normalized prompts of ALL 4800 original source rows
(train+dev+eval) so no generated prompt can duplicate any source/dev/eval
prompt. No labels from dev/eval are read or used for augmentation. Fixed seeds
and order:
- Arith: `rng = random.Random(4242)`; loop template =
  `rng.choice(("a1","a2","a3","a4","a5","a6","a7","a8"))`, call
  `v24.arith_train(template, rng)`, skip `None`/excluded/duplicate prompts,
  collect 6000 rows `arith-aug-00000..05999` with `split="train_aug"`.
- Date: `rng = random.Random(4243)`; date pool = `v24.TRAIN_DATES` +
  16 fixed extra train-only dates (`2025-01-15, 2025-02-26, 2025-03-11,
  2025-04-22, 2025-05-07, 2025-06-18, 2025-07-30, 2025-08-12, 2025-09-23,
  2025-10-05, 2025-11-16, 2025-12-28, 2027-01-09, 2027-02-20, 2027-03-04,
  2027-04-15`); loop template = `rng.choice(("d1","d2","d3","d4"))`, call
  `v24.date_prompt(template, rng, date_pool, False)`, skip excluded/duplicate
  prompts, collect 4000 rows `date-aug-00000..03999` with `split="train_aug"`.
- Frozen augmentation manifest `research/jepa_applied_round2_aug_manifest.json`
  (file SHA `91e374832351808f5c726b36035e288e9f027be744bb49814ad9098b0ea81b73`), canonical SHA
  `6ad45550570babe71b8b316148a5e80baaef53dd1cb718e47bd660bd7dede788`,
  rows SHA arith `6190901cc08d9ac1649fe6c2257f8f66d51232ef3be156e2059d9c0956a539f2`,
  date `9937d0db6fcae7aca6405abc2357761b2f18fb8113d7c738a228c78c709464ab`.
  Counts: arith 6000 unique (a1 727,a2 790,a3 768,a4 780,a5 763,a6 732,
  a7 687,a8 753); date 4000 unique (d1 1773,d2 1714,d3 256,d4 257);
  source prompt overlap 0 and dev/eval prompt overlap 0 per family.
- Training example order: original train examples as returned by Round1
  `load_split_examples` (arith then date) followed by augmented arith rows then
  augmented date rows (`total_train_rows = 3360 + 10000 = 13360`).

## Frozen script hashes

- `research/jepa_applied_round2_skill_fallback.py` `7227ea1859a9f741103e2246b92d7d6ba1b8ed3b73e268ea6a36e73ca0581e2a`
- `research/jepa_applied_round2_aggregate.py` `c0f8f2571bd3896cd957e63ae659b5c8965011cef5977886101aa3baf3421beb`
- Round1 eval code unchanged:
  `research/jepa_applied_round1_skill_fallback.py`
  `7ae6abc4819f0a8240b0f71d78dba8a71400f19654845c7ce93bde467f79bed6`.

## Frozen run config (identical model/objective to Round1 except steps)

steps=3500, batch=64, dim=96, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3, warmup=100,
min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0, ema_decay=.99,
sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher, tie_embeddings=true,
train_sampling=all_families, date_sample_fraction=.5, eval_batch=64; models
rolece_dense / rolece_final / rolejepa_final / tokenlm; seeds 0,1,2.
Dev/test pilot on frozen eval is NOT allowed; no dev-pilot grid is run because
steps=3500 is fixed now. Run order per seed: rolece_dense (save teacher
latents), rolejepa_final (load same teacher latents), rolece_final, tokenlm.
Gates G0-G4 and thresholds are unchanged from Round1 (see
`docs/JEPA_APPLIED_ROUND1_PREREG.md`): G0 integrity/leakage; G1 dense anchor
exact >= .50 per family; G2 rolejepa_final - rolece_final gap rule
(per-family >= .10 both OR combined >= .10 with each family >= -.02, ceiling
rule unchanged); G3 vs tokenlm same rule; G4 collapse health and extraction
>= .95 per family. Outcome bands unchanged. Product integration remains
blocked unless PASS.

## Commands

`python research/jepa_applied_round2_skill_fallback.py --model <m> --seed <s>
--steps 3500 --aug-arith 6000 --aug-date 4000 --data-dir data
--save-train-latents <latents> --save-model <model.pt> --out <run.json>
--device cuda` (plus `--teacher-latents <latents>` for rolejepa_final), then
`python research/jepa_applied_round2_aggregate.py --artifacts <dir> --out
research/results/jepa_applied_round2_summary.json --data-dir data`.
