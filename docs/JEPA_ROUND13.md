# JEPA Round13 result: real-token generated-arith predictor executor (NO-GO)

Branch `research/jepa-round13` (from Round12 NO-GO `90295a4c`), frozen
prereg/code/manifest `d64f432b` with frozen-eval family-concat fix `ad0cbce8`.
All 12 pre-registered runs completed on local RTX 3050 one at a time; every run
verified the frozen manifest SHA and canonical eval SHA
`9423248593749d475944403c648d3a18eb6bf535a13b31691b72c46727d2de12`. Summary:
`research/results/jepa_round13_summary.json`.

## Outcome

**NO-GO** - G1 true, G2 false, G3 true, G4 true. The dense per-step CE anchor
learned the real-token generated arith task well (mean exact .8122, extraction
1.0), and rolejepa_final beat the matched token LM by +.3737, but the
JEPA-specific gap over the final-CE-only control was only **+.0411**
(.4215 vs .3804), below the pre-registered >= .10 threshold. Per the frozen
outcome rule (PASS all / PARTIAL G1+G2 / NO-GO otherwise), outcome is NO-GO.
No frozen-eval tuning was performed; no product integration or capability
claim.

Task: deterministic arith-only generated source from pinned
`research/skill_acquisition_v24.py` arith_train (script SHA
`388b64bf...f462`), seed 1313, 12000 unique rows, templates a1-a8, both
multiplication operands <=9 (pilot-calibrated learnability floor); canonical
generated-source SHA `ff2ea9c5...36e7`; no skills_v24 data/mix/holdout file
opened. Deterministic stratified 70/15/15 split (8400 train / 1800 dev / 1800
eval), normalized prompt/id overlap 0, all strata covered. Frozen config:
steps=1000, batch=64, dim=96, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3, 100-step warmup +
cosine to 0.05*base, weight_decay=.01, grad_clip=1, ema_decay=.99,
sigreg_weight=.1, jepa_weight=1.0, tie_embeddings=true, seeds 0,1,2.

| model (3 seeds mean) | params total/trainable | sec/run | train CE | exact | extraction |
|---|---:|---:|---:|---:|---:|
| rolejepa_final | 2,350,880 / 1,340,256 | 174.0 | .5700 (jepa .1476, sig .0440) | .4215 | 1.000 |
| rolece_final | 1,290,752 / 1,290,752 | 133.9 | .6381 | .3804 | 1.000 |
| rolece_dense | 1,290,752 / 1,290,752 | 148.4 | .0980 | .8122 | 1.000 |
| tokenlm | 973,280 / 973,280 | 32.6 | 1.4756 | .0478 | 1.000 |

Per-seed rolejepa_final exact [.33, .5378, .3967]; rolece_final [.3539, .4239,
.3633]; rolece_dense [.7822, .8578, .7967]; tokenlm [.0589, .0428, .0417].
Collapse at eval: rolejepa_final effective_rank 4.5447, energy_fraction .6801,
mean_cosine .3189; rolece_final 3.3807 / .6301 / .3685; rolece_dense 5.5308 /
.5769 / .4215.

## Gate evaluation

- **G1** TRUE: rolece_dense exact .8122 >= .50 (pilot-calibrated floor),
  extraction 1.0 >= .95.
- **G2** FALSE: rolejepa_final - rolece_final = +.0411 < .10; ceiling not
  triggered (.3804 < .90).
- **G3** TRUE: rolejepa_final - tokenlm = +.3737 >= .10.
- **G4** TRUE: collapse effective_rank 4.5447 >= 4.0, energy_fraction .6801 >=
  .05, extraction 1.0 >= .95.

## Reading and next step

The predictor-headed JEPA objective (dedicated MLP predicting EMA target
encoder latents of gold step text) did not match the dense per-step CE anchor
(.4215 vs .8122) and gave only a small +.0411 edge over final-CE only on this
easy real-token arith task. Earlier dev pilots showed:
- direct `h_t` MSE: `.5417` dev at 2000 vs rolece `.6533`;
- predictor head jepa_weight .2: `.6550` dev at 2000 vs `.6533`;
- predictor head w1: `.6700` dev at 2000 vs `.6533`, and at 1000 steps w1
  `.3133` vs `.2117` (gap +.1016 but dense anchor `.5896`, below original .70
  floor; frozen eval at 1000 confirmed only +.0411 and dense .8122).
- `jepa_weight=5` hurt (`.4183` dev at 1250).
The JEPA latent objective here is a weak auxiliary signal relative to dense
per-step CE and does not deliver the pre-registered applied margin; Round13 is
recorded honestly as NO-GO. No product branch integration follows. Further
JEPA applied work would need a genuinely stronger latent target/architecture
(or the synthetic Round10/11 executor line kept separate), with a fresh
pre-registered split; do not tune on this frozen eval.

Artifacts: temp `jepa_round13_artifacts/run_*.json`; branch commits `d64f432b`,
`ad0cbce8`.
