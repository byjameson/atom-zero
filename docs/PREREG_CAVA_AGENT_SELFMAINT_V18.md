# Pre-registration: Cava Agent self-maintenance gate v18

Frozen 2026-12-15, before the v18 hidden tests are authored and before any v18
run. v1-v17 tasks are not reused. This is a focused **real-issue** gate on a
different long function (`briefing.task_list_view`) with the 14B teacher, the
1280-token edit budget, the new guard suite, and an explicit input-purity test
added after the v17 model-mutation caveat.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=1280`, function/region prompts, `--replace`/`--replace-region`,
  AST/shape guards and the collateral-change guard (`--preserve`).
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v18_<task>.py` before the run and
  read-only. The hidden suite includes a purity test that snapshots the input
  session and verifies it is unchanged after repeated calls.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V18-T1 task list overdue filter drops tasks with default status

Repair `task_list_view(...)` in `src/atomzero/briefing.py`.

Current defect: a task record without an explicit `status` key is treated as
`open` by the rest of the product (`str(task.get("status", "open"))`), but the
`due="overdue"` branch checks `task.get("status") == "open"` directly and
silently drops such tasks. With `status="all"` and `due="overdue"` the task is
missing from both the count and the rendered list.

Required behavior:

- A missing `status` key defaults to `"open"` in the `due="overdue"` filter,
  matching the other filters.
- Explicit `"done"` tasks with a past due date remain excluded from overdue.
- Open tasks with future or missing due dates remain excluded.
- Existing status/due/priority/tag/sort filtering, output keys and text shape
  remain unchanged.
- The function must be pure with respect to `session_data`: it must not mutate
  the input tasks, tags, or nested structures, and repeated calls must return
  the same result.
- Keep the function signature and return shape.

The V18-T1 change is a filter-condition fix, so the branch-coverage guard
(`--require-changed-returns`) is not applied; `--preserve` is applied for
`weights_changed` and `generated`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
