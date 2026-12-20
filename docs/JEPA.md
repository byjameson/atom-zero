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
data helps or just dilutes the budget. Positional jitter (the StepJEPA
anti-shortcut trick) is worse still at this budget: with the halting auxiliary
and positional embeddings, depth-4 accuracy collapses to 0.0664 and depth 5
stays 0.0. The strongest configuration (VICReg + EMA + halting) reaches 1.000 at
depth 4 in one seed yet still scores exactly 0.0 at depth 5 and chance (0.0293)
at depth 6: better in-distribution fitting does not buy length generalization.

### Predictor capacity

Two predictor layers (16.2M parameters instead of 14.4M) lower EMA-JEPA depth-4
accuracy to 0.1719 from 0.3340 at one seed: a stronger predictor did not help
on this task.

### Halting auxiliary and matched controls

Adding a halting head (BCE target at the last step) raised EMA-JEPA depth-4
accuracy from 0.3340 to 0.6699 (seed 0) and 0.8867 (seed 1); with the halt loss
weight set to 0 the same code returns exactly 0.3340, and adding positional
embeddings gives 0.875 (seed 0). The tempting reading is that latent reasoning
suddenly works - but the same halting auxiliary on the token LM raises it from
0.3066 to **0.8418** (seed 0, `cot_accuracy` 0.8047). With matched auxiliary
losses the two objectives are at parity again. The jump came from the extra
supervised objective (and the information it injects into the trunk), not from
latent prediction. This is a cautionary result about comparing models with
unmatched heads.

Combining VICReg with the EMA target and the halting auxiliary reaches
**0.9541** at depth 4 over two seeds. The matched controls matter: the token LM
with the same halting auxiliary scores 0.8418 (one seed), and adding the same
VICReg terms to it gives **0.6211** over two seeds - VICReg does not help the
LM, while it is the strongest regularizer for JEPA. With both halting and
VICReg in place, the JEPA objective (0.9541) leads the token objective (0.6211)
on this task. At depth 4 the halting head always picks the last position, so
the halted accuracy equals the answer accuracy; beyond depth 4 it halts at
step 5 regardless (0.086 and 0.055). This is one synthetic task with two seeds,
so it motivates more work rather than a general claim.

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

### Newest directions (Dec 2026)

- **Preference optimization in latent space:** JEPO (arXiv:2612.21055) trains a
  VL-JEPA predictor with a margin preference loss against a frozen Y-Encoder,
  improving alignment from 58.5 to 66.6 while keeping grounding.
- **Feature suppression:** temporal-discrimination and difficulty-prediction
  auxiliaries (arXiv:2612.16728) keep JEPAs from discarding hard-to-predict but
  relevant features.
- **Stochastic latents:** S-JEPA (arXiv:2611.09302) turns the predictor's
  latent variable into a proper posterior/prior pair; Var-JEPA
  (arXiv:2603.20111) recasts JEPA as an ELBO without ad-hoc regularizers.
- **World-model control:** Drift-JEPA (arXiv:2612.22331) trains against its own
  autoregressive drift; Mid-JEPA (arXiv:2612.03235) decomposes goals at
  temporal midpoints; SphereShift-JEPA (arXiv:2612.24306) shifts masks toward
  hard regions; JEPA4R (arXiv:2611.19771) plans over 4D point clouds.
- **Symbolic bridge:** Symbolic-JEPA (ACM TIST 2026) uses JEPA-style masked
  span prediction for natural-language to first-order-logic conversion.
- **Indexes to read next:** github.com/AbdelStark/awesome-jepa,
  github.com/AI-in-Transportation-Lab/awesome-jepa (426 papers),
  github.com/Linwei-Chen/jepa-research-atlas.

What this tells us: the field's open axes are the target-encoder update
(EMA/stop-gradient vs regularizer), the conditioning variable (deterministic vs
stochastic), the hierarchy, and the evaluation protocol. Our spike touches the
first two and has honest controls; it does not touch hierarchy or stochastic
latents yet.

## Recurrent JEPA generalizes in depth

`research/jepa_recurrent.py` applies the same cell recurrently, one operation
at a time (`z_t = cell(z_{t-1}, op_t)`), which is length-invariant by
construction. With 1.73M parameters, trained only at depth 4 for 3000 steps
(104 s on the RTX 3050), the answer readout scores **1.00 at depths 4, 5, 6, 8,
12 and 16** in two runs; a third run of the same configuration gave 0.994 at
depth 8, 0.883 at 12 and 0.787 at 16 (GPU kernels are not fully
deterministic). Every run is far above chance (0.031), so the one-pass
architecture, not the JEPA objective, was the depth bottleneck.

The result survives scaling once the optimizer is tuned: at 3.87M parameters
the default recipe (lr 1e-3, 3000 steps) is at chance (0.0449 at depth 4), but
lr 5e-4 for 6000 steps gives **1.00 at depths 4, 8 and 16** (233 s). At 13.2M
the untuned recipe and lr 5e-4 for 6000 steps are chance, but lr 2e-4 for 8000
steps gives **1.00 at depths 4, 8 and 16** (684 s): reproducible at 1.7M, 4M
and 13M once the optimizer is tuned.

The generalization has a range: at 1.7M the same model scores 1.00 at depth 16
(4x the training depth), 0.5918 at depth 32 (8x) and 0.0723 at depth 64 (16x),
so it is exact to 4x, partial to 8x and gone at 16x as rollout error
compounds. Three seeds (0, 1, 2) all reach 1.00 at depths 4, 8 and 16, so the
4x result is not a seed accident.

Multi-token step blocks (`--step-tokens 2`, each operation encoded as its
a-component and b-component tokens) still solve the training depth (1.00) but
extrapolate less: 0.5371 at depth 8 and 0.0645 at depth 16 (one seed). The
one-token step remains the stronger design for depth generalization.

Whether the 4x range is relative to the training depth is now testable and
positive: training at depth 8 needs a longer schedule (20,000 steps at lr 3e-4,
1275 s) but then scores **1.00 at depths 8, 16 and 32**. The exact range scales
with the training depth rather than being fixed at 16 steps.

A stochastic-latent variant (Gaussian NLL instead of MSE, S-JEPA-style,
1.86M parameters) scores 0.0723 at depth 4 after 3000 steps, far below the
deterministic 1.00: the probabilistic objective did not reproduce the result
with this recipe.

The halting head does not generalize on the affine task: it stops at step 4
for every depth, because its target ("last step") is length-based. Switching to
absorbing-zero maps (`--absorbing`) makes the target state-based: the halt step
then matches the true first terminal step (or the last step when no terminal
occurs) for **99.8% / 99.2% / 99.0%** of examples at depths 4 / 8 / 16, and the
halt step grows with depth (3.87 to 12.75). The halted answer equals the final
answer at every depth. The remaining caveat is that these maps make long
sequences easier (the answer is often 0), so the answer accuracy (0.32 at
depth 4 rising to 0.83 at 16) is not a clean generalization measure - but the
halting criterion itself clearly transfers.

## First text-level probe

`research/jepa_text_probe.py` treats sentences from `docs/*.md` as steps and
compares a sentence-level JEPA (context block + masked mean + latent predictor
+ SIGReg) with a `TransformerLM` at a matched budget (about 0.64M parameters
each, the same sentence windows). Sentence representations are probed with a
closed-form linear classifier for the source document (60 classes, chance
0.0167):

| steps | JEPA probe | LM probe |
|---|---:|---:|
| 800 (60 documents) | 0.2163 | 0.3057 |
| 2000 (60 documents) | 0.2292 | 0.3045 |
| 3000 (300 documents, 3 seeds) | 0.0802 | 0.0930 |

JEPA learns useful sentence representations (24x chance) and the gap to the
token LM narrows from about 0.08 to 0.013 as the corpus grows (300-document
rows are means over seeds 0-2: JEPA 0.0776/0.0846/0.0785, LM
0.0980/0.0902/0.0908), while the LM stays ahead at this scale. This is the
first real-text result, and the starting point for step-segmented reasoning
traces.

The document-probe gap depends on where the feature is read. Probing the mean
over the whole window instead of the last sentence gives JEPA 0.1405 against
the LM's 0.1365 (300 documents, window 8, three seeds: JEPA
0.1346/0.1529/0.1341, LM 0.1339/0.1369/0.1386), both far above the
last-sentence probe (0.0861 / 0.1059). Pooled over the window the JEPA
representation carries as much document identity as the LM's; the LM just
concentrates it in the final sentence.

Next-sentence retrieval (300 documents, 64 distractors, chance about 0.015)separates them more sharply. With the first mean-pooled sentence encoder, at
3000 steps over three seeds (0, 1, 2) the LM hidden state identifies the true
next sentence 33.0% of the time on average (0.3381 / 0.3539 / 0.2979) while the
JEPA predicted latent reaches 9.5% (0.0520 / 0.1054 / 0.1275). Replacing the
mean pooling with the masked multi-slot `StepEncoder` (`--slots 2`, the
StepJEPA step encoding) lifts JEPA to **27.2%** (0.2658 / 0.2909 / 0.2602)
against the LM's 32.0%, and the document probe moves from 0.078/0.091 to
0.084/0.090. The step encoder closes most of the gap: richer step latents are
what the text side needed. At 8000 steps the mean-pool JEPA reached 14.7%.
Raising the slot count to 4 lowers retrieval back to 0.2400 (one seed), so two
slots is the better setting so far (with the bag decoder, four slots give
0.0885 doc probe and 0.3981 retrieval, still below two slots' 0.0919). A
bag-of-tokens decoder on the predicted latent (weight 0.5) raises the document
probe from 0.0839 to 0.0919 while retrieval stays at 0.3996 (one seed, window
8): grounding the latent in token content helps the classification side
without losing prediction quality.

Lengthening the latent chain flips the comparison. With an 8-sentence window
over six seeds, JEPA reaches **39.2%** retrieval against the LM's 37.9% (the
first three seeds gave 39.1% vs 36.4%, so the lead shrinks with more seeds but
stays positive); the LM still leads the document probe. At a 16-sentence
window (three seeds) JEPA reaches **44.7%** retrieval (0.4321 / 0.4418 /
0.4665) against the LM's 26.1% (0.2380 / 0.2307 / 0.3129), leading in all three
seeds, and at 32 sentences (one seed) **53.8%** against the LM's 10.5% - the
longer the chain, the larger the JEPA lead. The LM still leads the pooled
window probe and the document probe (for example 0.4653 vs 0.3353 and 0.1991
vs 0.1114 at window 32). The
lead is fragile: at 600 documents (three seeds,
window 8, chance 0.0017) the ordering reverses with JEPA at 32.5% against the
LM's 42.8%, and with window 16 they are tied (0.3703 vs 0.3764). This is the
first text metric where our JEPA was ahead of the matched token LM, but it is
a single small corpus and does not scale with more documents, so it is not a
general win.

A code corpus points the same way. Using the functions of `src/atomzero`
modules as steps (46 modules, window 8, 3000 steps, chance 0.0217), JEPA
next-step retrieval over three seeds is **0.9982** (0.9982 / 0.9964 / 1.0)
against the LM's **0.0740** (0.0686 / 0.0650 / 0.0884), while the LM leads the
pooled window probe (0.6338 vs 0.5528 in the first seed) and the module probe
(0.4296 vs 0.2993). The latent predictor is far better at forecasting the next
step than the token model's hidden state, even though the token model's
representation is better for identifying where a step came from. At a 16-function window the split is the same (one
seed): JEPA next-step retrieval is 1.0 against the LM's 0.0881, while the LM
leads the pooled window probe (0.8443 vs 0.7844) and the module probe (0.5509
vs 0.4251).

## Step-segmented arithmetic traces

`research/jepa_steps_probe.py` generates text traces ("start N . step 1 add A
gives M . ... . answer X") on a 100-state ring, trains a sentence-level JEPA
and a token LM at about 0.6M parameters each for 1500 steps at depth 3, and
reads the final number through a shared readout head. Both generalize: JEPA
scores 1.00 at depths 3, 4, 5 and 6 while the LM scores 1.00 / 1.00 / 1.00 /
0.9766. At 50 steps the LM is far behind (0.14 against JEPA's 0.74). The task
is currently too easy to separate the objectives; harder traces (larger state
space, deeper training) are the next step. Training at depth 6 for 1500 steps
confirms it: JEPA scores 1.00 at depths 6, 9 and 12 while the LM scores 1.00 /
1.00 / 0.9688.

Enlarging the state ring to 1000 states finally separates the objectives
(2000 steps, depth 6, three seeds): at the training depth JEPA averages 0.9675
against the LM's 0.9075, and the gap grows with depth - 0.9740 vs 0.6224 at
depth 9 and 0.9662 vs 0.5091 at depth 12. The JEPA is stable (0.957-0.984
across seeds and depths) while the LM is not (0.0352 to 0.8633 at depth 12).
The latent objective keeps reasoning accuracy where token prediction decays. Energy-based latent refinement (an energy
head with a margin loss plus gradient-descent refinement at test time, in the
spirit of EBR, arXiv:2611.08977) did not help at the range limit: at depth 64
the baseline recurrent JEPA scores 0.084 and the energy-refined one 0.0293
(one seed, depth-4 training). Refinement may need variable-depth training or
more steps before it pays off.
At depth 24 (4x the training depth, one seed) JEPA scores 0.9609 against the
LM's 0.3672, at depth 48 (8x) it averages **0.9610** over three seeds
(0.9727 / 0.9805 / 0.9297) against the LM's **0.1211** (0.1953 / 0.0547 /
0.1133), and at depth 96 (16x) it averages **0.9635** over three seeds
(0.9727 / 0.9531 / 0.9648) against the LM's **0.0912** (0.1133 / 0.0820 /
0.0781). With a wider model (dim 128, 1.48M against 1.57M parameters) the
same pattern holds but the gap narrows: the LM is slightly better
in-distribution (0.9805 vs 0.9648 at depth 6) while JEPA leads at depth 9
(0.9922 vs 0.9609) and depth 12 (0.9609 vs 0.9102).

The recurrent cell that solved the state machine does not transfer to text:with `--recurrent` the step probe scores 0.8203 at depth 6 and collapses to
0.0664 / 0.0703 at depths 9 / 12, against 0.9492 / 0.9844 / 0.9570 for the
plain latent predictor. The simpler predictor is the better design here.

