# Inkling review: what is relevant to Atom Zero

Reviewed 2026-11-30.

## What Inkling actually is

Thinking Machines released two different things under the Inkling name:

1. **Inkling** (Jul 2026): a 975B-parameter Mixture-of-Experts model with
   41B active parameters, 1M context, 45T training tokens, multimodal. This is
   far outside Atom Zero's budget and is not a base-model option.
2. **Inkling 2 Mini** (Nov 2026): a 26.4B total / 3.4B active **looped**
   transformer. 24 layers in four blocks of six; the first and last blocks run
   once, the two middle blocks (12 layers) run **three times**. That gives 48
   layer applications per token from 24 stored layers. Looping the middle beat
   looping the last 12 on 27 of 28 evaluations.

The loop is not a plain `for` loop:

- every pass restarts from the prelude output;
- passes 2 and 3 also receive a gated "message" (the previous pass's output);
- the gate starts fully closed and opens during training, which keeps the
  transition stable;
- attention residuals let each layer learn its own mix of earlier block
  outputs;
- every pass keeps its own KV cache, so weight reuse is not state reuse.

Reported effect: more serial computation per token and shorter chain-of-thought
for the same answer. Reported limit: factual recall is unchanged versus
same-size models; loops add compute, not stored facts. Gains diminish after
about three passes.

## Is looping useful for Atom Zero?

**Not for the current 3.2 blocker.** The 150M candidates fail on topic drift,
self-harm refusal and content retention. Those are data/behavior problems;
extra serial depth does not add facts or refusal behavior. Changing the
architecture now would also invalidate the current 150M checkpoint lineage and
all gate baselines.

**Yes as a separate, cheap ablation after 3.2.** A looped dense model is not
MoE, so it does not violate the "MoE is not the main line" constraint. At
150M scale the full 950M-token pretrain costs roughly 3.7 GPU-hours on the
RTX 4090 (71.3k tok/s measured), about $1.5 on Vast. A 63M looped-vs-dense
comparison at equal tokens and equal compute is the right first step.

Concrete experiment (separate branch, not wired to product):

1. Add `n_loop` and a gated middle-block repeat to `train_dense_lm.py`
   (gate initialized closed, message connection optional).
2. Train 63M dense and 63M looped (12 layers, middle 6 looped twice) on the
   same corpus shard and token budget.
3. Compare held-out val loss at equal wall-clock and at equal tokens.
4. Only if the looped variant wins both does it become a candidate for the
   150M/300M main line.

## The part that matters more: self-finetuning

The Inkling launch also demonstrated the model writing its own fine-tuning
job, running it and evaluating the result inside an agent harness (OpenCode).
That is the same shape as Atom Zero's `self_edit_loop.py` +
`run_self_edit_150m.py`: propose -> filter -> train -> gate -> keep or discard.

The gap on our side is not the loop mechanics; it is the **automated verifier**
and a **candidate registry**. Today the gate is a set of scripts a human/agent
runs, and results live in JSON files. To move from stage 2 to stage 3 we need:

- a single `gate_candidate(checkpoint)` call that runs safety, self-harm,
  copy, benign, multi-turn and drift and returns pass/fail with evidence;
- a registry row per candidate (parent, data hash, hyperparameters, gate JSON);
- automatic rejection/keep, with the public release still human-approved.

That is a smaller and more valuable next step than porting a 26B looped
architecture.
