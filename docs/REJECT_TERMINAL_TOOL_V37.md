# REJECT: v37 full-tool-call adapter

Status: **rejected** by `docs/PREREG_TERMINAL_TOOL_V37_TRAIN.md`.
Research-only; Terminal-Bench 4.1.0 remains held out.

## Result on the frozen 20-row validation

| metric | v36 baseline | v37 candidate | threshold |
|---|---|---|---|
| fenced command | 13/20 | **20/20** | ≥15/20 ✅ |
| exact next command | 4/20 | **6/20** | ≥9/20 ❌ |

Gate: `research/results/terminal_tool_v37_gate.json`, `all_passed: false`,
reason `candidate_exact_below_9`.

- Teacher: Qwen2.5-Coder-7B-Instruct on free Kaggle T4 with forced
  `cat buggy.py`/`cat test_buggy.py` inspection; **2/4** trajectories passed.
- Train mix: 248 rows (8 terminal steps from the 2 passed trajectories +
  160 replay + 80 small), SHA `df52ac8f...`.
- Training: 300 steps, final loss 0.0047, init/KL v36.
- Adapter SHA `11df3876adf2e9f177f66f1a064747bc699c9f9623611c12daf4d38763a5721c`.

## What improved

- Fence reached **20/20** for the first time (v36 was 13/20).
- Exact commands rose 4 → 6, and the adapter now emits valid fenced commands
  on every state.
- A full teacher trajectory (not just a next-command target) was available for
  the two passed tasks.

## Remaining failures

- Uses `sed -i` to edit and then repeats the same edit, instead of `cat >`.
- Combines `echo COMPLETE...` with another command.
- Shell tasks choose `git status`/`git rev-parse` where `ls` is needed.
- Only 8 terminal SFT rows; exact multi-step action selection remains
  under-trained.

## Decision

v37 does not enter the canonical registry. Stop this branch family again:
adding one or two successful trajectories raised syntax coverage but not exact
state-conditioned policy. Next branch must change the signal:

1. collect **many** full successful trajectories from a stronger teacher, or
2. split the system into planner + command formatter and gate the planner.

Terminal-Bench 4.1.0 stays held out until a fresh pre-registered gate passes.
No release/capability/ASI claim. Full suite after v37: **2737 passed**.
