# Pre-registration: Cava Agent self-maintenance gate v21

Frozen 2026-12-15, before the v21 hidden tests are authored and before any v21
run. v1-v20 tasks are not reused. This is a focused **real-issue** gate on a
long function (`briefing.build_briefing`) using a single **region edit**
(`stmt:31`) with the 14B teacher, `MAX_NEW=2048`, retry handling for temporary
HTTP errors, the task-specific contract, and a purity test.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=2048`, `--replace-region`, AST/shape guards, `--preserve`,
  `--contract`, and `MODEL_ATTEMPTS=3` with bounded backoff on transient HTTP
  errors.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v21_<task>.py` before the run and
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

### V21-T1 daily brief datetime stamp formatting

Repair the `stamp` statement (top-level statement 31, line 1069) of
`build_briefing(...)` in `src/atomzero/briefing.py` using a region edit.

Current defect: `stamp = (now or time.strftime("%Y-%m-%d %H:%M"))` preserves a
`datetime` object when the caller passes `now=datetime(...)`. The returned
`generated` field is then a `datetime` instead of a string, and the title
renders seconds (`Daily brief - 2026-11-22 09:00:00`) unlike the other views,
which format `YYYY-MM-DD HH:MM`.

Required behavior:

- With `now=datetime(2026, 11, 22, 9, 0)`: `generated == "2026-11-22 09:00"`
  and the title line is `Daily brief - 2026-11-22 09:00` (no seconds).
- With a string `now`, keep the exact string; with `now=None`, keep the current
  `time.strftime` behavior and return a string.
- Due/overdue/due-soon windows, tags, sorting, focus, actions, output keys and
  all other behavior remain unchanged.
- The function must be pure with respect to `session_data` and docs inputs: no
  mutation and repeated calls must return the same result.
- Replace only the selected statement region; keep the function signature and
  return shape.

The V21-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `weights_changed`, `generated` and
`open_task_count`.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: `build_briefing(...,
  now=datetime(2026, 11, 22, 9, 0))["generated"] == "2026-11-22 09:00"` and
  the first text line is `"Daily brief - 2026-11-22 09:00"`, not
  `"Daily brief - 2026-11-22 09:00:00"`.
- The returned `generated` value must always be a string: format `datetime`
  with `%Y-%m-%d %H:%M`, pass through a string unchanged, and use
  `time.strftime` when `now` is falsy.
- Only replace the `stamp` statement; do not alter due/overdue logic, tags,
  sorting, actions, keys or other functions.
- Do not mutate `session_data` or docs inputs.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
