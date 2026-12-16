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
