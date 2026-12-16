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
| lm, 4000 steps, 2 seeds | 0.2959 | 0.0537 | 0.0595 |
| jepa, step decoder, SIGReg, 4000 steps, 2 seeds | 0.1220 | 0.0547 | 0.0391 |
| jepa, step decoder, VICReg, 4000 steps, 2 seeds | 0.2676 | 0.0605 | 0.0527 |

Reading: the step decoder is essential for JEPA (chance to 0.15), but token
cross-entropy is still stronger on this task and both models are at chance
beyond the training depth. The JEPA run is also slower (209 s vs 162 s). This
is one synthetic task with one or two seeds, not a verdict on JEPA; the
StepJEPA recipe additionally relies on step-segmented traces, multi-step
self-rollouts and adaptive halting, which are not implemented here yet.

### Regularizer ablation

JEPA with the step decoder, 4000 steps, one seed unless noted, only the
anti-collapse mechanism changes:

| Regularizer | depth 4 | depth 8 | depth 12 |
|---|---:|---:|---:|
| none (SIGReg weight 0) | 0.1172 | 0.0566 | 0.0625 |
| SIGReg 0.1 | 0.1484 | 0.0469 | 0.0645 |
| SIGReg 0.5 | 0.0762 | 0.0703 | 0.0527 |
| VICReg, 1 seed | 0.3691 | 0.0586 | 0.0566 |
| VICReg, 2 seeds | 0.2676 | 0.0605 | 0.0527 |
| EMA target encoder, no regularizer, 4 seeds | 0.2959 | 0.0649 | 0.0625 |

An EMA target encoder (I-JEPA/V-JEPA style, `--target ema`) is the strongest
single mechanism: 0.2959 over four seeds (range 0.2480-0.3340), exactly matching
the LM's 0.2959 over two seeds without passing it, at the cost of an extra
frozen copy of the trunk (about 14.2M parameters that are never trained).
VICReg is the best *regularizer* without that extra copy (0.2676 over two
seeds). Every model stays at chance beyond the training depth, and seed
variance is large, so more seeds are needed before any ranking is read into
this.

### Depth generalization

With fixed-depth training (depth 4), both models score exactly 0.0 at depth 5:
they lock onto the training length rather than learning length-general
dynamics. Training on mixed depths 2-6 removes that exact-zero cliff but costs
in-distribution accuracy after 4000 steps: LM drops from 0.3066 to 0.0508 and
EMA JEPA from 0.3340 to 0.0605 at depth 4, with everything near chance at
depths 5, 6 and 8. Longer training would be needed to tell whether mixed-depth
data helps or just dilutes the budget.

### Predictor capacity

Two predictor layers (16.2M parameters instead of 14.4M) lower EMA-JEPA depth-4
accuracy to 0.1719 from 0.3340 at one seed: a stronger predictor did not help
on this task.

### Closed-loop rollout

`rollout_latents` (in `src/atomzero/jepa.py`) feeds the predictor's own
predictions back as prefix, the StepJEPA-style remedy for exposure bias. JEPA
with the step decoder, 4000 steps, one seed: depth 4 falls from 0.1484 (no
rollout) to 0.0762 with two detached rollout passes, and to 0.0469 when the
gradients flow through both passes end to end. Rollout does not help at this
scale; a lower learning rate or a stronger predictor may be needed before it
does.

## Next steps

1. Add a small causal LM backbone and step-segmented traces, then replicate a
   minimal StepJEPA transition loss with a step decoder.
2. Measure depth extrapolation on a synthetic multi-step task (train 3-4
   steps, test 6-8) with a matched no-JEPA control.
3. Keep the gate loop (`cava_selfmaint`) separate: it measures self-maintenance
   edits, not JEPA research progress.

## Platonic Reasoning (Balestriero and LeCun, 2026)

Sources: arXiv:2611.41696 and github.com/galilai-group/platonic-reasoning.

The paper asks how a language model can reason about a modality (EEG,
histopathology, physics simulations) that has almost no paired text. The
recipe needs four ingredients: a frozen encoder of the modality (the
*anchor*), unpaired text about the modality, a generalist language model and a
few pairs. It proves the anchor bounds how well any text encoder can align with
it, and that every anchor admits a *Platonic JEPA* reaching that bound, trained
on text alone with *Platonic views* found by Platonic View Search. Their
109M-parameter Platonic JEPA, trained on Wikipedia alone, aligns with DINOv2
better than language models up to 284B parameters. One linear map, fitted on
about ten pairs, is the only component that ever sees a pair; a text decoder
or an in-context reasoner then reads the mapped vector. With 10 pairs they
report 66.2 on blind physics questions versus at most 51.3 for Qwen3.8 and
Gemma 4 fine-tuned on the same pairs.

