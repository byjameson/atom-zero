# REJECT: v36 teacher-recovery adapter

Status: **rejected** by `docs/PREREG_TERMINAL_TOOL_V36.md`. Research-only;
Terminal-Bench 4.1.0 remains held out.

## Result on 28 fresh validation states

| metric | v35 baseline | v36 candidate | threshold |
|---|---|---|---|
| fenced command | **20/28** | 19/28 | ≥20/28 |
| exact next command | 7/28 | **8/28** | ≥12/28 |

Gate: `all_passed: false`; reasons `candidate_fence_below_20`,
`candidate_exact_below_12`, `candidate_fence_not_better_than_baseline`.

Training: 300 steps, final loss 0.0035, 421,430 tokens, init/KL v35.
Adapter SHA `12167b34e730a7a563c7d1f539e8d87d09b89b1bc9c9e4b856e72f787383fda8`.
Full suite after v36 gate changes: **2735 passed**.

## Teacher recovery data

- Teacher: Qwen2.5-1.5B-Instruct 4-bit, greedy, 96 tokens.
- 16 states, 16 kept (14 pytest, 2 cat), but the teacher prompt included the
  allowed recovery set. This makes the pairs closer to a constrained selection
  task than free-form recovery, and 16 rows were too few to change the policy.

## Failure examples

- `cat test_buggy.py` still becomes `python test_buggy.py`.
- Test output lines are copied as commands (`test_even_pair()...`).
- Heredoc/edit rows go blank for the new tasks.
- Final marker is replaced by `python -m pytest...`, `echo ERROR...` or `python`.
- Shell tasks regress on first action (`echo $HOME` instead of `ls -la`).

## Decision

Four consecutive local imitation branches (v33–v36) plateaued: fence 5→9→19→20→19
and exact 0→2→10→7→8. More trajectory rows and teacher-selected recovery
commands did not produce reliable state-conditioned action choice.

Stop this branch family. The next attempt must change the learning signal, not
just add more demonstrations:

1. train on full agent **tool-call** transcripts from a stronger teacher, or
2. use a planner/policy at inference and keep the 1.5B model as the command
   formatter, and
3. keep Terminal-Bench 4.1.0 held out until a fresh pre-registered gate passes.

No Terminal-Bench rerun. No release/capability/ASI claim.
