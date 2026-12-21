# JEPA Round7 result: small-ring curriculum Step-JEPA latent instruction execution (NO-GO)

Branch `research/jepa-round7` (from Round6 commit `cb8871f5`, product base
`230799a8`), frozen pre-registration `docs/JEPA_ROUND7_PREREG.md` committed
`6427524c`. All 9 pre-registered runs completed on local RTX 3050 one at a
time; every run verified frozen eval SHA
`60365e12cb0fc32069198283065af106d1660f1dcbd82c3b6a1112748a5c544e` and
pre-registered config. Summary: `research/results/jepa_round7_summary.json`.

## Outcome

**NO-GO** - G1 false, G2 false, G3 false, G4 false. No integration, no
capability/ASI claim. Per the Round7 pre-registration decision (and the
recommended bound), JEPA research pauses after this round unless a genuinely
new architecture/objective is proposed.

Task: mod-8 ring, fixed ops add1/add3/times2/times3, instruction-only prompts,
curriculum depths 1 -> {1,2} -> {1,2,3} over 1000 steps, frozen 512-trace eval
slices at depths 1/2/3/4/6/8/12/16/24/32 (chance .125; frozen identity
baselines .105-.143, last-operand .136-.193).

| model (3 seeds mean) | params | sec/run | d1 | d2 | d3 | d4 | d6 | d8 | d12 | d16 | d24 | d32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| asjepa | 102,664 total / 84,936 trainable | 83.6 | .3653 | .1829 | .1647 | .1784 | .1693 | .1647 | .1582 | .1595 | .1614 | .1752 |
| recce | 84,936 | 66.7 | .3639 | .1842 | .1530 | .1660 | .1667 | .1556 | .1426 | .1432 | .1374 | .1641 |
| tokenlm | 93,256 | 87.9 | 1.000 | 1.000 | .6061 | .1647 | .1380 | .1419 | .1341 | .1348 | .1218 | .1178 |

## Gate evaluation

- **G1 (in-distribution)** false: asjepa depth-3 .1647 < .85 and recce .1530
  < .85.
- **G2 (extrapolation)** false: asjepa depth-16 .1595 < .80, depth-32 .1752
  < .70.
- **G3 (JEPA-specific)** false: asjepa - recce at depth 16 = +.0163 < .10 and
  at depth 32 = +.0111 < .10.
- **G4 (vs token LM)** false: asjepa depth-16 .1595 < tokenlm .1348+.20;
  depth-32 .1752 < .1178+.20.

Collapse at depth 32: asjepa effective_rank 6.07, energy .0447, mean_cosine
.969; recce effective_rank 4.50, energy .1798, mean_cosine .819.

## Observations and next step

TokenLM learned shallow traces perfectly in-distribution (depth1/2 = 1.000,
depth3 .606) then fell to near chance at unseen depth4+, showing the task
itself is learnable and the prompt format is not broken. Both recurrent models
stayed near chance at every depth and nearly identical to each other (asjepa
and recce differ by <.02), so the recurrent latent architecture failed to
acquire even shallow state tracking under the frozen lr1e-3/1000-step budget.
A post-hoc lr=3e-3 exploratory seed0 pair was run to check whether this is
learning-rate limited; see addendum below. Regardless, the pre-registered
Round7 gates are false and Round7 is recorded as a failed experiment. The
dense-retrieval JEPA NO-GO (`docs/JEPA.md`) remains unchanged; lexical/BM25
stays primary.

## Post-hoc exploratory addendum (not gating; recorded after outcome)

Seed 0 `recce` and `asjepa` with `lr=3e-3` (all other settings frozen:
mod-8, curriculum, 1000 steps) were also run (74.7 s / 99.4 s) and gave the same
near-chance accuracies (recce depth1 .3867, depth3 .1523, depth16 .1484,
depth32 .1641; asjepa .3887/.1699/.1484/.1641) with CE ~1.63-1.64. The failure
is therefore not lr-limited for this recurrent architecture; TokenLM's
in-distribution depth1/2=1.000 shows the task/prompt format is learnable.
JEPA research is paused per the Round7 bound; reopen only with a genuinely new
architecture/objective and a separate pre-registered applied gate.
