# Pre-registration: Cava Agent self-maintenance gate v9

Frozen 2026-12-15, before the v9 hidden tests are authored and before any v9
run. v1-v8 tasks are not reused. This is a focused **real-issue** gate: two
existing `ConversationMemory` queries are repaired, and the new
`--require-new` diff guard must see the required change added to each body.

## Protocol

- Agent: `research/cava_function_agent.py` with focused test selection,
  method-focused prompts, `--require-new` diff-completeness checks and the
  required-helper source block.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v9_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, a **fresh**
  pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Tasks

### V9-T1 memory search fallback order

Repair `ConversationMemory.search(...)` in
`src/atomzero/conversation_memory.py`.

Current defect: when lexical FTS returns no rows, the fallback query orders
only by `valid_from DESC`. Rows written in the same second tie and SQLite
returns insertion order.

Required behavior:

- The fallback query must add `rowid DESC` after `valid_from DESC`.
- Keep the FTS path, hybrid path, limit and return shape unchanged.
- Same-second fallback rows must be newest first; a normal FTS hit must still
  return its match.
- Diff guard: the repaired body must contain `rowid DESC` and the old body
  must not.

### V9-T2 cluster order

Repair `ConversationMemory.clusters(...)` in
`src/atomzero/conversation_memory.py`.

Current defect: the query orders only by `valid_from DESC`; clusters created
in the same second tie.

Required behavior:

- Add `rowid DESC` after `valid_from DESC`.
- Keep the `valid_to IS NULL` filter and the return shape.
- Same-second clusters must be newest first; an empty session returns `[]`.
- Diff guard: the repaired body must contain `rowid DESC` and the old body
  must not.

## Decision bands

This set has two real fixes:

| passes | decision |
|---:|---|
| 2 | both fixes pass |
| 1 | partial |
| 0 | blocker |

Record every task's pass, trace, wall time and failure mode. Do not reuse this
set after seeing the results.