Dropping SIGReg entirely (`--sigreg-weight 0`) leaves the step-probe numbers
unchanged to four decimals (0.9492 / 0.9844 / 0.9570), so the OOD advantage
does not depend on the isotropy regularizer at this scale.

A step decoder on the predicted latents does not change the step-probe
accuracy either: weight 0.5 reproduces the numbers exactly and weight 5.0 moves
depth 48 from 0.9570 to 0.9609 (within noise). While adding it, two probe bugs
were found and fixed: the answer sentence was missing from the decoder targets,
and both models were initialized from one shared RNG stream, so changing the
JEPA architecture silently changed the LM's initialization. Each model is now
seeded separately, which makes the LM numbers reproducible across JEPA changes.

The advantage is not specific to affine transitions. On a conditional family
(rules such as "double if even else add 7") at 1000 states and depth 6 for 2000
steps, both models tie in-distribution (0.9688), but over three seeds at depth
12 JEPA averages 0.9766 against the LM's 0.4727, and at depth 48 (8x) 0.9727
against 0.2057. JEPA stays in a 0.96-0.98 band while the LM ranges from 0.14 to
0.62. From a depth-8 base the same holds: the LM is perfect in-distribution
(1.0) against JEPA's 0.9727, but at depth 16 JEPA is 0.9844 against 0.457 and at
depth 64 (8x) 0.9844 against 0.2109.

