# Pre-registration: v45 generalization holdout (v44+hint)

Status: **frozen before the run**. The first measurement of the distilled 1.5B
on tasks that were never used for training, distillation or teacher data.

## Why

v44 passed the v40 gate (6/7) but scored only 7/12 on the v42 tasks from which
its teacher trajectories came. This holdout separates the two explanations:
distribution-specific fit vs general transfer.

## Candidate

| item | value |
|---|---|
| adapter | v44 1.5B, SHA `4d0becffcd9e8855b5c027c8c008b3fff16c22fc3d431cae34bfb9dd0618ec7b` |
| hint | heredoc hint, SYSTEM SHA `8bb04e6e49e410052d68834b3e8177a86292ad1402a048bcdb9abd5828814963` |
| decoding | greedy, 192 new tokens, 8 turns, 30 s commands |
| training on these tasks | **none** |

## Frozen holdout

| item | value |
|---|---|
| directory | `data/terminal_tool_v45/tasks/` |
| tasks | 12 (`spiral_order`, `expand_run_length`, `simplify_path`, `next_greater`, `evaluate_rpn`, `word_wrap`, `anagram_groups`, `count_paths`, `column_sums`, `split_csv`, `index_words`, `run_ledger`) |
| bundle SHA-256 | `4b18c9e5ce2531372addec63d2afc87782b2fb29d3b01fbdc089d1974bc525b1` |
| verification | every buggy fails, every fixed passes; independently re-checked |
| protocol | no seed inspection, hidden pytest after every turn, marker + green pytest = success |

The four first-draft names that collided with v33-v36 were rejected; all 12
tasks are new and multi-line (5-25 added lines).

## Decision bands (fixed before the run)

- **>= 8/12 marked:** strong transfer; the distilled 1.5B generalizes, and the
  next step is a larger pre-registered benchmark-oriented evaluation.
- **5-7/12:** partial; the 6/7 v40 result was distribution-specific. Continue
  distilling more 3B trajectories or switch to sequence-level distillation.
- **<= 4/12:** overfit; drop this transfer method and rebuild the policy.

One run, no trial reruns, no task-level cherry-picking. Transcripts:
`data/terminal_tool_v44/rollout_v45_holdout/`.

## Scope

Twelve synthetic code-repair tasks, one run. Not Terminal-Bench and not a
general-capability measurement. Terminal-Bench 4.1.0 stays held out (0/3). No
release, safety or ASI/RSI claim.
