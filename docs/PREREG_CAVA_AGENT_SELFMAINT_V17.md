# Pre-registration: Cava Agent self-maintenance gate v17

Frozen 2026-12-15, before the v17 hidden tests are authored and before any v17
run. v1-v16 tasks are not reused. This is a focused **real-issue** gate on a
different function (`scoreboard.summarize_runs`) with the 14B teacher, the
1280-token edit budget, and the new collateral-change guards.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=1280`, function/region prompts, `--replace`/`--replace-region`,
  AST/shape guards, the branch-coverage guard and the collateral-change guards
  (`--preserve` / `--forbid`).
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v17_<task>.py` before the run and
  read-only.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V17-T1 scoreboard chronological ordering with timezone offsets

Repair `summarize_runs(...)` in `src/atomzero/scoreboard.py`.

Current defect: runs are ordered by the raw `(at, commit)` tuple. ISO-8601
timestamps with timezone offsets or fractional seconds therefore sort
lexicographically instead of chronologically; for example
`2026-11-23T12:00:00+02:00` (10:00 UTC) is treated as newer than
`2026-11-23T11:00:00Z` (11:00 UTC). The reported latest/previous run and the
delta are wrong.

Required behavior:

- Order entries chronologically by their `at` timestamp, interpreting ISO-8601
  offsets (including `Z`) and fractional seconds as instants in UTC.
- Equal instants are broken by `commit` ascending (the existing tie-break).
- Plain UTC `Z` timestamps keep their existing ordering and behavior.
- Keep validation (`_validate`), output keys, `green`, `weights_changed` and
  `method` unchanged.
- Keep the function signature and return shape.

The V17-T1 change is an ordering-key fix, so the branch-coverage guard
(`--require-changed-returns`) is not applied to this task; `--preserve` is
applied for `green`, `weights_changed` and `content_free_scoreboard_v1`.
The guard itself is unit-tested in `tests/test_guards.py`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
