# JEPA spike: joint-embedding prediction on this machine

Status 2026-12-16: first research spike on branch `research/jepa-spike`. This is
a local experiment, not a capability claim and not part of the gate tally.

## What JEPA is

A Joint-Embedding Predictive Architecture predicts the *representation* of a
target from the representation of a context instead of reconstructing the
input (LeCun, 2022). Three parts:

- a **context encoder** that embeds the visible part;
- a **target encoder** that embeds the full input (the targets);
- a **predictor** that maps context embeddings to the target location.

The loss is an L2 distance in embedding space; no pixel or token decoder is
involved. The failure mode is representation collapse (both encoders output a
constant), handled either by an EMA target encoder plus stop-gradient
(I-JEPA, V-JEPA) or by an isotropic-Gaussian regularizer, SIGReg (LeJEPA).

Published instantiations:

| Model | Domain | Note |
|---|---|---|
| I-JEPA (Assran et al., 2023) | images | context block predicts masked target blocks |
| V-JEPA / V-JEPA 2 (Bardes et al., 2024; 2025) | video | latent video prediction and planning |
| LeJEPA (Balestriero and LeCun, 2025) | general | SIGReg replaces EMA anti-collapse |
| StepJEPA (Elshabrawy et al., 2026) | language | step-level latent reasoning, 19M-164M |

### StepJEPA

StepJEPA (arXiv:2611.40377, v3 of 9 Dec 2026) compresses each logical reasoning
step into a block of K latent vectors and trains one causal transformer to
predict the next step's latents with a JEPA transition loss, plus SIGReg on
both targets and predictions, a step decoder, and a halting head, with under 1%
extra parameters over the backbone. It reports that a 19M model solves
deductive logic from random initialization where explicit chain-of-thought and
latent-CoT baselines stay at chance, that depth generalization scales with
capacity (19M to 1B), and that removing only the JEPA loss collapses autonomous
rollouts. Its compact scales are exactly the scales this machine can train.

## What this machine can do

- Local RTX 3050 (6 GB) plus CPU: small encoders and predictors, batch sizes of
  tens, sequences of a few hundred tokens. The probe below runs in seconds.
- Not feasible here: large-scale JEPA pretraining (ViT-Hundreds, million-hour
  video), or serving a 14B model for gate runs (measured ~2.97 tokens/s).
- StepJEPA-style training needs step-segmented traces. The repo has none yet,
  so the first step is the building blocks and a synthetic transition task.

## Spike contents

- `src/atomzero/jepa.py`
  - `StepEncoder`: attention-pools a step's token states into K
    layer-normalized slots.
  - `LatentPredictor`: causal transformer over prior slots; block `t` predicts
    block `t + 1`.
  - `jepa_loss`: MSE to a stopped target.
  - `ema_update`: EMA target-encoder update.
  - `sigreg`: sketched isotropic Gaussian regularization (Epps-Pulley
    statistic over random projections).
- `tests/test_jepa.py`: shapes, causality, stop-gradient, EMA, SIGReg
  collapse penalty and determinism.
- `research/jepa_probe.py`: a toy 8-state permutation `s -> (3s + 1) % 8`.
  Steps are 3-token blocks; the predictor must forecast the next block's
  latents. Nearest-target accuracy is compared with an identity baseline.

## Probe result

`python research/jepa_probe.py --steps 400` on the local RTX 3050:

```json
{"device": "cuda", "steps": 400, "final_loss": 0.006,
 "jepa_accuracy": 1.0, "identity_accuracy": 0.0,
 "target_std": 1.0411, "seconds": 3.24}
```

The predictor learns the latent transition (1.00) while copying the previous
latent fails (0.00), and SIGReg keeps the target latents spread out
(`target_std` 1.04), so this is not a collapsed solution.

## First equal-budget comparison: JEPA vs token LM

`research/jepa_vs_lm.py` trains two ~14.2M-parameter models (parameter gap
about 1%) on identical batches for identical steps. Both share a causal
transformer trunk over `[s0, o1, ..., oT]` and the same final readout; the only
difference is the auxiliary objective:

- `lm`: per-step cross-entropy on the state token;
- `jepa`: MSE from the predictor to the stopped next-step representation,
  SIGReg, and (optionally) a step decoder that maps predicted latents back to
  state tokens.

Task: compose affine maps on a 32-state ring, train at depth 4, evaluate exact
final-state accuracy at depths 4, 8 and 12 (chance is 1/32 = 0.031).

| Setting | depth 4 | depth 8 | depth 12 |
|---|---:|---:|---:|
| lm, 1500 steps, 2 seeds | 0.2617 | 0.0635 | 0.0645 |
| jepa, no decoder, 1500 steps, 2 seeds | 0.0566 | 0.0703 | 0.0537 |
| lm, 4000 steps, 1 seed | 0.3711 | 0.0664 | 0.0527 |
| jepa, step decoder, 4000 steps, 1 seed | 0.1484 | 0.0469 | 0.0645 |

Reading: the step decoder is essential for JEPA (chance to 0.15), but token
cross-entropy is still stronger on this task and both models are at chance
beyond the training depth. The JEPA run is also slower (209 s vs 162 s). This
is one synthetic task with one or two seeds, not a verdict on JEPA; the
StepJEPA recipe additionally relies on step-segmented traces, multi-step
self-rollouts and adaptive halting, which are not implemented here yet.

## Next steps

1. Add a small causal LM backbone and step-segmented traces, then replicate a
   minimal StepJEPA transition loss with a step decoder.
2. Measure depth extrapolation on a synthetic multi-step task (train 3-4
   steps, test 6-8) with a matched no-JEPA control.
3. Keep the gate loop (`cava_selfmaint`) separate: it measures self-maintenance
   edits, not JEPA research progress.

## Sources

- LeCun, 2022, *A Path Towards Autonomous Machine Intelligence*.
- Assran et al., 2023, arXiv:2301.08243 (I-JEPA).
- Bardes et al., 2024, arXiv:2404.08471 (V-JEPA); V-JEPA 2, arXiv:2506.09985.
- Balestriero and LeCun, 2025, arXiv:2511.08544 (LeJEPA, SIGReg).
- Elshabrawy, Utiyama, Aji, 2026, arXiv:2611.40377 (StepJEPA).
