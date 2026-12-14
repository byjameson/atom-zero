# REJECT: v45 generalization holdout (v44+hint, 1/12)

Status: **1/12**, inside the pre-registered `<= 4/12` band
(`docs/PREREG_TERMINAL_TOOL_V45_HOLDOUT.md`). The self-distillation transfer
method is dropped as-is; the policy is rebuilt.

## Result

| item | value |
|---|---|
| candidate | 1.5B v44 + heredoc hint |
| holdout | 12 fresh multi-line tasks, bundle `4b18c9e5...` |
| marked pass | **1/12** (`evaluate_rpn`) |
| status counts | `passed: 1`, `turn_limit: 10`, `parse_error: 1` |
| transcript SHA-256 | `4979b966d09c5fe684908b6545e16b2210d9393a951d38e960e34c2671ad233d` |
| local copy | `data/terminal_tool_v44/rollout_v45_holdout/` |

## Comparison

| evaluation set | 1.5B v44 | reference |
|---|---:|---:|
| v40 holdout (7, gate) | 6/7 | 3B teacher 6/7 |
| v42 tasks (seen via distill) | 7/12 | 3B teacher 11/12 |
| **v45 holdout (fresh, 12)** | **1/12** | — |

The 6/7 gate result was distribution-specific, not general multi-line repair
ability.

## Failure taxonomy

- **10/12 turn limits**: the policy rewrites the file, pytest fails, and then
  emits the *same* rewrite again (e.g. `expand_run_length` three identical
  heredocs). It does not use the new pytest output to change the fix.
- **1 parse error**: `spiral_order` stopped after two turns with no parsed
  fence despite a fenced pytest command.
- The only pass (`evaluate_rpn`) is a stack pattern close to the v42
  `balanced_brackets` trajectory.

## Decision

- Per the pre-registration: **drop supervised trajectory distillation as the
  transfer method** for the 1.5B.
- The next policy combines new behavior rather than more of the same rows:
  1. **sequence-level distillation** from the 3B teacher on a fresh training
     set (token-level target, not only successful paths), and/or
  2. **retrieval + best-of-N self-repair** at inference, using visible pytest
     to select among sampled rewrites.
- The 3B+hint policy remains the research ceiling (11/12 on v42); the 1.5B
  product model does not inherit it yet.
- No Terminal-Bench run, no release or capability claim. Terminal-Bench 4.1.0
  remains 0/3 and held out.