What it teaches this project: a JEPA trained on text alone is a useful
alignment target, the few paired examples only fit a linear map, and choosing
good views is part of the method. `fit_linear_map` in `src/atomzero/jepa.py` is
the first local ingredient of that recipe.

## EgoExoWM (Goswami et al., 2026)

Source: arXiv:2612.13857, raktimgg.github.io/egoexowm-website.

A world model that factorizes the system into an agent (*ego*) and an
environment (*exo*). The agent's motion is low-dimensional and often has known
analytical dynamics, so EgoExoWM rolls the agent forward with an analytical ego
model and learns only the agent-environment interaction, conditioned on the
intended agent states. On OGBench Cube and Scene it beats strong world-model
baselines by 13 points on average with about a third of their predictor
parameters (2.02M and 6.30M predictors), and it adapts to controller changes
without retraining.

What it teaches this project: do not spend learned capacity on dynamics you
can compute exactly; keep the learned model for the interaction. That is the
same reason the gate harness keeps its deterministic checks separate from the
model under test.

## The JEPA landscape (2026)

Grouped by what each family changes:

- **Core latent-prediction backbones:** I-JEPA (masked image blocks),
  V-JEPA / V-JEPA 2 / V-JEPA 2.1 (video, action-conditioned planning),
  MC-JEPA (motion + content), CNN-JEPA, C-JEPA, Causal-JEPA (object-level
  masks, counterfactuals), DSeq-JEPA.
- **Language and multimodal:** LLM-JEPA (a latent JEPA objective next to
  next-token prediction), VL-JEPA (predicts text embeddings, decodes
  selectively), JEPA-T, TI-JEPA, BERT-JEPA, U-JEPA, TextCond-JEPA.
- **Sequential, control and embodied world models:** DINO-WM, LeWM (15M,
  SIGReg), INTACT (search-free intent-to-action), H-JEPA (hierarchy),
  FlexiWorld, EgoExoWM (agent/environment factorization), seq-JEPA, ACT-JEPA,
  TS-JEPA.
- **Domain-specific:** ECG-JEPA, Signal-JEPA, HEP-JEPA, Audio-JEPA, Stem-JEPA,
  3D-JEPA, Point-JEPA, SAR-JEPA.
- **Reasoning:** StepJEPA (step-level latent reasoning in language models),
  Platonic Reasoning (text JEPA aligned to a frozen modality anchor).
- **Anti-collapse and theory:** EMA + stop-gradient (BYOL/I-JEPA), VICReg,
  SIGReg (LeJEPA), Var-JEPA (variational KL), Sub-JEPA, VISReg, Weak-SIGReg,
  SPHERE-JEPA, SADL (supply-demand mechanism), CWM (counterfactual residual
  reuse).

## Our JEPA design

What a JEPA for Atom Zero should be, given this machine:

1. **Text-first and step-level.** Language is the product surface, so the unit
   of prediction is a logical step encoded as K latent slots (StepJEPA), not a
   pixel patch.
2. **Small.** 14M-50M parameters, trainable on the RTX 3050 in minutes; the
   comparison in `research/jepa_vs_lm.py` is the current yardstick.
3. **Explicit anti-collapse.** SIGReg and the VICReg variance/covariance terms
   are both implemented (`sigreg`, `vicreg_terms`) and selectable in the
   comparison with `--regularizer {sigreg,vicreg,none}`; a SADL-style
   one-sided regularizer is the natural next addition, with a collapse metric
   reported for every run.
4. **Deterministic, testable modules.** Everything lives in
   `src/atomzero/jepa.py` with unit tests; no hidden heuristics.
5. **Honest evaluation.** Equal-budget token-LM and no-JEPA controls, several
   seeds, depth extrapolation, and no capability claim from a single run. The
   first comparison is negative; that is the starting point, not the verdict.

## Sources

- LeCun, 2022, *A Path Towards Autonomous Machine Intelligence*.
- Assran et al., 2023, arXiv:2301.08243 (I-JEPA).
- Bardes et al., 2024, arXiv:2404.08471 (V-JEPA); V-JEPA 2, arXiv:2506.09985.
- Balestriero and LeCun, 2025, arXiv:2511.08544 (LeJEPA, SIGReg).
- Elshabrawy, Utiyama, Aji, 2026, arXiv:2611.40377 (StepJEPA; v3, 9 Dec 2026).
- Balestriero and LeCun, 2026, arXiv:2611.41696 (Platonic Reasoning).
- Goswami, Krishnamurthy, Rabbat, Khorrami, LeCun, 2026, arXiv:2612.13857
  (EgoExoWM).
