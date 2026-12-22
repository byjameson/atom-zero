# JEPA Round16 result: multi-family arith+date dense-teacher latent JEPA (PASS)

Branch `research/jepa-round16` (from Round15 `2ce1d204`), frozen prereg/code/
manifest `4782a758`. All 12 pre-registered runs completed on local RTX 3050;
every run verified the frozen manifest SHA and canonical eval SHA
`13e3d71fb2468935bf998b7b57fdba821e741dce93058f1acd2d0b70bfe592e4`. Summary:
`research/results/jepa_round16_summary.json`.

## Outcome

**PASS** - G1, G2, G3 and G4 all true (G2/G3 via the pre-registered combined
rule because date per-family gaps are below .10). On the frozen 900-row eval
split per family, seeds 0-2 mean:

| model | arith exact | date exact | arith extraction | date extraction |
|---|---:|---:|---:|---:|
| rolejepa_final | **.9141** | **.8037** | .9996 | .9911 |
| rolece_final | .6408 | .7215 | .9985 | .9926 |
| rolece_dense | .8855 | .7615 | .9996 | .9967 |
| tokenlm | .0504 | .7067 | .9982 | .9930 |

JEPA-specific gaps: arith **+.2733**, date **+.0822**, combined **+.1777**
(vs rolece_final); vs tokenlm: arith +.8637, date +.0970, combined +.4804.
Dense teacher anchor reached .8855/.7615. `rolejepa_final` collapse mean:
effective_rank 19.0853, energy_fraction .8952, mean_cosine .1042.
Per-seed exact: rolejepa_final arith [.8889,.9356,.9178], date
[.8033,.8044,.8033]; rolece_final arith [.6367,.6800,.6056], date
[.7211,.7267,.7167]; rolece_dense arith [.8700,.9022,.8844], date
[.7656,.7800,.7389]; tokenlm arith [.0378,.0556,.0578], date
[.6911,.7267,.7022]. Teacher-latent SHA matched dense per seed (aggregate
verified).

## Task / frozen calibration (honest caveats)

Generated multi-family source from pinned `research/skill_acquisition_v24.py`
(seed 1616): 6000 unique arith rows (a1-a8, max factor 9) + 6000 unique date
rows (d1-d4, holdout=False); stratified 70/15/15 split v4 seed16 -> 4200
train / 900 dev / 900 eval per family; overlap 0, strata matched. Date source
was pilot-calibrated to an 80/20 mixture of same-month and cross-month dates
over an expanded 228-date train-domain pool because raw TRAIN_DATES lacked
6000 unique prompts and natural full-range date arithmetic was not learnable
at default budget; steps calibrated from 1000 to **3000** (all models);
tokenizer max_seq=128 / max_answer_tokens=12 fit both families unchanged.
No skills_v24 data/mix/holdout files were opened; no eval tuning.

## Gate evaluation

- **G1** TRUE: rolece_dense exact .8855/.7615 >= .50 per family; extraction
  .9996/.9967 >= .95.
- **G2** TRUE via combined rule: combined gap +.1777 >= .10 and each family
  >= -.02 (arith +.2733, date +.0822); ceiling not triggered (.6408/.7215).
- **G3** TRUE via combined rule: combined gap +.4804 >= .10 and each family
  >= 0 (arith +.8637, date +.0970).
- **G4** TRUE: effective_rank 19.0853 >= 3.0, energy_fraction .8952 >= .05,
  extraction .9996/.9911 >= .95.

## Reading and next step

Dense-teacher latent JEPA now shows JEPA-specific gains on generated real-token
arith (R14 +.2322, R15 +.2419), and transfers to a two-family arith+date
executor with combined gap +.1777; date individually gives a positive but
smaller gap (+.0822) and tokenlm is strong on date (.7067), so the combined
rule was decisive as pre-registered. This is still a tiny 1.34M-param model on
generated tasks; no product integration or capability claim without a separate
applied gate. Next: applied design (`docs/JEPA_APPLIED_DESIGN_2026-12-23.md`)
proposes `research/jepa-applied-round1` as a small learned latent skill
fallback on existing train-derived skill splits, frozen before runs.
