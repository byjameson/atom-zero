# Pre-registration: Cava Agent self-maintenance gate v13

Frozen 2026-12-15, before the v13 hidden tests are authored and before any v13
run. v1-v12 tasks are not reused. This is a focused **real-issue** gate with a
stronger teacher and the tightened region/fallback prompt path available.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  method-focused prompts, `--replace`/`--replace-region` (with full-def
  fallback and a region-only system prompt), `--require-new`, and the
  AST/shape completeness guard.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v13_<task>.py` before the run and
  read-only.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run. This is the first gate with the 14B teacher.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V13-T1 score_task accepts naive now

Repair `score_task(record, *, now=None)` in `src/atomzero/priority.py`.

Current defect: passing a naive `datetime` as `now` raises
`TypeError: can't subtract offset-naive and offset-aware datetimes` because
`_age_days` and `_due_bonus` compare against UTC-aware dates.

Required behavior:

- A naive `now` is treated as UTC.
- An aware `now` and the default `now=None` behave as before.
- Overdue/due bonuses and age scoring remain unchanged for equal instants.
- `rank_tasks(records, now=naive)` also works through `score_task`.
- Keep the signature, return shape and all existing scoring rules.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
