# JEPA Round10 result: fixed-depth sparse supervision (PASS)

Branch `research/jepa-round10` (from Round9 `fdc68fbc`), frozen prereg
`docs/JEPA_ROUND10_PREREG.md` committed `45f8e299`. All 12 pre-registered runs
completed on local RTX 3050 one at a time; every run verified frozen eval SHA
`3306516007357d82436da43ea667a3043ab10fc7ceed4ef0da8ec1d221887059` and prereg
config (`steps=500`, `batch=64`, `train_depth=4`, `schedule=fixed_depth`).
Summary: `research/results/jepa_round10_summary.json`.

## Outcome

**PASS** - G1 true, G2 true, G3 true, G4 true. This is the first
pre-registered JEPA-specific win on this synthetic role-slot task family:
with mixed-depth curriculum removed (fixed depth-4 training only, 500 steps),
final-CE + JEPA latent MSE + SIGReg (`rolejepa_final`) reached ~1.0 across
depths 1..32, while the identical architecture trained with final CE only
(`rolece_final`) stayed at .8965 (d4), .8379 (d16), .8040 (d32). The
pre-registered >=.10 gaps were met at all three gated depths. No product
integration, capability or ASI claim follows from this synthetic result; a
separate applied gate on frozen real-task data is still required.

Task: mod-8 ring, ops add1/add3/times2/times3, fixed-depth training (every
training trace depth 4, batch 64, 500 steps, fresh traces per seed); frozen
eval 512 traces/depth depths 1,2,3,4,6,8,12,16,24,32 (eval seed 20261225).

| model (3 seeds mean) | params total/trainable | sec/run | d1 | d2 | d3 | d4 | d6 | d8 | d12 | d16 | d24 | d32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rolejepa_final | 88,840 / 88,328 | 42.5 | .9902 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | .9967 | .9980 | .9987 |
| rolece_final | 88,328 / 88,328 | 27.3 | .7337 | .9030 | .8978 | .8965 | .8568 | .8672 | .8477 | .8379 | .8223 | .8040 |
| rolece_dense | 88,328 / 88,328 | 32.6 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | .9993 | .9993 | 1.000 |
| tokenlm | 93,256 / 93,256 | 78.5 | .2129 | .1986 | .2207 | .3600 | .1341 | .1289 | .1198 | .1315 | .1179 | .1289 |

Collapse at depth32 (3-seed mean): rolejepa_final effective_rank 6.46,
energy_fraction .9140, mean_cosine .0862; rolece_final 6.75 / .9514 / .0481;
rolece_dense 7.05 / .9814 / .0186; tokenlm not applicable.

## Gate evaluation

- **G1** TRUE: rolejepa_final d4 1.0000 >= .85 AND rolece_dense d4 1.0000
  >= .85.
- **G2** TRUE: rolejepa_final d16 .9967 >= .80, d32 .9987 >= .60 AND
  rolece_dense d16 .9993 >= .80.
- **G3** TRUE: rolejepa_final - rolece_final = +.1035 at d4, +.1588 at d16,
  +.1947 at d32; each >= .10.
- **G4** TRUE: rolejepa_final d16 .9967 >= tokenlm .1315 + .20 = .3315 and
  d32 .9987 >= .1289 + .20 = .3289.

## Reading and next step

With fixed depth-4 training and only one final-answer label per trace, the
final-CE-only recurrent control learned slowly and partially (~.80-.90), while
adding JEPA latent prediction against EMA state targets (plus SIGReg) for all
valid steps closed the gap to ~.997-.999 and extrapolated to depth 32. This is
evidence that the latent predictive objective causally improves sparse-budget
learning/extrapolation for this executor, not merely matching dense CE.

Next JEPA path (Round11, pre-registered before trained runs): test whether the
latent predictive advantage survives a harder distribution/task shift and/or
an applied branch comparison — e.g. lower step budget (250), deeper fixed
training depth (8), and a held-out compositional op/amount split — and only
then consider a separately compared JEPA-powered Atom Zero branch. No product
integration or capability claim from Round10 PASS alone.
