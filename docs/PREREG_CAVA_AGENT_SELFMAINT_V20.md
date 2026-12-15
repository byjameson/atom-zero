# Pre-registration: Cava Agent self-maintenance gate v20

Frozen 2026-12-15, before the v20 hidden tests are authored and before any v20
run. v1-v19 tasks are not reused. This is a focused **real-issue** gate on a
long function (`briefing.build_weekly_review`) with the 14B teacher, the
1280-token edit budget, explicit helper source in the prompt, a no-op guard,
and a purity test.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=1280`, `--replace`/`--replace-region`, AST/shape guards,
  `--preserve`, the task-specific `--contract` prompt block, the new
  `--helper path:function` prompt block, and the no-op/current-body guard.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time. The base includes the deterministic weekly-review fixture update
  that anchors the existing product test to its review `now`.
- Hidden tests copied into `tests/test_cava_v20_<task>.py` before the run and
  read-only. The hidden suite includes a purity test that snapshots the input
  session and the docs source list and verifies both are unchanged after
  repeated calls.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V20-T1 weekly review ignores the now anchor for recency

Repair `build_weekly_review(...)` in `src/atomzero/briefing.py`.

Current defect: `now` controls the report stamp and due/overdue calculations,
but the "recent" cutoffs for completed tasks and recently indexed sources are
computed from the real wall clock (`datetime.now()` / `time.time()`). A review
evaluated as of `2026-11-22` therefore drops a task completed on
`2026-11-18` and a source created on `2026-11-18`, even though both are inside
the requested 7-day window.

Required behavior:

- `now` is the anchor for `cutoff` and `cutoff_ts` for both completed-task and
  recent-source calculations.
- A naive `now` is used as-is; an aware `now` is converted consistently to a
  naive local value for the existing helper comparisons.
- `now=None` keeps the current wall-clock behavior.
- Existing helper boundaries stay inclusive
  (`completed >= cutoff`, `created >= cutoff_ts`).
- Due/overdue/due-soon windows, tags, sorting, output keys and text remain
  unchanged.
- The function must be pure with respect to `session_data` and the docs source
  list: no mutation and repeated calls must return the same result.
- Keep the function signature and return shape. Do not change other
  functions.

The helpers `_task_recent` and `_source_recent` are passed to the model with
`--helper src/atomzero/briefing.py:_task_recent` and
`--helper src/atomzero/briefing.py:_source_recent` so their comparison
semantics are visible in the prompt. The V20-T1 change is a cutoff fix, so the
branch-coverage guard (`--require-changed-returns`) is not applied;
`--preserve` is applied for `weights_changed`, `recent_source_count` and
`period_days`.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: with `now="2026-11-22 09:00"`, a task completed
  `2026-11-18T10:00:00` yields `completed_recent == 1` and id `[2]`; a source
  created `2026-11-18T10:00:00` yields `recent_source_count == 1` and
  `[old.txt]`; a task completed `2026-11-01` remains excluded.
- Only the cutoff anchor changes. Do not alter the inclusive comparisons,
  due/overdue logic, tags, sort order, output keys or text.
- Do not mutate `session_data` or the docs source list. Returning the current
  body unchanged is forbidden; the no-op guard rejects it.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
