# Diagnostic (not a gate): temperature sampling for self-repair

Status: exploratory diagnostic, **not a pre-registered pass/fail gate**. The v45
holdout was already used for the v44 generalization gate, so any result here is
descriptive only; a confident claim needs a fresh v46 holdout.

## Motivation

v45: 1/12, with 10 turn limits caused by emitting the **same** rewrite after a
failing pytest. Greedy decoding cannot explore an alternative fix. This
diagnostic asks whether temperature sampling breaks the repetition.

## Setup

| item | value |
|---|---|
| policy | 1.5B v44, SHA `4d0becff...` + heredoc hint |
| decoding | `do_sample=True`, temperature **0.7**, top_p 0.95, 192 tokens |
| tasks | the v45 12-task holdout (seen; descriptive) |
| turns | 8, hidden pytest after every turn |
| run | once, out `data/terminal_tool_v44/rollout_v45_sample/` |

## Result

**0/12** marked, all 12 turn-limits. This is worse than the greedy v44 run on
the same tasks (1/12). Sampling changed the text but the policy still could not
produce a green fix within 8 turns.

Transcripts: `data/terminal_tool_v44/rollout_v45_sample/`.

## Interpretation

- If sampled runs replace the repeated rewrite with different attempts and raise
  the pass count, the next branch is best-of-N with visible-test selection and a
  fresh v46 holdout.
- If the pass count stays at 1 or the output is malformed, sampling is not the
  missing capability and the next branch is sequence-level distillation.

No release, capability or benchmark claim follows.
