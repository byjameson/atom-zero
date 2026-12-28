# JEPA Round8 result: role-slot recurrent latent executor (PARTIAL)

Branch `research/jepa-round8` (from Round7 commit `9b81af16`, product base
`230799a8`), frozen prereg `docs/JEPA_ROUND8_PREREG.md` committed `5515b209`.
All 9 pre-registered runs completed on local RTX 3050 one at a time; every run
verified frozen eval SHA
`bd5b9879d85481ced1c70cea32ccb470bc70c23b8281a90b29c109959bde4180` and prereg
config. Summary artifact: `research/results/jepa_round8_summary.json`.

## Outcome

**PARTIAL** - G1 true, G2 true, G4 true, G3 false. First non-negative gate on
the JEPA research branch after Round6/7 NO-GO. No product integration and no
capability/ASI claim: this is a synthetic architecture result; JEPA latent loss
is not causally required at this scale.

Task: mod-8 ring, ops add1/add3/times2/times3, prompt only start + instruction
sentences + query (no intermediate states/answers), depth curriculum 1 -> 1-2
-> 1-3 over 1000 steps, frozen eval 512 traces/depth at depths 1..32 (chance
0.125; identity/last-operand baselines low in summary).

| model (3 seeds mean) | params total/trainable | sec/run | d1 | d2 | d3 | d4 | d6 | d8 | d12 | d16 | d24 | d32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rolejepa (role cell + EMA JEPA + SIGReg) | 88,840 / 88,328 | 53.1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| rolece (same arch, dense CE only) | 88,328 / 88,328 | 40.9 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | .9974 | .9974 | .9967 | .9922 | .9954 |
| tokenlm (causal token transformer) | 93,256 / 93,256 | 86.4 | 1.000 | 1.000 | .5775 | .1634 | .1478 | .1191 | .1204 | .1315 | .1146 | .1237 |

Per-seed rolejepa depth16 `[1.0, 1.0, 1.0]`, depth32 `[1.0, 1.0, 1.0]`;
rolece depth16 `[.9941, .998, .998]`, depth32 `[.9883, 1.0, .998]`.
Collapse at depth32: rolejepa effective_rank 6.41, energy .866, mean_cosine
.132; rolece 8.10, energy .972, mean_cosine .028.

## Gate evaluation

- **G1 in-distribution** TRUE: rolejepa d3 1.0 >= .85, rolece d3 1.0 >= .85.
- **G2 extrapolation** TRUE: rolejepa d16 1.0 >= .80, d32 1.0 >= .60.
- **G3 JEPA-specific gap** FALSE: rolejepa - rolece at d16 = +.0033 < .10 and
  at d32 = +.0046 < .10.
- **G4 vs tokenlm** TRUE: rolejepa d16 1.0 >= .3315, d32 1.0 >= .3237.

## Reading

The architecture change (explicit role embeddings for start value/op/amount + a
residual MLP recurrent cell) fixed the Round7 learning failure: both role
models learn depth 1-3 and extrapolate to depth 32 (over 10x training max)
perfectly/near-perfectly, while the equal-budget token LM collapses to chance
beyond depth 3. The JEPA latent target (EMA copy of the amount embedding) +
SIGReg trained cleanly (losses ~.002/.003/.02, no collapse) and reached 100%
on all depths/seeds, slightly above `rolece` (.995-.997 at deep depths), but
the pre-registered gap threshold was not met. Per the prereg decision this is
**PARTIAL**: role-slot recurrent architecture is validated; the JEPA objective
contribution is not established on this task. The dense-retrieval JEPA NO-GO
(`docs/JEPA.md`) remains unchanged.

## Next step

Continue JEPA with a new objective/task where latent prediction is expected to
matter (e.g., missing/noisy intermediate observations, unsupervised long-horizon
latent rollouts, or applying the role-slot latent executor to a harder
reasoning/tool task), and compare against matched `rolece`/token controls under
fresh frozen gates. Do not integrate or claim capability from Round8 PARTIAL.
