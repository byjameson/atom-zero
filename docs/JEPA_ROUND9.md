# JEPA Round9 result: final-answer supervision only (PARTIAL)

Branch `research/jepa-round9` (from Round8 `91bf8d49`), frozen prereg
`docs/JEPA_ROUND9_PREREG.md` committed `dbedae39`. All 12 pre-registered runs
completed on local RTX 3050 one at a time; every run verified frozen eval SHA
`1440db3eadc8e6f3a89426c2a13cf54381a1bfd3059b72de2df04e8c15cb63e5` and prereg
config. Summary: `research/results/jepa_round9_summary.json`.

## Outcome

**PARTIAL** - G1 true, G2 true, G4 true, G3 false. Same pattern as Round8:
role-slot recurrent architecture solves depth extrapolation to 32 perfectly
with JEPA latent objective; dense-CE-only/final-only role controls score
~.995-.999 so the pre-registered >=.10 JEPA gap is not met. No integration, no
capability/ASI claim.

Task: mod-8 ring, ops add1/add3/times2/times3, curriculum depths 1 -> 1-2 ->
1-3 over 1000 steps; frozen eval 512 traces/depth depths 1..32 (new seed
20261224). Supervision differs: rolejepa_final = final-answer CE only + JEPA
latent MSE over all valid steps + SIGReg; rolece_final = final-answer CE only;
rolece_dense = dense per-step state CE anchor; tokenlm = final-answer CE.

| model (3 seeds mean) | params total/trainable | sec/run | d1 | d2 | d3 | d4 | d6 | d8 | d12 | d16 | d24 | d32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rolejepa_final | 88,840 / 88,328 | 50.6 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| rolece_final | 88,328 / 88,328 | 39.8 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | .9967 | .9987 | .9987 | .9987 |
| rolece_dense | 88,328 / 88,328 | 40.3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | .9954 | .9961 | .9967 | .9980 |
| tokenlm | 93,256 / 93,256 | 102.6 | 1.000 | 1.000 | .5644 | .1660 | .1667 | .1335 | .1172 | .1237 | .1172 | .1159 |

Collapse at depth32: rolejepa_final effective_rank 6.43, energy .868,
mean_cosine .129; rolece_final 7.99 / .980 / .020; rolece_dense 8.11 / .972 /
.027.

## Gate evaluation

- **G1** TRUE: rolejepa_final d3 1.0 >= .85, rolece_dense d3 1.0 >= .85.
- **G2** TRUE: rolejepa_final d16 1.0 >= .80, d32 1.0 >= .60; rolece_dense
  d16 .9961 >= .80.
- **G3** FALSE: rolejepa_final - rolece_final at d16 = +.0013 < .10, d32 =
  +.0013 < .10.
- **G4** TRUE: rolejepa_final d16 1.0 >= tokenlm .1237+.20 = .3237; d32
  1.0 >= .3159.

## Reading and next step

Even final-answer CE only still solved the task for role-slot recurrence because
the depth curriculum trains depth 1, 2 and 3 traces whose final answers
effectively supervise state values after steps 1, 2 and 3; recurrence shares a
single cell across steps. JEPA latent prediction again matches/slightly exceeds
rolece_final (1.0 vs .9987) but the gap is far below .10. To isolate JEPA's
latent target contribution, Round10 should remove the curriculum (fixed-depth
training, e.g., depth 4, so only one final label per trace) and compare
rolejepa vs rolece final-only under that sparse supervision. Do not integrate
or claim capability from Round9 PARTIAL.
