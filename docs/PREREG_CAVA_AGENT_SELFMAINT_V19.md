# Pre-registration: Cava Agent self-maintenance gate v19

Frozen 2026-12-15, before the v19 hidden tests are authored and before any v19
run. v1-v18 tasks are not reused. This is a focused **real-issue** gate on a
different long function (`briefing.due_soon_view`) with the 14B teacher, the
1280-token edit budget, the new guard suite, and an explicit task-specific
repair contract in the edit prompt.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=1280`, function/region prompts, `--replace`/`--replace-region`,
  AST/shape guards, `--preserve`, and the new `--contract` prompt block.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v19_<task>.py` before the run and
  read-only. The hidden suite includes a purity test that snapshots the input
  session and checks it is unchanged after repeated calls.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V19-T1 due-soon view drops tasks with default status

Repair `due_soon_view(...)` in `src/atomzero/briefing.py`.

Current defect: the function builds its open-task pool with `_open_tasks`,
which only keeps records whose explicit `status` is `"open"`. A task record
without a `status` key is treated as `open` elsewhere in the product, but is
silently dropped from both `open_task_count` and `due_soon_tasks`.

Required behavior:

- A missing `status` key defaults to `"open"` in the due-soon pool.
- Explicit `"done"` tasks stay excluded, even when their due date is inside
  the window.
- Out-of-window, overdue, and undated tasks stay excluded.
- Existing day-window, tag, sort, output-key and render behavior is unchanged.
- The function must be pure with respect to `session_data`: it must not mutate
  tasks, tags, or nested structures, and repeated calls must return the same
  result.
- Keep the function signature and return shape. Do not change other
  functions.

The V19-T1 change is a filter/pool fix, so the branch-coverage guard
(`--require-changed-returns`) is not applied; `--preserve` is applied for
`weights_changed`, `open_task_count` and `due_soon_count`.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: a missing-status task due 2026-12-17 must appear
  in `due_soon_tasks` and make `due_soon_count == 2` with ids `[1, 3]`.
- Only the missing status is normalized to open; explicit `done` tasks remain
  excluded.
- Do not widen the filter to all statuses and do not mutate `session_data`.
- Keep the signature, return keys and all existing tag/sort/window behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
