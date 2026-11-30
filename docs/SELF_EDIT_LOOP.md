# Self-edit loop (SEAL-inspired prototype)

Status: **generate/filter/train/gate skeleton with 3 CPU tests**; not yet run
on a model.

## What SEAL does

`Continual-Intelligence/SEAL` (MIT CSAIL) trains a model with RL to generate
**self-edits**: a small finetuning dataset plus update directives for a new
fact or a few-shot task. The edit is applied, the downstream score is measured,
and the policy is rewarded for edits that improve it. It targets continual
learning, not general ASI, and assumes a strong base model plus 2x A100/H100.

## What we take

- A self-edit is data **and** update directives (`lr`, `epochs`, target
  modules), not just a reply.
- The outer loop must actually train a candidate and measure a held-out gate;
  a generated dataset alone is not an improvement.
- The reward must include forgetting/drift penalties, not only task gain.

## Prototype

`research/self_edit_loop.py`:

- `SelfEdit(name, rows, lr, epochs, target)`.
- `propose_edits(seed_prompts, generate, candidates)`: filters generated rows
  with `SelfFeedFilter` and varies lr/epochs/target per candidate.
- `run_loop(...)`: injects `train(edit)` and `gate(artifact)`; scores each
  candidate, keeps the best, writes a content-free JSON report.

`tests/test_self_edit_loop.py` (3 passed): filtering, directive variation,
best selection, report contents, empty-candidate skip.

## Wiring plan (next)

1. Use the 150M/63M base as the generator; seed prompts from a fixed public
   set (no eval leakage).
2. `train(edit)` builds a LoRA adapter with the edit's rows and directives.
3. `gate(artifact)` runs safety 40/40, self-harm 16/16, copy, 200-row multi
   and drift; score = task gain - drift/forgetting penalties.
4. Keep only candidates whose full gate passes; merge nothing below the bar.
5. Start with 3 candidates, one seed set, and a small LoRA rank; only then add
   RL/GRPO over edit directives.

## Guardrails

- No self-generated data without a deterministic filter and a replay mix.
- No release from a candidate that fails any product gate.
- Keep the report content-free; store prompts/rows only in the private
  artifact repo.
- This loop is a research branch until it beats the static SFT baseline on the
  same gate.
