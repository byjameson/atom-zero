# 6B final gate — not reached yet

Status 2026-12-04 18:55 UTC: the A10 run is at step **32,501** /
**793,018,368 tokens** (~13.2% of 6B). The final gate must not run until the
schedule reaches step **190,600**. Modal is disabled at the $30 limit; the
A10/Colab/Kaggle free capacity is the only compute for the gate.

## Preconditions

1. Checkpoint saved at step **190,600**, `seen` ~6.0B tokens.
2. Manifest and all 13 parts present; `bad_parts` empty; sha256 recorded.
3. Finite weights and optimizer state; training log ends with a finite
   validation row.
4. Heartbeat/train log agree on the step and 32,768-token/step schedule.

## Gate 1 — full dense controller eval

Run `colab/ms_eval_6b.sh` with the GPU to itself (no trainer):

- fresh six tasks and MBPP 30; record fresh/MBPP pass, valid, clean, patch
  counts and the tool gate.
- Compare with the current raw-base baseline: fresh **0/6**, MBPP **0/30**.
- Upload `two_model_eval_6b.json` to the HF status repo.

Gate 1 is diagnostic: passing it is necessary before a capability statement,
not sufficient for a release.

## Gate 2 — real SFT

Only after Gate 1. Use the completed 6B checkpoint, not the 300M released
base:

- build the MBPP code SFT corpus, full fine-tune (or a documented LoRA) for
  a pre-registered step count such as 2,000 steps;
- evaluate the SFT checkpoint on fresh six and MBPP 30 with the same
  controller;
- compare base vs SFT; do not claim coding capability if exact/tool gates do
  not improve;
- upload the SFT JSON and checkpoint metadata under `final_sft/`.

The local 500-step 300M run (`tmp/local_sft_500.json`, eval loss
1.9154 -> 0.7877, exact match 0/82) is a capacity baseline only and does not
satisfy this gate.

## Gate 3 — claim/release discipline

- Apply the existing **2-of-3 seed** rule to any capability claim.
- No ASI or recursive-self-improvement claim; the model is a dense 300M
  transformer trained on a fixed token schedule.
- Release only if Gate 1 and Gate 2 are recorded, with model cards and
  reproducible commands; update PyPI/HF/GitHub/ModelScope/Medium/dev.to/
  LinkedIn/X only then, and keep claims limited to measured results.
- Record the compute used and any failed/negative results.

## Current next action

Wait for the A10 cap and let `aut_24263fe0f0018czu08olS6iqkV` (19:35 UTC)
start the instance, run the dense eval, and resume training with
`--causal-sdpa`. No final eval/SFT before step 190,600.
