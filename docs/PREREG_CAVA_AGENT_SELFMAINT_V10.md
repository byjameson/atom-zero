# Pre-registration: Cava Agent self-maintenance gate v10

Frozen 2026-12-15, before the v10 hidden tests are authored and before any v10
run. v1-v8 tasks are not reused (v9's `search` and `clusters` tasks also stay
consumed). This is a focused **real-issue** gate: one existing method is
repaired and the new AST/shape completeness guard is active.

## Protocol

- Agent: `research/cava_function_agent.py` with method-focused prompts,
  `--require-new` diff checks and the new **shape check**: a replaced method
  must parse, keep its parameter list, not reduce its number of `return`
  statements, and keep a final `return`/`raise` when the old body ended with
  one.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v10_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, a **fresh**
  pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V10-T1 active-by-key tie order

Repair `ConversationMemory._active_by_key(...)` in
`src/atomzero/conversation_memory.py`.

Current defect: the query orders only by `valid_from DESC`. When two active
records for the same session/type/key were written in the same second, the
tie is resolved by insertion order (oldest first), so `_active_by_key` and
`add_record` pick the older record.

Required behavior:

- Add `rowid DESC` after `valid_from DESC` in the lookup query.
- Same-second duplicate active records must resolve to the newest row.
- `add_record` with an existing duplicate key must update and return the
  newest row's id.
- Keep the existing filters (`session_id`, `type`, `key`, `valid_to IS NULL`)
  and the return shape.
- Diff guard: the repaired body must contain `rowid DESC` and the old body
  must not.
- Shape guard: the method must parse, keep its parameters, keep one return
  path, and keep the final return.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
