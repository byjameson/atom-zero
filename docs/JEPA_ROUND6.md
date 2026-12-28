# JEPA Round6 result: recurrent Step-JEPA latent instruction execution (NO-GO)

Branch `research/jepa-round6`, base commit `230799a8`, frozen pre-registration
`docs/JEPA_ROUND6_PREREG.md` (commit `8395581f`). All 9 pre-registered runs
completed on the local RTX 3050 (one job at a time); frozen eval suite SHA
`1281d111ff8892184c0b72746cc15d8f879313271a3efed2e182fe86cfe27fd4` matched in
every run, configs matched pre-registration, and no run used any other data.
Summary artifact: `research/results/jepa_round6_summary.json`.

## Outcome

**NO-GO** - all four pre-registered gates failed (G1 false, G2 false, G3 false,
G4 false). No integration, no capability/ASI claim.

Task: instruction-only execution on a 32-state ring (`start S` + `step add/times
A` instructions + `query`; intermediate states and answer never in prompt),
trained on depths 2..6, evaluated on frozen 512-trace slices at depths
4/6/8/12/16/24/32. Chance = 0.03125; frozen identity/last-operand baselines
were 0.02-0.04 / 0.05-0.10.

| model (seeds mean) | params | sec/run | d4 | d6 | d8 | d12 | d16 | d24 | d32 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| asjepa (JEPA latent MSE+SIGReg) | 107,296 total / 88,032 trainable | 219.5 | .1133 | .1035 | .0938 | .1113 | .1113 | .1055 | .1113 |
| recce (same arch, dense CE only) | 88,032 | 171.9 | .1133 | .1035 | .0938 | .1113 | .1113 | .1055 | .1113 |
| tokenlm (causal transformer) | 96,352 | 249.9 | .1914 | .1621 | .0462 | .0527 | .0397 | .0397 | .0371 |

Per-seed values were identical for asjepa/recce at every depth (all seeds
predict one class); tokenlm per-seed range at depth 32 was .0293-.0469.

## Gate evaluation

- **G1 (in-distribution)** false: depth-6 asjepa mean .1035 < .80 (and vs recce
  difference 0 within tolerance).
- **G2 (latent-objective extrapolation)** false: depth-16 .1113 < .50, depth-32
  .1113 < .40, asjepa - recce at depth 32 = 0.0 < .10.
- **G3 (vs token LM)** false: depth-16 .1113 < .0397+.20, depth-32 .1113 <
  .0371+.20 (tokenlm is near chance beyond depth 6; asjepa never beats it by
  the required margin at long depths because both stay near chance; at depth 4/6
  tokenlm is higher).
- **G4 (non-collapse)** false: asjepa depth-32 collapse mean effective_rank
  10.0787 (>=8) but energy_fraction 0.0148 < 0.05 and mean_cosine 0.9865.

Observed asjepa/recce accuracy at each depth exactly equals the majority-class
frequency of the frozen eval labels (state 0: .1133/.1035/.0938/.1113/.1113/
.1055/.1113), i.e. both recurrent models collapsed to the output prior and did
not map inputs to answers; final training CE was ~3.13-3.22 vs marginal
entropy ~3.28-3.33. TokenLM learned a partial in-distribution signal (depth 4
.1914, depth 6 .1621) and fell to chance from depth 8.

## Post-hoc diagnostic (not pre-registered, not gating)

On CPU, a small `recce` model (dim 32, batch 16 fixed traces depth 2-4) reached
train-batch exact accuracy 1.0 (CE 3.741 -> 0.023) in 120 steps, so the
architecture and loss can fit traces. Training on fresh random batches for
1500 steps at lr 1e-3 did not learn the mapping; the failure is an
optimization/budget/signal issue for this frozen configuration, not an
implementation crash. Param note: prereg text listed recce 88,097 (pre-halting
head removal smoke); actual runs are 88,032 trainable for both recurrent models
(no gate uses this count).

## Decision and next step

Round6 is recorded as a failed pre-registered experiment on this branch. Do not
integrate or claim progress from it. Before another pre-registered Round7, run
a clearly-labeled exploratory diagnosis of optimization (higher lr, longer
training, curriculum, and train-batch accuracy on fresh samples) for the same
architecture, or choose a different objective; the dense retrieval JEPA NO-GO
remains unchanged.

## Post-hoc exploratory addendum (not gating; recorded after outcome)

After the frozen gate outcome, seed 0 `recce` and `asjepa` were retrained with
`lr=3e-3` (all other settings unchanged: 1500 steps, batch 64, dim 64) to test
whether the optimization failure was lr-limited:

| model (seed 0, lr 3e-3) | sec | final CE parts | accuracies d4..d32 | collapse (eff rank / energy) |
|---|---:|---|---|---|
| recce | 170.0 | CE 3.171 | same constant-majority (.1133/.1035/.0938/.1113/.1113/.1055/.1113) | 11.63 / 0.079 |
| asjepa | 243.0 | CE 3.192, JEPA .958, SIGReg .057 | same constant-majority | 8.75 / 0.167 |

Higher lr also failed to learn the input mapping; this does not change the
NO-GO and points to needing a different training signal/curriculum/capacity
before another pre-registered attempt.

A further 300-step CPU diagnostic (recce, lr 3e-3) showed only step 1
partially moving (CE 3.56 -> 2.83, accuracy .047 -> .141 on 256 fresh traces)
while steps 2-6 stayed at the marginal CE (~3.3-3.4), indicating the first
transition is weakly learnable but compositional state tracking is not being
acquired at this scale; the fixed-batch overfit result above confirms no
implementation crash.