A ten-times larger state ring (10000 states) is much harder: after 2000 steps
(one seed) JEPA reaches only 0.4102 at depth 6 but keeps 0.4023 at depth 48
(8x), while the LM scores 0.0195 and 0.0273. The absolute JEPA accuracy is low
because the 10000-way readout is undertrained, but depth invariance holds.
With 6000 steps the LM becomes strong in-distribution (0.9336 against JEPA's
0.8047) yet still collapses at depth 48 (0.0117 against JEPA's 0.7891): more
training helps both at the training depth but only JEPA keeps its accuracy
when the chain gets long.

## The 2x2 control: objective x architecture

The earlier comparisons mixed two factors: the latent objective and the
recurrent architecture (the token baseline was one-pass while the latent model
was recurrent). Running the missing cell settles it: the recurrent cell
trained with plain token cross-entropy (no JEPA loss, no SIGReg) also scores
1.00 at depths 4 and 16 after 3000 steps. Together with the one-pass results
(token 0.29 at depth 4 and chance at depth 8; latent 0.95 at depth 4 but chance
at depth 8):

| objective | one-pass | recurrent |
|---|---|---|
| token | fails beyond depth 4 | **1.00 at depth 16** |
| latent | fails beyond depth 8 | **1.00 at depth 16** |

The depth generalization comes from applying a shared cell once per step
(length-invariant recurrence), not from latent prediction. This is scale-dependent: at 1.7M
both recurrent cells reach 1.00 at depth 16, but at 30M (dim 768, four cell
layers, 8000 steps, lr 2e-4) the latent cell stays at 1.00 while the token cell
falls to 0.2578. As capacity grows the latent objective starts to matter for
depth generalization again. The latent
objective's demonstrated contribution is different: predicted latents are far
better next-step representations than token hidden states (code corpus 0.998
against 0.074). This corrects the earlier reading of the recurrent results.

## Our JEPA design
What a JEPA for Atom Zero should be, given this machine:
1. **Text-first and step-level.** Language is the product surface, so the unit
   of prediction is a logical step encoded as K latent slots (StepJEPA), not a
   pixel patch.
2. **Small.** 14M-50M parameters, trainable on the RTX 3050 in minutes; the
   comparison in `research/jepa_vs_lm.py` is the current yardstick.
3. **Explicit anti-collapse.** SIGReg, the VICReg variance/covariance terms
   and the SADL demand-supply terms are implemented (`sigreg`, `vicreg_terms`,
   `excitation`, `transmission`, `sadl_supply`) in `src/atomzero/jepa.py`;
   `collapse_metrics` reports energy fraction, effective rank and mean cosine
   for a batch, and the comparison with `--regularizer {sigreg,vicreg,none}`
   covers the classic regularizers. SADL follows arXiv:2611.21596 (Paper:
   demand capacity from the endpoint's excitation and regularizer readout;
   supply capacity is the weaker of hidden excitation and canonical
   correlation with the detached endpoint; a one-sided squared log deficit is
   zero whenever supply meets demand). It is not yet wired into the step
   probes or training runs.
4. **Deterministic, testable modules.** Everything lives in
   `src/atomzero/jepa.py` with unit tests; no hidden heuristics.
5. **Honest evaluation.** Equal-budget token-LM and no-JEPA controls, several
   seeds, depth extrapolation, and no capability claim from a single run. The
   first comparison is negative; that is the starting point, not the verdict.

## JEPA as a product reranker (first slice)

`src/atomzero/jepa_rerank.py` adds an embedding-agnostic `JEPAReranker`, and
`research/jepa_vs_lexical_rerank.py` loads the saved docs checkpoint
(`models/jepa_docs.pt`) and compares it with the lexical reranker on 60
queries (a long line from each document, same candidate list):

| reranker | top-1 source accuracy |
|---|---:|
| lexical (current) | **1.000** |
| JEPA | 0.450 |

The JEPA was trained for next-sentence prediction, not query-document
matching, so this is expected; it needs a retrieval objective or the Platonic
linear alignment before it can help. The wiring and the evaluation exist now.
A retrieval objective (InfoNCE over query lines and same-document chunks, 1000
steps, `research/train_jepa_retrieval.py`) did not improve it either: top-1 is
0.4333 and the loss is still 3.6, so it is undertrained. The lexical reranker
stays at 1.000. Longer training (3000 steps, batch 128) lifts top-1 to
**0.5500** (loss 2.92), confirming the first run was undertrained, but it is
still far below the lexical reranker. Six thousand steps with the same
setup reaches 0.7167 literal and 0.3833 semantic, so the small JEPA
reranker plateaus around 0.8 well below the lexical 1.000 / 0.600. Training
with the semantic query form mixed in (v7) reaches 0.6833 literal but
**0.6500 semantic**, now above the lexical 0.600 (earlier checkpoints were
0.37-0.42): matching the evaluation distribution is what moved the semantic
number, at a small cost on literal queries. Over three seeds (0, 1, 2) v7
averages **0.6722** literal and **0.6222** semantic, so the semantic edge over
the lexical 0.600 is small and not yet decisive (seed 2 ties it exactly). A wider model (dim 128, 3000 steps)
reaches **0.5833** (loss 2.17). The evaluation now reads the architecture from
the checkpoint metadata instead of assuming dim 64. On semantic queries
("What is <module> about?" built from the file name) the lexical reranker
drops to 0.600 while the JEPA reaches 0.3667. With batch 256 and 4000 steps
the JEPA improves to **0.7333** on literal queries and **0.4167** on semantic
ones: the gap closes with scale but the lexical reranker is still ahead. Adding
hard-negative mining (margin against the most similar wrong document) raises
literal retrieval to **0.8000** but does not help semantic queries (0.3667).
A 50/50 blend of the lexical rank and the JEPA score gives 0.6333 on semantic
queries, between the lexical 0.600 and the JEPA 0.650: blending does not beat
the JEPA alone. Broadening the semantic templates to four phrasings (v8)
lifts the JEPA to **0.6722** semantic over three seeds (0.6833 / 0.6333 /
0.7000; literal 0.6889) against the lexical 0.600: it clearly leads on
semantic queries while still trailing on literal ones (1.000). Training on
600 documents instead of 300 does not help - v9 gives 0.5167 literal and
0.6167 semantic - so v8 stays the best checkpoint. A wider model (dim 256)
reaches 0.7667 literal and **0.7000 semantic**, the best semantic score so far,
so capacity still buys semantic retrieval; 6000 steps at dim 256 push
literal to **0.8667** (the best literal score, close to the lexical
1.000) with 0.6833 semantic.

### Held-out correction (2026-12-19)

All the numbers above are **in-sample**: `train_jepa_retrieval.py` trains on
`sorted(docs/*.md)[:300]` while `jepa_vs_lexical_rerank.py` evaluated
`sorted(docs/*.md)[:60]`, a subset of the training documents. The evaluation
script now defaults to the held-out range `docs[300:360]`. With the former
best checkpoint (v11, dim 256, 6000 steps) the held-out numbers are:

| documents | lexical literal | JEPA literal | lexical semantic | JEPA semantic |
|---|---:|---:|---:|---:|
| 0..60 (in-sample) | 1.000 | 0.8667 | 0.600 | 0.6833 |
| 300..360 (held out) | 0.700 | 0.2500 | 1.000 | 0.6833 |
| 500..560 (held out) | 0.9667 | 0.2833 | 0.4833 | 0.3333 |

The semantic lead and the near-lexical literal score do not survive on
unseen documents: the reranker was memorising the 300 training files. This
retracts the earlier product-level reading until a held-out run shows a gain.
Averaging embeddings over 32-token windows improves the in-sample literal
score (0.8667 to 0.9167) but not the held-out numbers, and grouping hits by
source does not change k=8 results. The 600-document run (dim 128, 3000 steps,
`models/jepa_docs_retrieval_600_v1.pt`, held-out docs[600:660]) does not close
the gap either: literal 0.3167 and semantic 0.0833 against lexical 0.8667 and
0.0333; v11 scores 0.4167 / 0.1000 on that slice. The slice is all
`RELEASE_ATOMZERO_*` documents, so the semantic queries share almost all of
their words and lexical itself falls to 0.0333; the absolute numbers are not
comparable to the mixed-topic slices. More training documents alone did not
produce a generalising reranker.

Pairing each semantic query with the document's lead paragraph instead of a
random line (`--topic-positive`, dim 128, 2500 steps, docs[:300],
`models/jepa_docs_retrieval_300_topic_v1.pt`) does far better on held-out
`docs[300:360]`: JEPA semantic top-1 is **1.000** (ties lexical 1.000; v11
0.6833), while `docs[500:560]` gives 0.35 (lexical 0.4833; v11 0.3333).
Literal stays low at 0.1667 and 0.2167 against lexical 0.70 and 0.9667.
Embedding whole chunks as the mean of 32-token windows and rerunning the same
checkpoint lifts `docs[500:560]` literal to 0.4667 but drops its semantic to
0.30 (and lowers `docs[300:360]` semantic to 0.7167). The lead-positive
objective learns title-to-document semantics on a new document family but has
not solved literal or cross-family retrieval yet. Trained on 600 documents
instead (dim 128, 2000 steps, `--topic-positive`,
`models/jepa_docs_retrieval_600_topic_v1.pt`), the held-out `docs[600:660]`
slice (RELEASE documents) gives literal 0.2333 and semantic 0.1167 against
lexical 0.85 and 0.05: the semantic gain over lexical repeats on a third
document family, but literal stays far behind and both semantic scores are
low on this near-duplicate family. Blending the first-32-token chunk
embedding with the mean of 32-token windows (alpha grid 1.0, 0.75, 0.5, 0.25,
0.0) does not give a consistent held-out gain: semantic peaks at alpha 1.0 on
both checkpoints (topic model 1.000 on 300..360 and 0.35 on 500..560), while
v11 literal reaches 0.4333/0.50 at some alphas but the topic model literal
stays 0.30-0.3333; no setting approaches lexical's 0.70-0.9667 literal.

Pairing literal queries with the real chunk that contains them
(`--literal-chunk`) and embedding every text as the mean of 32-token windows
(`--window-embed`, checkpoint `models/jepa_docs_retrieval_300_literal_v1.pt`,
dim 128, 1200 steps, loss 0.61) raises held-out literal top-1 to 0.3333 on
300..360 and **0.55** on 500..560 (previous checkpoints 0.17-0.28) while
semantic is 0.7667 and 0.4333 (lexical 0.7333/0.95 literal and 1.0/0.5833
semantic). This is the best JEPA literal result so far and narrows the
semantic gap on 500..560, but lexical is still ahead on both slices. At
2400 steps (same flags, `models/jepa_docs_retrieval_300_literal_v2.pt`, loss
0.49) the held-out numbers are literal 0.35 / semantic 0.80 on 300..360 and
literal 0.5667 / semantic 0.45 on 500..560 (lexical 0.65 / 1.0 and 0.9667 /
0.60 in the current, grown docs corpus - the slice boundaries shift as new
gate docs are added). More steps give only marginal literal gains. A wider
model (dim 256, 2400 steps, same flags, loss 0.31,
`models/jepa_docs_retrieval_300_literal_dim256.pt`) is the best literal
result so far: held-out 300..360 literal 0.3667 / semantic 0.8667 and
500..560 literal 0.6167 / semantic 0.4333 against lexical 0.7167 / 1.0 and
0.9833 / 0.5833. Capacity lifts literal (0.55 to 0.6167) and semantic on
300..360 (0.80 to 0.8667), but lexical still leads on both slices.

Scoring a chunk by its **best-matching 32-token window** (max cosine over
the 16-stride windows against the query embedding, wired into `JEPAReranker`
via `window_embed`, `d94ca34c`) improves the dim-256 checkpoint. On the
current corpus with the fixed evaluator and explicit `--scoring max`,
the dim-256 checkpoint gives 300..360 literal 0.6667 / semantic 1.0
(lexical 0.7333 / 1.0) and 500..560 literal 0.9333 / semantic 0.6 (lexical
0.95 / 0.6); its earlier max-window numbers (0.65/1.0 and 0.95/0.5833) were
on a smaller corpus. Its hybrid literal top-1 ties lexical (0.7333 / 0.95),
while on semantic 500..560 rank fusion reaches **0.70** and min-max score
fusion **0.6667** against lexical 0.6 (semantic 300..360 all 1.0). This
checkpoint's metadata predates `training_sources`, so `train_eval_overlap`
could not be checked (audit warned that old checkpoints may have slice-drift
overlap; the new `winloss_fix_v1` records overlap 0).

Title-aware and query-window JEPA views (`dc9c937f`: `JEPAReranker(title_view,
query_windows)` and evaluation `--title-view`, `--query-max-window`,
`--hybrid-weight`; lex-score hybrid blends lexical `rerank_score` with raw
JEPA cosine at weight 0.5):

- `literal_dim256` with `--scoring max --title-view` (mean query, chunk
  max-window, title added as a second view): 300..360 literal 0.6667 /
  semantic 1.0 (hybrids tie lexical 0.7333 / 1.0); 500..560 literal 0.9333 /
  semantic **0.9667**, like lexical 1.0 -> semantic lex-score hybrid
  **0.8167**, rank hybrid 0.8333, score hybrid 0.6833 vs lexical 0.6; literal
  hybrids 0.95.
- `winloss_dim256_800` with `--title-view --query-max-window` (max over
  query-window x document-window pairs plus title view): 300..360 JEPA
  literal **0.7333** / semantic **1.0**; lexical-score hybrid **0.75** /
  1.0 vs lexical 0.7333 / 1.0. 500..560 JEPA literal 0.90 / semantic
  **0.95**; lexical-score hybrid **0.9667** / **0.8833** vs lexical
  0.95 / 0.6 (rank hybrid 0.95 / 0.90, score hybrid 0.95 / 0.7667). At
  weight 0.5 the lexical-score hybrid is at or above lexical on all four
  metrics.
- Caveat: titles are document stems and the semantic queries are generated
  from those stems, so title-view semantic matching is partly title lookup
  through JEPA embeddings (the lexical reranker also uses titles). It is not
  evidence of paraphrase-level semantics; fresh-slice validation
  (`docs[360:420]`, `docs[660:720]`) and title-gating/alpha are required
  before product claims. The `winloss_dim256_800` checkpoint predates
  `training_sources`, so overlap is unverified; the provenance-recording
  `winloss_fix_v1` is being evaluated with the same views on fresh slices.

Provenance-checked `winloss_fix_v1` with `--title-view --query-max-window`
(fixed trainer, `training_sources` recorded, `train_eval_overlap: 0` on each
checked slice): 300..360 JEPA literal 0.7 / semantic 1.0, literal hybrids
0.7333 / semantic 1.0; 500..560 JEPA literal 0.8833 / semantic **0.9667**
with literal rank hybrid **0.9667** (> lexical 0.95), other literal hybrids
0.95, and semantic lex-score hybrid **0.9167**, rank 0.8167, score 0.7167 vs
lexical 0.6; fresh slice 360..420 JEPA literal 0.6167 / semantic **1.0**,
literal lex-score hybrid **0.6667**, rank 0.65 vs lexical **0.6333**,
semantic hybrids **1.0** vs lexical 0.9667. On fresh 660..720 (overlap 0)
the same checkpoint gives JEPA literal 0.8167 / semantic **0.8833** vs
lexical 0.8667 / 0.7333; literal raw hybrid ties lexical at 0.8667 while
rank/score/lex-score hybrids are 0.8333 (2 queries below lexical), and
semantic rank/score hybrids 0.8 and lex-score hybrid **0.8333** beat lexical
0.7333. The older dim-256 checkpoint (no `training_sources`) shows the same
pattern on fresh slices: 360..420 JEPA literal 0.65 / semantic 1.0 vs
lexical 0.6333 / 0.9667 (lex-score hybrid 0.6833 / 1.0), and 660..720 JEPA
literal 0.8167 / semantic 0.8833 vs lexical 0.8667 / 0.7333 with literal
raw/lex-score hybrids 0.8667 (tie), score hybrid 0.85 behind, and semantic
lex-score hybrid 0.8333 ahead. So the semantic hybrid gain reproduces on
both fresh slices for both checkpoints; literal hybrid is parity on most
slices but still 2 queries behind lexical on fresh 660..720, not a broad
literal win.

Product wiring for the hybrid reranker (`084bd71d`, `8e4632ae`):
`JEPAReranker` accepts optional `lexical_weight`; `rerank` blends each hit's
lexical `rerank_score` with the raw JEPA cosine, preserves the original
`rerank_score`, and adds `jepa_score`/`hybrid_score`. `DocMemory.search`
populates lexical `rerank_score` values on candidates before calling an
active hybrid reranker (`test_jepa_doc_memory.py`), so setting
`memory.reranker = JEPAReranker(embed=..., window_embed=...,
title_view=True, query_windows=True, lexical_weight=0.5)` works end to end
through `DocMemory.search`. JEPA-related tests:
`test_jepa_rerank.py`, `test_jepa_eval_helpers.py`,
`test_jepa_retrieval_train.py`, `test_jepa_doc_memory.py` -> 23 passed.

Provenance-recorded dim-256 fixed trainer checkpoint
(`--window-loss --dim 256 --heads 8 --steps 800`, loss 0.0120,
`models/jepa_docs_retrieval_300_winloss_fix_dim256_800.pt`,
`training_sources` recorded, `train_eval_overlap: 0` on all four slices)
with `--title-view --query-max-window`:

| slice | lex lit / sem | JEPA lit / sem | lex-score hybrid lit / sem |
|---|---:|---:|---:|
| 300..360 | 0.7333 / 1.0 | 0.7333 / 1.0 | 0.75 / 1.0 |
| 500..560 | 0.95 / 0.6 | 0.90 / 0.9167 | 0.9667 / 0.90 |
| fresh 360..420 | 0.6333 / 0.9667 | 0.65 / 1.0 | 0.6667 / 1.0 |
| fresh 660..720 | 0.8667 / 0.7333 | 0.80 / 0.8833 | 0.85 / 0.8333 |

Rank hybrid tracks the same pattern on 500..560 (0.9667 literal / 0.8833
semantic) and fresh 360..420 (0.6667 / 0.9833). On fresh 660..720 literal raw
hybrid ties lexical (0.8667), lex-score/score hybrids are 0.85 (one query
behind) and rank is 0.8167 (three behind); semantic hybrids 0.7833-0.8333
beat lexical 0.7333. Thus the dim-128 and dim-256 provenance-recorded runs
agree: title/query-max hybrid semantic gains reproduce on fresh slices
(500/360/660), while literal hybrid is parity on 300/500/360 and slightly
behind on fresh 660..720; raw JEPA literal alone still trails lexical by 2-4
queries on 300/500/660.

Hybrid-weight sweep (0.3, 0.4, 0.5, 0.6, 0.7) on the provenance-recorded
checkpoints with title-view + query-max-window (`probe_lexscore_grid.py`,
local query RNG after model load): on 500..560, 360..420 and 660..720 the
lexical-score hybrid beats lexical semantic at **every** weight for both
dim-128 (`winloss_fix_v1`: 500 semantic 0.8333-0.9667 vs 0.6167; 360
0.9833-1.0 vs 0.9667; 660 0.7833-0.85 vs 0.7167) and dim-256 (`fix256`: 500
0.8833-0.95 vs 0.6167; 360 1.0 vs 0.9667; 660 0.8167-0.85 vs 0.7167).
Literal behaviour is mixed rather than weight-tuned: dim-256 `fix256` literal
beats lexical on 500..560 (0.95-0.9667 vs 0.9333) and 300..360 at weight 0.7
(0.7667 vs 0.75), ties 300 at 0.3-0.6 (0.75 vs 0.75), but is 1 query behind
on 360..420 (0.6833-0.70 vs 0.7167) and 2 behind on 660..720 until 0.7
(0.7833-0.8167 vs 0.8167); dim-128 `fix1` beats 500 literal at all weights
(0.95-0.9667 vs 0.9333), ties 300 at 0.6-0.7, beats 360 at 0.6-0.7, and is 2
queries behind 660 at every weight (0.7833 vs 0.8167). Query sampling was
also made independent of model loading by using a local `random.Random(0)`
in the evaluator; that gives slightly different literal lexical baselines on
some slices (e.g. 300: 0.75 vs 0.7333 before), so only same-run comparisons
are valid.

The fixed literal-only hard-negative K=2 run (`--hard-negatives 2
--hard-negatives-literal-only`, dim-128 400 steps, loss 0.5443,
`models/jepa_docs_retrieval_300_winloss_fix_hn2_lit_v1.pt`, training
sources recorded, overlap 0 on all four slices) does not close the literal
gap after the semantic-row masking fix and raw SIGReg. On the drifted
current corpus (a new RESULT doc shifts slices) with title-view +
query-max-window: 300..360 lexical 0.65, JEPA 0.5833, literal hybrids
0.6333-0.6667, semantic lexical 1.0 = JEPA 1.0; 500..560 lexical 0.9833,
JEPA 0.9167, literal hybrids 0.9833 (tie), semantic JEPA **0.9667** and
lex-score hybrid 0.9 vs lexical 0.65; fresh 360..420 lexical 0.6333, JEPA
0.6, literal hybrids 0.6167-0.6333, semantic JEPA 1.0 vs 0.9667; fresh
660..720 lexical 0.8333, JEPA 0.8, literal raw/rank/score 0.8333 and
lex-score 0.8667 (one query ahead), semantic JEPA 0.85 and lex-score 0.8167
vs lexical 0.7. Literal still does not show broad JEPA superiority; K=2
hard negatives mainly preserved the semantic gains.

Lexical candidate-list softmax prototype (`--candidate-loss-weight 0.5
--candidates 6 --title-view`, dim-128 200 steps, loss 0.3662,
`models/jepa_docs_retrieval_300_cand_v1.pt`, overlap 0 all slices) also does
not close the literal gap. With title-view + query-max-window on the drifted
corpus: 300..360 lexical 0.65, JEPA 0.5667, literal hybrids score/raw 0.65
(tie) but rank/lex-score 0.6333 (below); 500..560 lexical 0.9833, JEPA 0.90,
literal raw/score/lex-score 0.9833 tie and rank 0.9667 below, semantic JEPA
**0.9667** vs lexical 0.65; fresh 360..420 lexical 0.6333, JEPA 0.5833,
literal raw/score 0.6333 tie, rank 0.6167 below, lex-score 0.65 above,
semantic JEPA 1.0 vs 0.9667; fresh 660..720 lexical 0.8333, JEPA 0.8,
literal raw/score 0.8333 tie, rank 0.8167 below, lex-score 0.8667 above,
semantic JEPA 0.8 and lex-score 0.8 vs 0.7. Candidate loss preserves strong
semantic hologs but did not improve raw literal ranking after 200 steps; the
prototype lives in the temp workspace and is not yet committed to the repo.

Lexical-confidence margin gating probe (`probe_lex_margin.py`): the lexical
top-1 rerank score margin separates lexical correctness strongly. For
`fix256` on 300/500/360, mean margin is 0.236-0.281 on lexical-correct
queries vs 0.009-0.011 on lexical-wrong (`n wrong` 21/1/22); on fresh 660 it
is 0.297 vs 0.0054 (`n wrong` 10). Gating (use lexical top when margin >= t,
else use the lexical-score hybrid) at t=0.05 for `fix256` gives 300 0.65,
500 0.9833, 360 0.6333 and fresh 660 **0.8833** vs lexical 0.8333 and raw
hybrid 0.8667: a 3-query gain on fresh 660 without losses on the other three
slices. For `fix1`, t=0.02-0.05 gives fresh 360 0.6667 vs lexical 0.6333 and
raw hybrid 0.65; 500 ties 0.9833; fresh 660 raises 0.8333 to 0.8667; and on
300 the gate lowers 0.65 to 0.6333. Totals over the four slices at t=0.05
are **189/240** for both `fix256` and `fix1` vs lexical **186/240** (+3
queries each), with per-slice losses on `fix1` 300 (-1) and gains on 360
(+2) and 660 (+2). Confidence gating is a promising conservative hybrid but
not uniformly safe; the inspected slices were used to form the hypothesis,
so fresh slices beyond 720 (e.g. 720..780, 780..840) must confirm it.

Fresh-slice check for `fix256` (720..780 and 780..840, never inspected
before): on 720..780 lexical 0.8833, JEPA 0.7167, raw hybrid 0.8667, and
margin-gated (t=0.05) 0.8833 (ties lexical); on 780..840 lexical 0.8667,
JEPA 0.75, raw hybrid and margin-gated 0.8833 (one query ahead). Combined
fresh total: gated **106/120** vs lexical 105/120 (+1 query), raw hybrid
105/120; lexical-margin gating therefore does not show broad unseen-slice
superiority (only a one-query gain on 780..840). Mean lexical margins remain
separating: 0.293/0.269 on correct vs 0.0146/0.0095 on wrong. `fix1` on the
same fresh slices: 720..780 lexical 0.8833, JEPA 0.7167, raw hybrid 0.8833,
margin-gated (t=0.02-0.05) **0.90** (+1 query); 780..840 lexical 0.8667,
JEPA 0.7833, raw hybrid and t=0.02-0.2 gated **0.90** (+2 queries). Combined
fresh `fix1` total is 108/120 gated vs 105/120 lexical (+3) and 107/120 raw
hybrid; across both checkpoints fresh 720/780 slices gating yields +4/8
queries over two differential checkpoints/slices, still a small margin and
not broad literal superiority. On the additional unseen 840..900 slice,
`fix256` gives lexical 0.90, JEPA 0.8833, raw hybrid and t=0.1/0.2 gated
**0.9333** (+2 queries; t=0.05 is 0.90, tie). Across fresh 720/780/840 for
`fix256`, raw hybrid totals 161/180 vs lexical 159/180 (+2); t=0.05 gated is
160/180 and t=0.1/0.2 is 161/180, so gating does not consistently beat raw
hybrid and the total gain remains 1-2 queries. `fix1` on 840..900:
lexical 0.90, JEPA 0.8167, raw hybrid 0.90 (tie), gated t=0.1/0.2
**0.9167** (+1 query) and t=0.05 0.90. Across all three unseen slices
(720/780/840), both checkpoints combined: lexical **318/360**, raw hybrid
**322/360** (+4), t=0.05 gated **322/360** (+4), t=0.1 gated **323/360**
(+5). Margin gating is a small, consistent fresh-slice gain (~1.4%) on these
literal slices, not broad superiority; the raw lexical-score hybrid captures
most of it.

Explicit version/numeric-identifier-aware hybrid probe
(`probe_version_gate.py`: extract `V<digits>` tokens from the query and match
them against candidate source/title/chunk, then (a) restrict to candidates
containing all query version tokens or (b) add a +0.15 match bonus): on
660..720, 780..840 and 840..900 for both `fix256` and `fix1`, both variants
produce exactly the same top-1 as the raw lexical-score hybrid (fix256
0.8667 / 0.8667 / 0.9333; fix1 0.8667 / 0.8833 / 0.90; lexical 0.8333 / 0.85
/ 0.90). Versioned queries are 7/16/8 out of 60 per slice. Explicit version
matching neither helps nor hurts; the general hybrid already captures those
gains. Version/sayı kimliği duyarlı skorlama odaklı yeni bir hedef ek sinyal
vermedi; literal açık için daha güçlü bir gösterim/negatif hedefi gerekli.

Training with query max-window late interaction (`--window-loss
--query-max-window`, dim-128 400 steps, loss 0.0539,
`models/jepa_docs_retrieval_300_winloss_qmax_v1.pt`, training sources
recorded, overlap 0 on all four slices) aligns training with the
title-view/query-max evaluation. Results on the drifted current corpus:
300..360 lexical 0.6333, JEPA 0.55, literal rank/score/lex-score hybrids
**0.65** (+1) while raw ties 0.6333, semantic all 1.0; 500..560 lexical
0.95, JEPA 0.9333, literal raw/rank/score 0.95 tie (lex-score 0.9333 below),
semantic JEPA **0.95** vs 0.65 (rank 0.8667, score 0.75, lex-score 0.8833);
fresh 360..420 lexical 0.6167, JEPA 0.6, literal rank/score/lex-score
**0.6333** (+1), raw ties, semantic JEPA 1.0 vs 0.9667; fresh 660..720
lexical 0.8333, JEPA 0.8167, literal lex-score **0.8667** (+1), raw tie,
rank/score 0.8167 below, semantic JEPA 0.8167 and lex-score 0.8 vs 0.6833.
Late-interaction training yields small positive hybrid literal margins
(+1 query on three of four slices) with semantic retained; raw JEPA literal
still trails lexical, so it is a modest step rather than broad superiority.

The dim-256 800-step `--query-max-window` checkpoint
(`models/jepa_docs_retrieval_300_winloss_qmax_dim256_800.pt`, loss 0.0138,
training sources recorded, overlap 0 on all four slices) with title-view +
query-max-window evaluation: 300..360 lexical 0.6333, JEPA 0.6167, literal
lex-score hybrid 0.6333 (tie) and score hybrid **0.6667** (+1), semantic all
1.0; 500..560 lexical 0.95, JEPA 0.9333, literal raw/score/lex-score 0.95
(tie, rank 0.9333 below), semantic JEPA **0.9333** vs 0.65 (lex-score hybrid
0.9167, rank 0.8833, score 0.8); fresh 360..420 lexical 0.6167, JEPA 0.6167
(tie), lex-score hybrid **0.6333** (+1), semantic JEPA 1.0 vs 0.9667;
fresh 660..720 lexical 0.8333, raw JEPA **0.85** (+1), literal lex-score
hybrid **0.85** (+1; raw/score 0.8333 tie, rank 0.8167 below), semantic JEPA
0.8167 vs 0.6833 (lex-score 0.8167). The fixed weight-0.5 lexical-score
hybrid is at or above lexical literal top-1 on **all four slices** (ties on
300/500, +1 on 360/660), and semantic hybrid is at or above on all four;
raw JEPA alone ties/beats lexical on 360/660 but trails by one query on
300/500. Title-view semantic caveat still applies; literal margins are 0-1
query on drifting slices, so this is a consistent small lead, not a large or
fully robust capability claim. A title-free paraphrase probe tests that
caveat directly (`probe_paraphrase.py`, 25 hand-authored queries per slice,
zero stem/title-token overlap, candidate recall@8 1.0 on both, qmax dim-256
model with query max-window): on 300..360 lexical is 24/25 (0.96), raw JEPA
22/25 (0.88) without title view and 22/25 with title view, lexical-score
hybrid 0.5 is 25/25 (1.0) with or without title; on 500..560 lexical 23/25
(0.92), raw JEPA 15/25 (0.60) no-title and 14/25 (0.56) title, lexical-score
hybrid 22/25 (0.88) both. With query_windows=False results are lower (300:
lex 0.96, raw JEPA 0.72, hybrid 0.96; 500: lex 0.92, raw 0.60, hybrid 0.88).
The semantic-title sanity query still shows the title-view effect on 500
(lexical 41/60=0.6833, no-title JEPA 33/60=0.55, title-view JEPA 56/60=
0.9333). Title view does not help title-free paraphrases, so the earlier
semantic hybrid gains are substantially title leakage; title-free semantic
JEPA has no robust gain yet (hybrid only +1 on 300 and -1 on 500), though
N=25 and one author who kept body terms limits strength.

A controlled title-free *training* variant (2026-12-20, temp
`train_jepa_titlefree.py`, checkpoint temp `jepa_titlefree_dim256_800.pt`,
RTX 3050: same dim 256 / 800 steps / batch 64 / seed 0 /
window_loss + query_max_window + literal_chunk + SIGReg, but the 50%
stem-title semantic rows were replaced by 6 title-free body
pseudo-queries per doc paired with the best-overlap source chunk; 1800
queries, 0 stem-title token overlap, high query noise with cross-doc
boilerplate duplicates, final loss 0.3729 vs baseline 0.0138, 256.9 s)
also gave **no genuine gain**. Fresh-slice evaluator (`--limit 60
--title-view --query-max-window --hybrid-weight 0.5`, 360 queries each,
train/eval overlap 0 on all six slices 300/500/660/720/780/840):
literal lexical 308/360, raw JEPA 281/360 vs baseline 284/360 (-3),
lex-score hybrid 306/360 (tie); semantic lexical 318/360, raw JEPA
338/360 vs baseline 342/360 (-4), lex-score hybrid 333/360 vs 341/360
(-8). On the 50-query title-free paraphrase probe, raw no-title 36 vs 37
(-1) and lex-score hybrid 48 vs 47 (+1); the title-free 500 slice improved
raw/hybrid only by 1-2 queries while 300 was flat, and the semantic
title-view sanity hybrid on 500 fell 55/60 -> 48/60 (-7). The body-query
generator must first be cleaned up (dedupe cross-doc boilerplate, avoid
paragraph reuse, mix title/body rows) before retraining; this variant is
not committed. No capability claim; small N and noisy generator caveat.

On three further unseen slices, 720..780
lexical 0.90, JEPA 0.8333, lexical-score hybrid 0.90 (tie; score hybrid
0.8667 and rank 0.8833 below), semantic all 1.0; 780..840 lexical 0.85, JEPA
0.80, score/raw/lex-score hybrids 0.85 (tie; rank 0.8167 below), semantic
all 1.0; 840..900 lexical 0.8833, JEPA 0.7833, raw/score/lex-score hybrids
0.8833 (tie; rank 0.8667 below), semantic JEPA 1.0 vs 0.9667 and hybrids
0.9667-1.0. Across all seven evaluated slices (300/500/360/660/720/780/840),
the fixed weight-0.5 lexical-score hybrid is never below lexical on literal
or semantic top-1 (five ties, two +1 literal; semantic gains on four slices,
ties on three); raw JEPA literal trails lexical by 1-3 queries on the three
higher fresh slices. This is a regression-free hybrid result with small
gains, not raw-JEPA literal superiority.

Adding literal-only hard negatives K=2 to query-max-window training
(dim-128 400 steps, loss 0.2967,
`models/jepa_docs_retrieval_300_winloss_qmax_hn2_lit_v1.pt`,
`hard_negatives=2`, `hard_negatives_literal_only=true`, overlap 0 all four
slices) does not add literal gains: 300..360 lex 0.6833, JEPA 0.6667,
hybrids 0.6833 (tie), semantic 1.0; 500..560 lex/JEPA/hybrids all 1.0
(saturated), semantic JEPA **0.9333** vs 0.65 (lex-score hybrid 0.8833,
rank 0.8667, score 0.75); fresh 360..420 lex 0.6667, JEPA 0.5833, raw/score
hybrids 0.6667 tie and rank/lex-score 0.65 below, semantic JEPA 1.0 vs
0.9667; fresh 660..720 lex 0.8167, JEPA 0.7333, all hybrids 0.8167 tie,
semantic JEPA 0.80 vs 0.6667. Literal remains at best tied with lexical, so
this combination did not close the raw literal gap.

Title-auxiliary training (`--title-aux --title-aux-weight 0.5` on top of
`--window-loss --query-max-window`, dim-128 400 steps, title loss 0.5855 at
step 200, final total loss 1.1308,
`models/jepa_docs_retrieval_300_winloss_qmax_titleaux_v1.pt`, overlap 0 on
checked slices) produces a mixed but notable result with title-view +
query-max-window: 300..360 lexical 0.6833, **raw JEPA 0.7333 (+3 queries)**,
lex-score hybrid 0.7333, rank hybrid 0.70, score/raw hybrid 0.6833, semantic
all 1.0; 500..560 lexical 1.0, JEPA 0.9833, hybrids 1.0, semantic JEPA
**0.9333** vs 0.65 (lex-score 0.85, rank 0.8167, score 0.7667); fresh
360..420 lexical 0.6667, JEPA 0.6167, raw/score hybrids 0.6667 tie, rank
0.65 and lex-score 0.6333 below, semantic JEPA 1.0 vs 0.9667; fresh
660..720 lexical 0.8167, JEPA 0.7167, rank hybrid **0.8333** (+1), other
literal hybrids 0.8167 tie, semantic JEPA 0.7833 vs 0.6667. Raw JEPA gains
3 queries on 300 but still trails by 1-5 on the other three slices, so
title-aux is not a uniform fix; the 300 result is a positive signal worth a
fresh-slice check and weight sweep. On fresh 720..780 lexical 0.90, JEPA
0.80, literal lex-score hybrid **0.9167** (+1), raw 0.90 tie, rank/score
0.8833 below, semantic 1.0; on 780..840 lexical 0.85, JEPA 0.7833,
raw/score/lex-score hybrids 0.85 tie, rank 0.8333 below, semantic 1.0; on
840..900 lexical 0.8833, JEPA 0.7833, raw hybrid 0.8833 tie, rank/score/
lex-score 0.8667 below, semantic JEPA 1.0 vs 0.9667 and hybrids 0.9667-1.0.
The 300 raw-JEPA gain does not generalize to fresh high slices (raw trails
by 2-3 queries there); literal hybrid gives one +1 and otherwise ties or
trails by one, so title-aux is not broadly superior yet.

Title-aux weight 0.2 (`qmax_titleaux_w02_v1`, dim-128 400 steps, loss
0.4421, overlap 0): 300..360 lexical 0.6833, JEPA 0.7167 (+2), lex-score
0.7167 (+2), score/rank/raw 0.6833 tie, semantic 1.0; 500..560 lexical 1.0,
JEPA 0.9833, hybrids 1.0, semantic JEPA 0.9333 vs 0.65; fresh 360..420
lexical 0.6667, JEPA 0.6167, score/raw 0.6667 tie, rank 0.65 and lex-score
0.6333 below, semantic JEPA 1.0; fresh 660..720 lexical 0.8167, JEPA 0.7333,
raw/score 0.8167 tie, rank hybrid 0.8333 (+1), lex-score 0.8, semantic JEPA
0.8; fresh 720..780 lexical 0.90, JEPA 0.7667, raw/score/lex-score 0.90
tie, rank 0.8833, semantic 1.0; fresh 780..840 lexical 0.8667, JEPA 0.85,
all hybrids 0.8667 tie, semantic 1.0; fresh 840..900 lexical 0.8667, JEPA
0.7333, raw/lex-score 0.8667 tie, score 0.85 and rank 0.8167 below,
semantic JEPA 1.0 vs 0.9667 and lex-score 1.0. Lowering title-aux weight
keeps the 300 raw gain (+2 vs +3 at 0.5) and improves 660/840 hybrid scores
somewhat, but literal lex-score hybrid still trails by one on 360/660;
plain qmax256 without title aux retains the better robustness (never below
lexical on seven slices).

Dim-256 title-aux 0.2 (`qmax_titleaux_w02_dim256_800.pt`, 800 steps, loss
0.1724, overlap 0 on four slices): 300..360 lexical 0.6833, JEPA 0.70 (+1),
lex-score hybrid 0.70, other hybrids 0.6833 tie, semantic 1.0; 500..560
lexical 1.0, JEPA 0.9833, hybrids 1.0, semantic JEPA 0.9333 vs 0.65
(lex-score 0.8667, rank 0.85, score 0.7167); fresh 360..420 lexical 0.6667,
JEPA 0.6167, score/raw 0.6667 tie, rank/lex-score 0.65 below, semantic JEPA
1.0; fresh 660..720 lexical 0.8167, JEPA 0.70, lex-score hybrid **0.8333**
(+1), raw/rank 0.8167 tie, score 0.8 below, semantic
JEPA 0.80 vs 0.6667. Dim-256 capacity does not make title-aux uniform: it
matches dim-128 title-aux 0.2 behavior and remains less robust than plain
qmax256, which never fell below lexical on seven slices.

Training directly on max-window document scores (`--window-loss`, commit
`2d1776a2`: each document is scored by its best 32-token window in InfoNCE,
matching evaluation; metadata `window_loss`) changes the picture:

- dim 128, 400 steps, batch 16, seed 0
  (`models/jepa_docs_retrieval_300_winloss_v1.pt`, final loss 0.1867):
  held-out 300..360 literal **0.7167** (run lexical 0.75), semantic **0.9167**
  (run lexical 1.0); 500..560 literal **0.8833** (0.9833), semantic **0.5167**
  (0.5833). Max-window scoring of the mean-embedding dim-128 checkpoint
  `literal_v1` on the current corpus gives literal 0.6667 / semantic 0.9833 on
  300..360 (run lexical 0.75 / 1.0).
- dim 256, 800 steps, batch 16, heads 8
  (`models/jepa_docs_retrieval_300_winloss_dim256_800.pt`, loss 0.019):
  300..360 literal **0.6667** (run lexical 0.7333), semantic **0.9167** (1.0);
  500..560 literal **0.9167** (0.9833), semantic **0.55** (0.5833).

Window-loss narrows the literal gap to 1-2 queries on both slices, but trades
a small amount of semantic top-1 and still does not pass lexical on either
metric; run lexical baselines drift as new `docs/*.md` files shift the slice
boundaries, so only same-run comparisons are comparable.

Hybrid blending was re-measured with the fixed per-source aggregation
(`130c605d`); the earlier probe kept the lowest score when one source had
multiple candidate chunks, so its "hybrid ties lexical" numbers were
unreliable. At weight 0.5 on the current corpus, literal hybrids (raw,
min-max normalized score, and rank fusion) tie lexical on both slices for
the dim-128 400-step window-loss checkpoint (0.7333 on 300..360, 0.95 on
500..560). On semantic 500..560, where JEPA alone is 0.55 (lexical 0.6),
min-max score fusion reaches **0.65** and rank fusion **0.6333**, beating
lexical; on semantic 300..360 rank/raw fusion ties lexical at 1.0 while
score fusion is 0.9833. The raw-embedding-SIGReg retrain (`winloss_fix_v1`,
loss 0.1598, training sources recorded, train/eval overlap verified 0)
gives literal 0.7 / semantic 0.95 on 300..360 and literal 0.9167 / semantic
0.4833 on 500..560; its semantic 500..560 hybrids also beat lexical (rank
fusion 0.6667, score fusion 0.6333). So hybrid ranking now shows a small
semantic gain on one held-out slice but does not yet beat lexical on both
slices or on literal top-1.

Masking same-source off-diagonal pairs as negatives in training
(`b8e2c133`) did not improve the dim-256 800-step window-loss checkpoint
(loss 0.0179): on the current corpus its held-out numbers are literal
0.6667 (same-run lexical 0.7333) and 0.8667 (0.95), semantic 0.90 (1.0) and
0.5333 (0.60). On 300..360 literal is tied with the unmasked run and
semantic is slightly lower (0.90 vs 0.9167); on 500..560 the gaps widen
(literal 0.0833 vs 0.05, semantic 0.0667 vs 0.0333), so this change alone is
not the missing signal. Lexical baselines drift as RESULT docs are added.

Lexical hard-negative columns (`--hard-negatives 1`) break the semantic
trade-off in the other direction: dim-128 400 steps (loss 0.4980,
`models/jepa_docs_retrieval_300_winloss_hn1_v1.pt`) gives held-out literal
**0.6833** (run lexical 0.7333) / semantic **0.7** (1.0) on 300..360 and
literal **0.95** (run lexical 0.95, a tie) / semantic **0.4667** (0.6) on
500..560. The lexical negatives close the 500 literal gap to zero, but cost
semantic top-1 and 300 literal; `--hard-negatives-literal-only` is added to
keep semantic queries untouched for the next run.

Restricting lexical negatives to literal queries (`--hard-negatives 1
--hard-negatives-literal-only`, dim-128 400 steps, loss 0.4260,
`models/jepa_docs_retrieval_300_winloss_hn1_lit_v1.pt`) recovers much of the
semantic loss: held-out 300..360 literal **0.6667** (run lexical 0.7333) /
semantic **0.85** (1.0), and 500..560 literal **0.9333** (0.95) / semantic
**0.5333** (0.6). Relative to the all-query hard-negative run on the same
current corpus, semantic rises 0.7 -> 0.85 and 0.4667 -> 0.5333 while literal
moves 0.6833 -> 0.6667 and 0.95 -> 0.9333. On 500..560 both literal and
semantic are now one query behind lexical; on 300..360 literal is 4 queries
behind and semantic 9 queries behind. JEPA is still not ahead on either
slice or metric.

Error-overlap diagnostics on the same corpus show where the remaining gap
is. For the dim-128 400-step window-loss model on 300..360, lexical is
correct on 44/60, JEPA on 43/60, with 43 in common: JEPA fixes 0 lexical
misses and breaks 1 (`PREREG_..._V178.md` ranked below `_V172.md`), while 16
queries fail for both. On 500..560 lexical is correct on 57/60, JEPA on
56/60, with 54 in common: JEPA fixes 2 lexical misses (`RELEASE_3.2_SOCIAL`
and `RELEASE_3.4_ARTICLE`) and breaks 3 (`REJECT_TERMINAL_TOOL_V33 ->
_V35`, `_V35 -> _V36`, `RELEASE_3.3_SOCIAL -> RELEASE_3.3_EVIDENCE`). The
literal-only hard-negative model has the same pattern (300: JEPA 40/60,
fixes 0, breaks 4; 500: JEPA 56/60, fixes 2, breaks 3). Errors concentrate on
near-duplicate PREREG/REJECT documents that differ mostly by version numbers
and identifiers, where lexical exact matching is strong and mean-
window/max-window JEPA latents mix away the distinguishing token.

The low training loss is not collapse: `collapse_metrics` on held-out queries
and lead windows gives effective rank 12.99 (query) / 12.80 (lead windows)
with mean cosine 0.537 / 0.343 for dim-128 window-loss, 22.24 / 11.86 for the
dim-256 2400-step checkpoint, 16.14 / 16.59 for dim-256 800-step window-loss,
and 16.23 / 16.39 for its same-source-masked variant (energy fraction
0.46-0.73). JEPA's remaining deficit is near-duplicate and exact-identifier
discrimination, not representation collapse.

Pipeline audit fixes (`17a3e5af`, `130c605d`): same-source masking now uses
full source paths everywhere and the hard-negative cache stores raw hits
filtered per query source; margin skips rows with no unmasked negatives;
SIGReg runs on raw pre-normalization embeddings (unit-normalized vectors made
it nearly constant); checkpoints record `limit_docs`, `training_sources` and
`scoring`. Evaluation derives the default start from the recorded training
size, rejects train/eval overlap when training sources are recorded, and
gates max-window scoring explicitly (`--scoring auto|max|mean`; legacy
`--window-embed` checkpoints need `--scoring max` for max-window rescoring,
which is how their earlier max-window numbers were obtained). The report now
includes normalized-score and rank-fusion hybrids, and the per-source score
map bug that kept the lowest score when one source had multiple candidate
chunks was fixed; hybrid figures are recomputed with the fixed script.

### Real document benchmark and integration fix (2026-12-20)

`research/benchmark_documents.py` (authored 100-question benchmark: 10
synthetic docs md/pdf/docx/html, 80 answerable + 20 no-answer, k=3) run
CPU-only with the dim-256 qmax checkpoint. Lexical baseline is 1.000 on
top1_source, top1_locator, top1_answer, citation_complete and
no_answer_refusal (median 5.6-6.4 ms). Attached directly as
`docs.reranker = JEPAReranker(...)` (pre-fix wiring), every JEPA variant
fails all accuracy/refusal metrics:

| variant | top1_source | top1_answer | citation | refusal | median ms |
|---|---:|---:|---:|---:|---:|
| lexical baseline | 1.000 | 1.000 | 1.000 | 1.000 | 5.6 |
| raw JEPA, no title/blend | 0.525 | 0.4375 | 0.4375 | 0.000 | 68.5 |
| lex-score hybrid 0.5 | 0.6625 | 0.575 | 0.575 | 0.000 | 58.1 |
| hybrid 0.5 + title view | 0.675 | 0.5875 | 0.5875 | 0.000 | 95.0 |
| title view only | 0.525 | 0.4375 | 0.4375 | 0.000 | 72.5 |

Root cause: `DocMemory._vector_model_key` duck-typed any object exposing
`.embed` as a neural dense candidate provider. `JEPAReranker` stores its
scoring callable as `self.embed`, so attaching it flipped DocMemory into
neural dense-candidate mode, changed the merged candidate pool, and let
JEPA vectors answer empty-FTS no-answer queries (all 20 false positives).
Fixed 2026-12-20: `JEPAReranker.provides_candidates = False`, and
`DocMemory._vector_model_key` / `_embed_texts` ignore `.embed` when
`provides_candidates is False`, so JEPA is a pure reranker over the normal
candidate pool (test `test_jepa_reranker_does_not_enable_dense_candidates_or_bypass_refusal`
in `tests/test_jepa_doc_memory.py`).

An isolated rerank-only diagnostic (proxy exposing only `rerank`, baseline
candidate pool) shows the honest signal before/after the wiring fix:
lexical 1.000 all; raw JEPA 0.675 source / 0.5875 answer / refusal 1.000;
lex-score hybrid 0.5 (with or without title view) 0.975 source / 0.9375
answer / refusal 1.000; title-only 0.675 source / 0.5875 answer. No variant
beats or ties lexical (the benchmark questions are authored with exact
lexical anchors from section text, so lexical is at ceiling; N=100, 10
synthetic docs, no direct train-doc overlap). CPU JEPA reranking is ~10-17x
slower (28-95 ms median vs ~6 ms lexical). This is a negative result for
JEPA as the default Atom Zero document retriever; no capability claim.

### Slot/identifier scoring probe (2026-12-20)

No-retrain CPU probe (`probe_slot_id_qmax.py`) on the same qmax dim-256
checkpoint tested slot-level max similarity (max over query-slot x
doc-slot pairs), slot mean cosine, and an identifier/number-overlap boost
(calibrated on disjoint slice 660:720 where raw/hybrid were flat for every
lambda). On fresh literal slices 720/780/840 (180 queries): lexical 159,
default raw JEPA 142, slot_max 143, slot_mean_cos 142,
id_boost(lambda=.01) 144; lex-score hybrid default 158 and every hybrid
variant 158 (one below lexical). Lambda sensitivity only lifted raw up to
152 at lambda=.2, never hybrid. On the 50-query title-free paraphrase probe
(no title): lexical 47, raw default 37, slot_max 37, id_boost 39, hybrid
default/slot_max/id_boost all 47. Fresh semantic (title-view) stays 180/180
for every variant. No scoring-only change beats lexical or improves the
hybrid; residual errors are near-duplicate RESULT_CAVA_AGENT_SELFMAINT
documents sharing boilerplate lines with no unique numeric/technical token.

### Boilerplate label-noise and unique-line training probe (2026-12-20)

Stats on `docs[0:300]` long lines (`len > 60`): 14,212 occurrences, 13,136
unique to one training doc (92.43%), 1,076 duplicated across >=2 docs
(7.57%); 182 distinct long lines are duplicated (1.37% of distinct lines),
with PREREG boilerplate lines shared by 58-69 docs each. Unique long lines
per doc: min 1, median 21.5, mean 43.79. Held-out literal queries whose
selected line is already present in train docs: slice 300 13/60 (all
duplicated), 500 1/60, 660 0/60, 720 5/60 (none duplicated), 780 and 840
0/60. Hypothesis: an identical boilerplate line used as a query from doc A
is treated as a negative when it appears in doc B.

Controlled variant (temp `train_jepa_unique_lines.py`, checkpoint
`jepa_unique_lines_dim256_800.pt`, RTX 3050 170.4 s / wall 179.1 s, final
loss 0.0706 vs baseline 0.0138 not directly comparable; same 300 docs,
800 steps, batch 64, dim 256, heads 8, slots 2, seed 0, topic_positive,
literal_chunk, window_loss, query_max_window, train/eval overlap 0):
literal queries restricted to doc-unique lines (fallback least-shared lines
unused; semantic stem-title/lead rows and baseline RNG draw preserved).
Head-to-head on the same corpus snapshot (slices 300/500/660/720/780/840,
360 queries each; lexical literal 300/360 both, semantic 319/360 both):
raw literal JEPA 280/360 -> 279/360 (-1; slice 300 40->38, 500 59->58,
660 43->45, 720 flat 45, 780 flat 52, 840 flat 41); lex-score hybrid
300/360 -> 299/360 (-1; 300 42->39, 660 46->47, 840 46->47); raw semantic
342 -> 341 (-1); hybrid semantic 341 -> 338 (-3). Frozen title-free
paraphrase probe (reconstructed exact original slices; baseline reproduced
bit-for-bit): primary raw no-title 37 -> 36, lex-score hybrid 47 -> 47;
supplemental query_windows=False raw 33 -> 36 (+3), hybrid 46 -> 47 (+1);
semantic-title sanity primary a/b/c/d 87/116/105/115 -> 98/115/110/112
(title-view hybrid slightly lower). No genuine gain; not committed. Caveat:
the repo `docs/*.md` corpus was modified concurrently during evaluation
(958 docs then changed again at 12:24), so sorted slice indices drift
between sessions; baseline/new were compared head-to-head on the same
snapshot and the paraphrase baseline was frozen from recorded source paths.

### Token/slot late-interaction prototype (2026-12-20)

Temp prototype `train_jepa_late_slots8.py` (checkpoint
`jepa_late_slots8_dim256_800.pt`, RTX 3050 158.4 s): `SentenceJEPA` dim 256,
heads 8, slots 8 (baseline slots 2), same docs[0:300], 800 steps, batch 64,
seed 0, lr 1e-3, window_loss + query_max_window + literal_chunk +
topic_positive, InfoNCE T=0.07 + margin 0.2, SIGReg 0.1 on raw query slot
vectors + raw column means; no slot mean-pooling; score is ColBERT-style slot
MaxSim (mean over query (window,slot) vectors of max cosine over doc
(window,slot) vectors). Training loss: 2.9511 at step 0, 0.0981 at 200,
0.0383 at 700, final single-batch 0.3462 / last-50 mean 0.1363 (not directly
comparable to baseline final 0.0138); training_sources 300, eval overlap 0.
Because live `docs/` changed during the session, evaluation used a frozen
960-doc corpus mirror; baseline was re-evaluated on the exact same snapshot
with the unmodified harness (slice 300 parity verified). Head-to-head
literal across slices 300/500/660/720/780/840 (360 queries, title_view,
query_max_window, hybrid_weight 0.5): lexical 303; baseline raw 280; new raw
285 (+5/360 but still 18 behind lexical; per-slice +2,+2,+5,-1,-1,-2);
lex-score hybrid baseline 303, new 306 (+3/360 over lexical/baseline;
per-slice +/-1 noise); raw-hybrid 303 both, rank hybrid 299 vs 297, score
hybrid 301 vs 303. Semantic raw 341 -> 338 (-3), lex-score hybrid 340 -> 336
(-4; lexical semantic 318). Frozen title-free paraphrase (50 authored):
lexical 47; baseline raw/hybrid 37/36/47/47 -> new 35/35/48/48 (raw -2/-1,
hybrid +1). Frozen semantic title sanity: no-title body raw improves on
slice 500 (33 -> 41) but title-view/hybrid totals are unchanged. No genuine
gain: 8 learned slots do not fix residual near-duplicate identifier errors
and regress semantic probes slightly; no repo integration recommended.

### SADL retrieval-training probe (2026-12-20)

Temp trainer `train_jepa_retrieval_sadl.py` / checkpoint
`jepa_docs_retrieval_300_winloss_qmax_dim256_800_sadl0.1.pt` on the same
frozen 960-doc mirror, identical baseline config (dim256, slots2, heads8,
800 steps, batch64, seed0, topic_positive, literal_chunk, window_loss,
query_max_window) plus SADL weight 0.1 (`hidden = raw_query_windows`,
`endpoint = raw_mean[:64][query_owners]`,
`demand_reg = sigreg(endpoint.detach())`,
`demand_zero = sigreg(zeros_like(endpoint))`, loss += 0.1*sadl_supply;
endpoint detached). Training 192.0 s on RTX 3050, final total loss 0.4392,
last-50 means total 0.1531 / base 0.1327 / sadl 0.2034; training_sources
300, eval overlap 0. Held-out head-to-head on slices 300/500/660/720/780/840
(360 queries each, title_view, query_max_window, hybrid_weight 0.5):
literal raw JEPA 280 -> 281 (+1; slice 840 +6 offset by -5 elsewhere);
literal lexical 303 both, literal raw-hybrid 303 both; literal lex-score
hybrid 303 -> 307 (+4, driven by 500/720/780/840, -1 at 300; score hybrid
301 -> 300, rank hybrid 299 -> 295); semantic raw 341 -> 340 (-1), semantic
lex-score hybrid 340 -> 338 (-2), lexical semantic 318 both, semantic raw
hybrid 322 -> 319. Effective-rank/isostasy diagnostics on held-out mirror
docs 300:360 improved consistently: semantic query means 16.69 -> 19.84,
literal query means 31.49 -> 35.47, lead doc means 17.26 -> 20.36, doc lead
windows 14.92 -> 21.07, literal query windows 39.82 -> 47.69 (mean cosine
lower). Frozen title-free paraphrase probe: aggregate raw no-title
37 -> 35, title 36 -> 35, lex-score hybrid no-title 47 -> 47 and with title
47 -> 47; slice 300 raw -4, slice 500 raw +2. SADL improves embedding
health/effective rank consistently but yields no genuine retrieval gain;
not integrated.

### Low-lexical semantic benchmark (2026-12-20)

Temp `jepa_semantic_bench`: frozen 960-doc mirror, evaluation slice 300:960
(660 held-out docs, 3,533 chunks; checkpoint training sources 0:300, zero
overlap). 113 authored queries, one per distinct held-out doc (indices
410-959), body content only, frozen before JEPA evaluation (sha256
`a8f1be38...`): 0 stem/title-token violations, 0 digits, 0 code-like
identifiers; mean exact body content-word overlap 7.41 (mostly generic),
81/113 have at least one rarer body-word overlap, so paraphrase-hard rather
than token-disjoint. Lexical baseline `DocMemory.search(query, k=8)` with no
JEPA reranker: top-1 **32/113 (28.32%)**, candidate recall@8 **69/113
(61.06%)**, target absent from top-8 entirely **44/113 (38.94%)**, in-pool
lexical misses available to a reranker 37/113; same-pool reranking is capped
at 61.06% recall. Results on the same 8-hit pool:

| method | top-1 | fixed lexical misses | broke lexical hits | net |
|---|---:|---:|---:|---:|
| lexical baseline | **32/113** | - | - | - |
| raw JEPA, qwin off | 20/113 | 11 | 23 | -12 |
| raw JEPA, qwin on | 19/113 | 9 | 22 | -13 |
| raw JEPA, title on (qwin off/on) | 19/113 | 10/9 | 23/22 | -13 |
| hybrid 0.5, qwin off (title off/on) | 26/113 | 6 | 12 | -6 |
| hybrid 0.5, qwin on (title off/on) | **31/113** | 5 | 6 | -1 |

Best hybrid with query-windows is 31/113, still one below lexical; raw JEPA
is 12-13 below; title view is effectively neutral; query-windows helps the
hybrid (26 -> 31) but not enough. Conditional on target in pool, lexical
top-1 32/69 (46.38%) vs best hybrid 31/69 (44.93%). The 44/113 queries with
target absent from lexical top-8 cannot be fixed by same-pool reranking;
recall@8 here measures lexical pool recall, not JEPA dense-retrieval recall.
Caveats: one author, titled held-out docs not random, N=113 (69 in-pool, 37
rerank-eligible), frozen snapshot, one checkpoint, lexical baseline includes
DocMemory's deterministic hashed-char-ngram rerank rather than pure BM25. No
capability claim. A genuinely different JEPA branch would need dense
candidate generation to reach the 44 absent targets, not only reranking.

### Dense candidate-pool probe (2026-12-20)

Temp `jepa_dense_pool` on the same frozen mirror and 113-query low-lexical
set (query SHA `a8f1be38...` verified; lexical baseline reproduced exactly
32/113 top-1, 69/113 recall@8, 44/113 targets absent). Dense-only JEPA over
all 3,533 chunks / 55,853 windows: top-1 **3/113**, recall@8 **10/113**;
the three dense top-1 hits were already lexical top-1 hits, so dense fixed 0
and broke 29. Dense top-8 surfaced **3/44** lexical-absent targets
(`sem_033` rank 1, `sem_082` rank 3, `sem_111` rank 3); only 4/44 were in
dense top-16 and 8/44 in top-32, median absent-target rank 138. Union pools:
`lex8+dense8` mean size 15.88 (14-16), `lex8+dense4` 11.91 (10-12),
`lex8+dsrc8` 15.89; pool recall 69 -> **72/113**. Union reranking
(`lex8+dense8`): lexical 32/113 top-1; raw JEPA 3/113 (-29); hybrid 0.5
23/113 (-9) with 3 fixed (1 absent + 2 in-pool) / 12 broken, net -9; hybrid
using original lexical scores 22/113 (-10). `lex8+dense4` gives the same
top-1 23/22 with only 2 absent targets entering the pool. The union hybrid
does recover `sem_033` to top-1 and ranks `sem_082`/`sem_111` at rank 1, but
breaks 12 lexical top-1 hits (including same-pool fixes). Same-pool hybrid
with original lexical scores remains 31/113; recomputing lexical scores over
the 8-hit pool gives 33/113. Dense candidate generation can surface a few
lexical-absent targets, but precision/ranking is not sufficient; not
integrated. Caveats: N=113 (one recovered top-1), one checkpoint, frozen
mirror, source-level metric, max-window long-chunk bias, dense-only has no
BM25 component; no capability claim.

### Paraphrase-lite query augmentation dense probe (2026-12-20)

Temp `jepa_dense_aug` on the frozen 113-query / 3,533-chunk low-lexical
benchmark. Mirror-integrity note: the shared `jepa_late_mirror/docs` had
drifted to 457 docs (missing 104/113 query targets and 191/300 baseline
training docs); an exact 960-doc snapshot was reconstructed under the temp
dir from repo docs minus post-freeze PREREG/RESULT docs plus surviving old
mirror copies, validated against baseline `training_sources` 300/300,
query SHA `a8f1be38...` unchanged, 3,533 chunks / 55,853 windows and cached
baseline doc-window embeddings bit-identical (max diff 0.0), baseline dense
report reproduced exactly (3/113 top-1, 10/113 recall@8).

Trainer `train_jepa_paraphrase_lite.py` + `paraphrase_lite.py`: same
architecture/objective as qmax baseline (dim256, heads8, slots2, 800 steps,
batch64, seed0, InfoNCE + margin 0.2 + window_loss + query_max_window +
SIGReg 0.1, same-source masking), RTX 3050 249.14 s, final loss 0.2599,
last-50 mean 0.2237; query mix 50% literal / 25% original title / 25%
paraphrase-lite (mask ~50% content words: 53.7% drop, 45.2% generic
placeholder, 1.1% simple synonym; 2,400 candidates from 300 train docs, zero
title-token overlap, zero literal duplicate; training_sources 300, eval
overlap 0). Dense evaluation on the 113 low-lexical queries: baseline dense
top-1 3/113, recall@8 10/113 (chunk-list and distinct-source) vs paraphrase-
lite **top-1 6/113 (+3)**, **recall@8 15/113 chunk-list (+5) / 16/113
distinct-source (+6)**; lexical baseline remains 32/113 top-1, 69/113
recall@8, 44 absent. McNemar exact two-sided p=0.508 (top-1, 9 discordant)
and p=0.238 (distinct-source recall@8, 18 discordant): modest single-seed
exploratory signal, not statistically secure. Target source median rank
138 -> 72; lexical-absent 44 recovered into dense top-8: 3/44 baseline ->
5/44 new (2 dense top-1); union pool recall lexical 69 -> baseline 72 ->
new 74/113. Same-pool standard slices (fresh baseline vs new, 360+360):
literal raw JEPA 280 -> 284 (+4), literal lex-score hybrid 303 -> 309 (+6),
literal raw-hybrid 303 tie, semantic raw 341 tie, semantic lex-score hybrid
340 -> 336 (-4; slice 500 56 -> 52), semantic raw-hybrid 322 -> 324 (+2).
Caveats: single seed, rule-based templates occasionally ungrammatical with
leftover digits/identifiers, synonyms only ~1% of masked tokens, and title
queries now use body-lead chunk positives rather than baseline title-heading
lead, so paraphrase-only and multi-seed ablations are needed. First modest
positive JEPA dense-recall signal; still far below lexical and not
integrated; no capability claim.

### Paraphrase-lite seeds and paraphrase-only ablation (2026-12-20)

Robustness check on the same frozen 113-query benchmark; training runs
sequential on RTX 3050 (239.5 s and 236.2 s for seeds 1/2; 243.1 s for
paraphrase-only), generator stats/overlap verified. Paraphrase-lite seeds
0/1/2 dense top-1 = 6/6/4 vs baseline 3 (mean 5.33, +2.33), recall@8 chunks
15/21/19 vs 10 (mean 18.33, +8.33), distinct-source 16/21/19 vs 10 (mean
18.67, +8.67); exact McNemar p top1 .508/1.0/.. (not significant), recall
chunks .332/.052/.078 (distinct .238/.052/.078). Paraphrase-only seed 0
(50% literal / 50% paraphrase, no title) gives top-1 7 (+4), recall@8
chunks/distinct 23 (+13), McNemar p .289 top-1 and .0106 recall (nominal
only, not Bonferroni-safe; 18 fixed / 5 broken). Caveats: top-1 hit sets
are pairwise disjoint across seeds and all 3 paraphrase-lite seeds break all
3 baseline top-1 hits; recall fixes are mostly seed-specific (only `sem_080`
newly recalled in all 3 seeds; 32 fixes in exactly 1 seed; pairwise Jaccard
0.08-0.21); median source rank 138 -> 72/71/70 (paraphrase-lite seeds) / 53
(paraphrase-only); union lexical-top8+dense-top8 recall 72 -> 74/75/77/74;
lexical-absent 44 dense top-8 recovery 3 -> 5/6/8/5. Standard slices
(/360): paraphrase-lite seeds literal raw 280 -> 284/282/285, literal
lex-score hybrid 303 -> 309/303/301, semantic raw 341 -> 341/340/342,
semantic lex-score hybrid 340 -> 336/336/337 (all lose slice 500 56 ->
52/52/53); paraphrase-only regresses broad slices (literal raw 275 -5,
semantic raw 325 -16, semantic lex-score hybrid 331 -9). Verdict:
aggregate dense recall direction is consistent across seeds and the
paraphrase-only ablation supports paraphrase-lite as the driver, but the
gain is noisy/per-query unstable and not a robust capability; further seeds,
title-only/dose controls and slice trade-off accounting needed; not
integrated.

### Learned lexical-channel prototype (2026-12-20)

Temp `LexChannelJEPA` (`lexchan_jepa_lib.py`, `train_jepa_lexchan.py`,
checkpoint `jepa_docs_retrieval_300_winloss_qmax_dim256_800_lexchan_hash256_gated.pt`,
SHA256 `89a3630d...`): each 32-token window keeps the normal JEPA slot-mean
(dim 256) and adds a trainable identifier-aware lexical residual inside the
same embedding — fixed 256-bin signed hash of token unigrams + char trigrams
+ token bigrams with identifier prior (digits 2.5x, underscores 1.8x,
all-caps 1.5x), L2-normalized, then trainable `Linear(256->256)` -> L2 ->
per-dim gate (init 1.0); `z = slot_mean + gate * lex_unit`, jointly trained
with the exact baseline objective/budget (300 docs, batch 64, 800 steps,
seed 0, dim 256, window_loss + query_max_window + topic_positive +
literal_chunk + SIGReg 0.1). RTX 3050 training 228.22 s, final loss 0.4144,
last-50 mean 0.1371, training_sources 300, overlap 0 on all slices; evaluated
head-to-head on the frozen 960-doc mirror. Learned lexical branch norm
~0.97 vs JEPA norm ~15.99 (~6% of fused norm), gate absmean 0.967.
Fresh-mirror literal top1 /360: lexical 303, baseline raw 280, new raw 276,
baseline fixed lex-score hybrid 303, new fixed hybrid 305 (+2/360 = 0.56pp,
noise; post-hoc fixed blend, not learned fusion); semantic raw 341 -> 340,
lex-score hybrid 340 -> 338, semantic raw-hybrid 322 -> 318. Per-slice
literal (lex / baseline raw / new raw / baseline hybrid / new hybrid):
300 39/40/38/42/40; 500 59/57/56/59/60; 660 49/43/42/47/48;
720 50/45/43/50/51; 780 57/53/51/57/56; 840 49/42/46/48/50. Gate-off
ablation (same checkpoint, lexical gate zeroed): raw 279, fixed hybrid 304,
semantic 340 — the lexical channel changes raw literal by -3 and fixed
hybrid by +1; retrained backbone alone is 279 vs baseline 280. Frozen
title-free paraphrase (50): lexical 47; baseline raw no-title/title 37/36
-> new 32/32; lex-score hybrid 47/47 -> 48/48; semantic raw no-title
87/120 -> 100/120 (+13 positive body-semantic signal) but title-view
116 -> 115. Net negative/neutral; not integrated.

## SADL ablation (first step-probe run)

`research/jepa_vs_lm.py --sadl-weight` now applies `sadl_supply` to every
JEPA step: hidden = encoder states H, endpoint = predicted latents Z, demand
D(Z) = SIGReg(Z) with D(0) = SIGReg(zeros), supply over excitation and
transmission. Every run also reports `collapse_metrics`. At 800 steps, seed 0,
depth 4 (14.38M parameters, RTX 3050):

| run | final loss | hidden_std | eff. rank | energy frac. | mean cosine | depth 4 | depth 8 | seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| JEPA, no SADL | 4.545 | 0.647 | 4.19 | 0.858 | 0.139 | 0.084 | 0.0723 | 76.9 |
| JEPA + SADL 0.1 | 4.598 | 0.780 | 18.27 | 0.840 | 0.159 | 0.107 | 0.0664 | 132.3 |

SADL raises the encoder effective rank 4.4x (4.2 to 18.3) and lifts depth-4
accuracy from 0.084 to 0.107, while depth-8 stays at chance (0.066 vs 0.072);
one seed and 800 steps is only a collapse-diagnostic positive sign, not a
capability result. The SADL run also takes 1.7x longer per step because the
demand readout is recomputed twice per step.

At 1500 steps over seeds 0 and 1 (same 14.38M model, depth 4):

| seed | SADL | eff. rank | hidden_std | depth 4 | depth-4 halting | depth 8 |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 5.85 | 0.630 | 0.1328 | 0.1719 | 0.0742 |
| 1 | 0 | 4.84 | 0.634 | 0.1250 | 0.1758 | 0.0566 |
| 0 | 0.1 | 21.01 | 0.723 | 0.1504 | 0.1738 | 0.0742 |
| 1 | 0.1 | 31.42 | 0.834 | 0.2109 | 0.2539 | 0.0527 |

The SADL runs raise the encoder effective rank about 4.9x (4.8-5.9 to
21-31) and depth-4 accuracy on both seeds (mean 0.1289 to 0.1807, +0.052);
the halting readout moves 0.1739 to 0.2139. Depth-8 stays at chance (0.065
to 0.064) and the SADL run costs 1.7x per step (142 s to 243 s). Two seeds
at 1500 steps is a consistent collapse-and-in-distribution accuracy signal on
this synthetic task, not a capability result, and depth extrapolation is
unchanged.

At 2000 steps over seeds 0 and 1 (same model, depth 4):

| seed | SADL | eff. rank | hidden_std | depth 4 | depth-4 halting | depth 8 | seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 7.88 | 0.658 | 0.1719 | 0.1758 | 0.0938 | 190.4 |
| 1 | 0 | 4.81 | 0.617 | 0.1836 | 0.1738 | 0.0918 | 187.9 |
| 0 | 0.1 | 27.62 | 0.785 | 0.2559 | 0.2520 | 0.0703 | 325.4 |
| 1 | 0.1 | 30.90 | 0.859 | 0.2578 | 0.2734 | 0.0586 | 333.6 |

The gain grows with training: effective rank mean rises from 6.35 to 29.26
(~4.6x), depth-4 accuracy from 0.1778 to 0.2569 (+0.079) and the halting
readout from 0.1748 to 0.2627 on both seeds; depth-8 stays near chance
(0.0928 to 0.0645) and per-run time grows from 189 s to 329 s (1.74x). No
depth-extrapolation gain is observed on this 32-state ring at these budgets.

## Sources

- LeCun, 2022, *A Path Towards Autonomous Machine Intelligence*.
- Assran et al., 2023, arXiv:2301.08243 (I-JEPA).
- Bardes et al., 2024, arXiv:2404.08471 (V-JEPA); V-JEPA 2, arXiv:2506.09985.
- Balestriero and LeCun, 2025, arXiv:2511.08544 (LeJEPA, SIGReg).
- Elshabrawy, Utiyama, Aji, 2026, arXiv:2611.40377 (StepJEPA; v3, 9 Dec 2026).
- Balestriero and LeCun, 2026, arXiv:2611.41696 (Platonic Reasoning).
- Goswami, Krishnamurthy, Rabbat, Khorrami, LeCun, 2026, arXiv:2612.13857
  (EgoExoWM).

## Round2 held-out slices and dose/title controls (2026-12-20, temp-only)

Following the exploratory paraphrase-lite signal, round2 froze **before any
scoring/training** two independent held-out slices over the reconstructed
960-doc mirror: 200 semantic paraphrase-lite queries (SHA-256
`46b32d2a12953f25f24400107acaf03d519426530e9f2a57ec79b7edaa15019d`) and
200 literal queries (SHA-256
`c9ca2d276e502faf8c3266caf9af57f8994c5fac754adee1dc308246bc344340`), with
target docs sampled from the 547 eval docs disjoint from all 113 discovery
target docs (0 discovery/train/target overlaps, 0 duplicate or forbidden-title
queries; discovery SHA `a8f1be38...` unchanged). All artifacts are temp-only
under `C:\Users\biris\AppData\Local\Temp\opencode\jepa_dense_aug\round2`
(`REPORT.md`, `summary.json`, provenance/eval/slice artifacts). No repo code
changed and no integration or capability claim follows.

### New checkpoints (same architecture, 800 steps, RTX 3050, sequential)

| checkpoint | mix L/T/P | seed | train s | final loss | last-50 mean |
|---|---:|---:|---:|---:|---:|
| lite s0/s1/s2 (existing) | 32/16/16 | 0/1/2 | 249/240/236 | .260/.234/.270 | .224/.224/.217 |
| paraphrase_only s0 (existing) | 32/0/32 | 0 | 243 | .194 | .203 |
| title_only (new) | 32/32/0 | 0 | 233 | .161 | .143 |
| paraphrase_only seed1 (new) | 32/0/32 | 1 | 257 | .182 | .226 |
| no_title_half_para (new) | 48/0/16 | 0 | 280 | .417 | .245 |
| paraphrase_lite seed3 (new) | 32/16/16 | 3 | 275 | .108 | .211 |

All runs verified overlap 0 against all three slices. Caveat: role mix fixes
per-batch fractions rather than baseline's random per-row 50/50, and no
literal-only control was trained.

### Held-out semantic 200 (baseline dense 67 top1, 108 rec@8 chunks / 109 distinct; lexical 129/159/159)

| variant | top1 | rec@8 chunks | rec@8 distinct | exact p top1 / chunks / distinct |
|---|---:|---:|---:|---|
| lite s0 | 102 (+35) | 158 (+50) | 159 (+50) | 5.1e-6 / 3.2e-12 / 1.0e-11 |
| lite s1 | 99 (+32) | 156 (+48) | 156 (+47) | 1.4e-5 / 5.6e-10 / 2.1e-9 |
| lite s2 | 98 (+31) | 154 (+46) | 154 (+45) | 3.3e-5 / 1.2e-10 / 5.7e-10 |
| lite s3 | 108 (+41) | 152 (+44) | 153 (+44) | 1.7e-7 / 2.4e-9 / 5.2e-9 |
| **lite 4-seed mean** | **101.75 (+34.75)** | **155.0 (+47.0)** | **155.5 (+46.5)** | all above baseline |
| paraphrase_only s0 | 107 (+40) | 159 (+51) | 159 (+50) | 4.7e-8 / 5.7e-12 / 3.0e-11 |
| paraphrase_only s1 | 103 (+36) | 159 (+51) | 159 (+50) | 4.8e-6 / 1.7e-12 / 1.0e-11 |
| title_only s0 | 77 (+10) | 122 (+14) | 123 (+14) | 0.143 / 0.029 / 0.029 (uncorrected) |
| no_title_half_para s0 | 106 (+39) | 160 (+52) | 160 (+51) | 1.5e-7 / 9.1e-13 / 5.7e-12 |

- Hit identity is shared here across seeds: lite 4-seed top1 pairwise
  intersections 79-86, 67 queries hit by all 4, 24 newly fixed in all 4, only
  `held_sem_109/125/149` broken in all 4; recall chunks 122 hit by all 4,
  31 fixed in all 4, only `held_sem_160` broken in all 4. Paraphrase-only s0/s1
  share 86 top1 hits and 45 newly fixed recall chunks.
- Title is not necessary: `title_only` gains only +10 top1 (ns) and +14 recall
  (nominal p=.029) and is worse than baseline on discovery (1 top1 / 9 rec);
  `no_title_half_para` with fixed 12,800 paraphrase draws and no title reaches
  106 top1 / 160 rec. Doubling paraphrase to 25,600 (paraphrase-only) adds no
  held-out semantic gain beyond 12,800 (159 rec) and worsens slices.
- Caveat: this slice is generator-in-distribution (same paraphrase-lite
  generator family as training, ~50% content words retained verbatim,
  positive overlap mean .9905). Dense top1 108/200 still trails lexical
  129/200, though lexical top8 + dense top8 union recall grows from 159 to
  171-180 (+12..+21).

### Discovery 113 and held-out literal control

- Discovery 113: lite 4-seed mean top1 5.0 vs baseline 3, rec@8 18.25 vs 10
  (seed3 4/18; s0 6/15, s1 6/21, s2 4/19); hit identity remains seed-specific
  (0 top1 hit by all 4 seeds; all 3 baseline top1 hits broken; 4 recall chunks
  broken in all 4; only 1 chunk fixed in all 4). paraphrase_only s0/s1 7/23 and
  9/23 top1/rec (s1 nominal p=.024 chunks / .016 distinct); title_only 1/9/10
  (no gain); no_title_half_para 5/19/19.
- Held-out literal 200 (baseline 130 top1, 168 rec; lexical 156/188): lite
  s0-3 top1 135/135/128/130 (+5/+5/-2/0; p .33/.33/.83/1.0), rec@8 chunks
  171/171/175/172 (+3/+3/+7/+4; only s2 p=.039 nominal). Paraphrase-only s0/s1
  top1 126/127 (-4/-3); title_only 136, no_title 131. No systematic literal
  regression on this slice.

### Standard-slice regression check (360 literal + 360 semantic / slice set)

| /360 top-1 | base | lite s0 | s1 | s2 | s3 | title | no-title | para-only s0 | para-only s1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| literal raw JEPA | 280 | 284 | 282 | 285 | 281 | 285 | 279 | 275 | 278 |
| literal lex_score hybrid | 303 | 309 | 303 | 301 | 304 | 305 | 303 | 302 | 300 |
| semantic raw JEPA | 341 | 341 | 340 | 342 | 342 | 342 | 336 | 325 | 333 |
| semantic lex_score hybrid | 340 | 336 | 336 | 337 | 339 | 336 | 331 | 331 | 329 |
| semantic raw hybrid | 322 | 324 | 321 | 319 | 322 | 320 | 318 | 319 | 319 |

Paraphrase-lite has a small consistent semantic lex_score hybrid regression
(-4/-4/-3/-1, mean -3/360) despite positive literal raw (+1..+5) and neutral
semantic raw; paraphrase-only and no-title carry broader semantic regressions
(semantic raw -5/-8/-16; hybrid -9/-9/-11). No variant is integrated.

**Verdict (2026-12-20):** the held-out slice confirms strong
in-distribution generator-fit gains for paraphrase-bearing JEPA training, with
shared hit identity across seeds on held-out queries; but authored-query hits
remain seed-specific, dense top1 still trails lexical, and standard-slice
trade-offs persist. This warrants follow-up on free-form/abstractive queries
and applied candidate-union evaluation, not integration or any capability claim.

## Round3 free-form transfer and applied DocMemory evaluation (2026-12-20, temp-only, CPU-only)

Round3 tested whether the round2 in-distribution paraphrase gain transfers to
free-form queries and to actual Atom Zero DocMemory retrieval. All work is
temp-only under
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_dense_aug\round3`
(`REPORT.md`, `summary.json`, `applied_eval_report.json`, `freeform_queries.json`,
`freeform_provenance.json`, `applied_harder_slice.json`). No repo changes, no
integration, no capability/ASI/Terminal-Bench claim.

### Frozen free-form slice (frozen before scoring)

120 queries (60 factual + 60 abstractive) over 120 distinct mirror docs chosen
from the 347 docs disjoint from discovery 113 and round2 200 targets (all
train/discovery/round2 target overlaps 0; query-string overlap 0; duplicate 0;
forbidden title overlap 0; no paraphrase_lite template/mask machinery).
Freeze script SHA `69ccf22e...`; queries SHA-256
`559573bb01a981b9b8153c134573790489c7b9783f7403a68b1d94eaf31fbc8a`.
Content-word overlap with target doc mean .3811 (mask-like 61.9%), chunk mean
.2778 (72.2%), longest verbatim run mean 1.74 / max 3. Discovery and round2
query SHAs verified unchanged before/after every eval; all 8 checkpoints
reproduced discovery and round2 reports 100% exactly and had overlap 0.

Applied slice: 120 answerable free-form queries over 120 real mirror docs
(971 DocMemory chunks) + 20 out-of-corpus no-answer queries, frozen SHA-256
`5f18689d1dbab82c00b99a2e09b0b93849ae01de10561c40d03af40d28f98fdd`.

### Free-form dense results (120 queries; lexical baseline top1 30, rec@8 66, absent 54)

| variant | top1 | rec@8 chunks | rec@8 distinct | exact p top1 / chunks / distinct |
|---|---:|---:|---:|---|
| baseline dense | 0 | 5 | 5 | ? |
| lite s0 | 5 (+5) | 14 (+9) | 14 (+9) | .0625 / .0490 / .0490 |
| lite s1 | 3 (+3) | 8 (+3) | 8 (+3) | .250 / .581 / .581 |
| lite s2 | 3 (+3) | 12 (+7) | 13 (+8) | .250 / .144 / .0963 |
| lite s3 | 4 (+4) | 15 (+10) | 15 (+10) | .125 / .0309 / .0309 |
| lite 4-seed mean | 3.75 | 12.25 | 12.5 | all above baseline, none Bonferroni |
| paraphrase-only s0/s1 | 6 / 2 | 13 / 7 | 13 / 7 | s0 top1 .0313 |
| title-only | 0 | 9 | 9 | 1.0 / .388 / .388 |
| no-title half-para | 4 | 10 | 10 | .125 / .267 / .267 |

- 8 variants x 3 metrics = 24 uncorrected tests; Bonferroni threshold .0021,
  **none survives** (smallest raw p .0309). Top1 hits are seed-specific: 0 of
  120 hit by all 4 lite seeds, only 11 hit by any (8 in one seed); recall
  chunks 0 in all 4, 36 in any; all 4 break the same 4 of 5 baseline hits.
- Absolute level remains weak: best dense 6/120 top1 and 15/120 rec@8 vs
  lexical 30/66; union pool lexical top8 + dense top8 moves only 66 -> max 70;
  dense top1 on 54 lexical-absent queries is at most 1. Factual/abstractive
  tiers both tiny (lexical top1 17/13; lite mean ~1.5/2.25).
- **Interpretation:** the large round2 generator-in-distribution gain does
  not transfer into meaningful free-form/abstractive retrieval capability.

### Applied DocMemory evaluation (CPU-only; CUDA disabled)

Current repo `JEPAReranker.provides_candidates=False` was used (`repo_*`); a
temp-only subclass with `provides_candidates=True` (`temp_dense_*`) was used
to expose JEPA dense candidates. All three checkpoints (baseline dense, lite
s0, lite s3) load cleanly via `load_embedder`/`SentenceJEPA`/`load_jepa` with
0 benchmark-doc/target overlap.

- Saturated `atomzero-document-v1` (10 docs, 80 answerable + 20 no-answer):
  lexical baseline **1.000** on source/locator/answer/citation/refusal. Repo
  JEPA-only baseline .675/.5875/.5875/.5875, hybrid .975/.9375/.9375/.9375,
  hybrid+title same; lite s0 repo hybrid .9625 all four; lite s3 repo hybrid
  .975/.9625; temp dense hybrid with refusal-enabled subclass collapses
  refusal to .50-.85 and still <= lexical. No gain; JEPA-only/hybrid add 27-49
  ms median.
- Frozen harder real-mirror slice (120 answerable + 20 no-answer; 120 docs,
  971 chunks): lexical **.425 source / .3583 locator / .375 answer / .325
  citation / .35 refusal**. Best repo hybrid baseline .325/.275/.292/.258/
  .35 (JEPA-only .108); lite s0 repo hybrid .350/.283/.325/.267/.35;
  lite s3 repo hybrid .317/.233/.275/.217/.35 (JEPA-only .208). Temp
  dense-enabled hybrids reach at most .342/.275/.300/.258 but refusal
  collapses to .05-.20. No variant beats lexical on any end-to-end metric;
  JEPA variants 103-208 ms median vs lexical 38.6 ms. Candidate-pool
  recall@8/@20 union adds only ~+.05 source@8/+ .07 source@20 over lexical
  (.75/.85 -> .80/.917 seed0) but pool remains weak and end-to-end loses.
- Empty-FTS OOV probe (`qxvblorp zzzz flurbwibble`): current repo lexical +
  JEPAReranker variants all return 0 hits on both corpora (refusal preserved);
  temp dense-enabled subclass returns 0 on benchmark but 2/2/1 hits on harder
  corpus (refusal bypass). Parse errors 0, missing fields 0, all scores finite.

**Verdict (2026-12-20):** free-form transfer is small, seed-specific and not
statistically significant after multiple-comparison correction; applied
Atom Zero DocMemory evaluation shows no accuracy gain and refusal/latency
risks for dense-enabled variants. **No integration, no capability claim;**
further work needs a different objective/embedding that clears frozen
free-form and real-doc accuracy vs lexical/union without refusal collapse.

## Round4 lexical-aware hybrids, hard negatives, diagnosis and applied calibration (2026-12-21, temp-only)

Round4 diagnosed the free-form gap and tried two genuinely different
objectives on the local RTX 3050 (800 steps, seeds 0-1): paired hard-negative
contrast (32 lexical-IDF-neighbor pairs per batch, top-3 margin) and
`HybridJEPA` (`hybrid_idf_head`: learned `lex_proj(512->256)` over a hashed
token-IDF vector + gate, added to slot latents). All artifacts are temp-only
under `C:\\Users\\biris\\AppData\\Local\\Temp\\opencode\\jepa_dense_aug\\round4`
(`REPORT.md`, `summary.json`, provenance/eval/slice/hybrid artifacts). No repo
edits, no integration, no capability/ASI/Terminal-Bench claim.

### Frozen validation slice and diagnosis

New 60-query/60-doc validation slice (30 factual + 30 abstractive; docs
disjoint from training, discovery, round2 and round3 targets; SHA-256
`d6ce87cf65de543d245ccef0b6d8c456a967cd177a9dd5d5861ba38f1e613509`, applied
slice `288e3093c9877cbea1ca597cacc5c6fde330e6c7cec8c9d34c8726b6bdbff847`;
all prior SHAs unchanged; content overlap target doc .3302/chunk .2613).
Diagnosis on validation (post-hoc same pattern on frozen round3 freeform):
- Dense under-uses content-word lexical evidence: baseline top1 predicted
  chunk overlap .0835 vs target chunk .2613; failures .0738 vs .2577. Top1
  score mean .610 vs target .353, margin .2575 (stays .255-.269 across
  paraphrase variants); paraphrase fixes median source rank 261 -> 134-175
  but not margin/top1.
- Target evidence chunk is best chunk in its own doc only 37-53% of the time;
  target chunk vs source rank correlation .996-.999.
- Not title/lead-chunk/hub/boilerplate bias (top1 first-chunk rate .12-.23,
  title overlap ~0, 50-58 unique top1 docs/60).

### New checkpoints and frozen dense protocol tables (top1 / rec@8 chunks)

| protocol (baseline; lexical) | paired_hardneg s0 | paired_hardneg s1 | hybrid_idf s0 | hybrid_idf s1 | prior lite 4-seed mean |
|---|---:|---:|---:|---:|---:|
| freeform 120 (0/5; 30/66) | 1/12 | 0/10 | **6/21** | 2/19 | 3.75/12.25 |
| discovery 113 (3/10; 32/69) | 4/17 | 5/26 | 6/23 | 11/25 | 5.0/18.25 |
| round2 semantic 200 (67/108; 129/159) | 109/162 | 95/159 | 106/163 | 108/164 | 101.75/155 |
| round2 literal 200 (130/168; 156/188) | 136/172 | 131/172 | 132/173 | 131/172 | 132/172.25 |
| validation 60 (2/5; 14/32) | 1/3 | 0/4 | 2/9 | 2/3 | 0-1/4-6 |

- Hybrid mean freeform top1 4.0 / rec@8 20.0 vs lite 12.25 and baseline 5
  (s0 p=.0313 top1 / .000855 rec; s1 p .50 / .00434); hybrid top1 6+2/120
  hits are disjoint across seeds; recall shares 9 queries / 8 fixed in both
  (`ff_024, 075, 079` broken in both). Paired hard-negatives mean 0.5 top1 /
  11.0 rec@8 on freeform (validation flat), though discovery/round2 recall
  improves.
- 4 variants x 3 metrics x 4 frozen test slices = 48 tests (Bonferroni
  .00104): only hybrid s0 freeform rec@8 (.000855) barely survives plus
  round2 semantic rec p's; freeform top1, discovery rec (.0025-.011), hybrid
  s1 freeform do not. Absolute freeform level remains weak: hybrid mean 4
  top1 / 20 rec@8 vs lexical 30/66 (best dense 6/21), 3.3%/16.7% vs
  25%/55%; union pool lexical 66 only reaches ~70-77.
- Standard slices (360 literal + 360 semantic): all four new checkpoints keep
  literal raw neutral (0/+1) and semantic raw neutral (0/+1) with the same
  mild semantic lex_score hybrid regression **-3/-4** as prior paraphrase-lite;
  lexical/literal raw hybrid/semantic lexical unchanged (303/303/318); no
  broad regression.
- Training: paired s0/s1 238/296 s (last-50 loss .2267/.2035, NCE .208/.187,
  margin .018/.016); hybrid s0/s1 248/311 s (last-50 .1887/.1967, NCE
  .169/.176, margin .020/.021; lex gate .75 -> .878/.881); all 50/25/25,
  overlap 0 on all slices, query SHAs verified.

### Applied refusal-safe calibrated hybrid

Hybrid policy calibrated ONLY on validation applied slice (60 docs/60q/20
no-answer), then frozen on round3 harder slice (120 docs/971 chunks/120q/20
no-answer) with repo `JEPAReranker.provides_candidates=False` and lexical
precheck returning `[]` on empty FTS. Selected baseline_dense lexical_weight
.95, confidence threshold .3878 (changed fraction .30; policy SHA
`20a1282e...`): validation source .5833 (+.0333), locator .5167, answer
.5000, citation .4833, refusal .55 unchanged, OOV refused.
On frozen test: lexical and calibrated hybrid both **.425 source / .3583
locator / .375 answer / .325 citation / .35 refusal**; 37/140 queries
reranked, 0 top1 source wins / 0 losses; latency median 40.94 ms vs 36.08,
p95 272.6 vs 48.9, OOV probe 0 hits/refused. Candidate pool recall@8/@20
lexical .75/.85 -> lexical+dense union .80/.917 (seed0) but end-to-end top1
unchanged. **Validation gain did not replicate; no applied gain.**

**Verdict (2026-12-21):** hybrid token-IDF head is the first JEPA variant
improving every frozen dense protocol (freeform rec@8 mean 20.0 vs 12.25
lite and 5 baseline; discovery top1 8.5 vs 3; round2 semantic 107/163.5 vs
67/108), but validation top1 is flat (2/2), absolute freeform remains far
below lexical (4/30 top1, 20/66 rec@8), top1 hits seed-specific, and applied
hybrid ties lexical with latency cost. JEPA dense is not competitive enough
for Atom Zero integration or a capability claim; only the lexical-aware
hybrid encoder direction merits small further validation work (more seeds,
validation top1 gain, much closer freeform/union performance, standard-slice
non-regression, applied end-to-end gain without refusal/latency cost);
otherwise keep lexical/BM25 primary.

## Round5 hybrid_idf validation selection: NO-GO (2026-12-21, temp-only)

Round5 pre-registered a validation-only selection plan (`round5/PREREG.md`,
SHA-256 `cd66511e...a921`) with all seven frozen slice SHAs verified unchanged
before/after and 300-train/660-eval partition overlap 0. All work is temp-only
under `C:\Users\biris\AppData\Local\Temp\opencode\jepa_dense_aug\round5`
(`REPORT.md`, `summary.json`, `commands_round5.md`, `verification_round5.json`
`ok: true`). No repo edits, no integration, no capability/ASI/Terminal-Bench
claim.

### Training (4 sequential RTX 3050 runs, nvidia-smi checked)

| checkpoint | final loss | last-50 mean | gate | train s | notes |
|---|---:|---:|---:|---:|---|
| hybrid_idf_seed2 | .2250 | .1969 | .8731 | 239.4 | 2nd-seed extension |
| hybrid_idf_seed3 | .0713 | .1802 | .8856 | 249.9 | 3rd-seed extension |
| hybrid_idf_seed4 | .2259 | .1824 | .8772 | 245.8 | 4th-seed extension |
| hybrid_idf_chunkneg_seed0 | .2003 | .2415 | .8808 | 367.4 | 51,027/51,200 of rows (99.66%) extra same-doc chunk negative, distinct-doc batches, positive same-source mask kept, extra columns unmasked |

All frozen dense/applied target slices have 0 train overlap and query SHAs
verified. `hybrid_idf_chunkneg` also adds a same-doc chunk negative per row;
it got 3/60 validation top1 but only 5/60 rec@8.

### Pre-registered validation selection (60 queries; baseline dense top1 2, rec@8 5; lexical 14/32)

- Exact seeds 2/3/4 validation top1 `2/2/1`; 5-seed ensemble
  `ensemble_hybrid_all5` `4/60` top1, `9/60` rec@8;
  `ensemble_hybrid_round4_2` `3/11`; `new3` `3/10`.
- Stage A selected `ensemble_hybrid_all5`; **Stage B failed**: semantic
  `lex_score hybrid 337/360 < 340` and semantic `raw hybrid 320/360 < 322`
  (standard-slice non-regression gate). `final_selected: null`,
  `selection_outcome: no_selection_stage_b_failed`. No confirmatory variant
  was selected.

### Exploratory frozen dense results (negative only; no confirmatory selection)

| protocol (baseline dense; lexical) | ensemble_hybrid_all5 top1/rec@8 | seeds0-4 mean top1/rec@8 |
|---|---:|---:|
| freeform 120 (0/5; 30/66) | 10/31 | 5.0/17.0 |
| discovery 113 (3/10; 32/69) | 16/42 | 7.8/23.4 |
| round2 semantic 200 (67/108; 129/159) | 125/169 | 106.4/162.8 |
| round2 literal 200 (130/168; 156/188) | 134/173 | 132.0/172.0 |

120 candidate x slice x metric exact McNemar tests vs baseline dense were
uncorrected: 80 nominal p<.05, 46 pass approximate Bonferroni .00041667, but
Stage B failure means **no confirmatory capability claim**. The ensemble
still trails lexical top1 on every frozen slice (freeform 10 vs 30, discovery
16 vs 32, round2 semantic 125 vs 129, literal 134 vs 156).

### Applied end-to-end (ensemble; calibrated ONLY on round4 validation slice)

Policy SHA `2e9ad0cc...5c29` (lexical_weight .8, confidence threshold .4253):
validation accuracy +.05 on source/locator/answer/citation; on frozen round3
harder slice tied lexical on source `.425`, locator `.3583`, citation `.325`,
refusal `.35`; answer `.375 -> .3833` (+1/120); latency regressed median
`46.626 -> 70.515 ms`, p95 `67.215 -> 122.906 ms`; OOV probe
`qxvblorp zzzz flurbwibble` 0 hits/refused. Validation gain did not replicate
end-to-end.

**Verdict (2026-12-21): NO-GO.** Stop JEPA dense integration work; keep
lexical/BM25 primary. The lexical-aware hybrid encoder direction improved
dense recall but failed pre-registered validation Stage B, remained far below
lexical top1 on every frozen slice, and did not replicate applied gains
without latency regression. Further JEPA work for Atom Zero would require a
genuinely new architecture/objective (not generator augmentation or this
hybrid head) with validation top1 gains, standard-slice non-regression, and
end-to-end applied gains without refusal/latency cost.
