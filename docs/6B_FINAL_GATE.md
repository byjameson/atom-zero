# 6B final gate — not reached yet

Status 2026-12-05 00:18 UTC: the A10 run is at step **41,401** /
**1,084,653,568 tokens** (~21.7% of the 190,600-step schedule). The final gate
must not run until the schedule reaches step **190,600**. Modal is disabled at
the $30 limit; the A10/Colab/Kaggle free capacity is the only compute for the
gate.

An early diagnostic at step **40,800** passed the tool-protocol gate
(fresh clean 6/6, MBPP clean 29/30, fresh/MBPP pass 0/6 and 0/30). That is a
parser/protocol result, **not** a capability claim and not the final gate.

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
- the committed corpus is `data/mbpp_code_sft/train.jsonl` (**732 rows**) and
  `eval.jsonl` (**82 rows**), `{"user","assistant","task"}` format, built by
  `research/build_mbpp_code_sft.py`;
- the trainer is `research/finetune_copy_control.py` (full fine-tune). On the
  24 GB A10, record the `--freeze` choice (none/embeddings/first-half) and the
  peak VRAM; a partial freeze must be stated in the gate result;
- evaluate the SFT checkpoint on fresh six and MBPP 30 with the same
  controller (`--code-backend dense --code-checkpoint <sft>/model.pt`);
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

## Version decision (2026-12-06)

The 6B run finishing is **not** a release. By the 0.1 cadence the next
candidate is **4.3.0**, but it ships only after Gate 1 and Gate 2 are recorded
and the 2-of-3 seed rule passes. If the 6B base is promoted as a new base
line, a major version (5.0.0) is also defensible; decide at the gate. 4.2.0
remains public until then. The current release plan lists the 1.5B coding
controller as the next batch; the 6B base is the intended lever for that code
model, so 4.3.0 can carry it only if the code gate improves.

## Current next action

Keep the A10 run advancing. `aut_2431bc843001rczqmPQKuPvaOR` (03:44 UTC) starts
the GPU workspace, runs the tagged dense eval on the newest live checkpoint
(`EVAL_OUT_NAME=two_model_eval_6b_step<N>.json`) with the truncated-patch
fallback and the huggingface.co upload endpoint, reports fresh/MBPP/clean/
tool_gate, then resumes training with `--causal-sdpa --grad-accum 2` and
verifies the 32,768-token/step heartbeat. No final eval/SFT before step
190,600.
