# Pre-registration: Cava Agent self-maintenance gate v11

Frozen 2026-12-15, before the v11 hidden tests are authored and before any v11
run. v1-v10 tasks are not reused. This is a focused **real-issue** gate on a
long multi-branch method; the AST/shape completeness guard is active.

## Protocol

- Agent: `research/cava_function_agent.py` with method-focused prompts,
  `--require-new` support and the AST/shape guard (parse, parameters, return
  paths, final return/raise).
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v11_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, a **fresh**
  pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V11-T1 context max-chars cap

Repair `ConversationMemory.context(...)` in
`src/atomzero/conversation_memory.py`.

Current defect: the truncation branch slices the text to `max_chars` and then
appends `"\n[truncated]"`, so the returned string can exceed `max_chars`
(for example `max_chars=10` returns 22 characters).

Required behavior:

- The returned string must never exceed `max_chars`.
- Keep the `[truncated]` marker when the text is cut.
- For limits smaller than the marker, return a prefix of the marker that still
  fits.
- Empty context stays `""`; a context that fits is returned unchanged.
- Keep the existing blocks, ordering, `include_ids` and search behavior.
- Shape guard: the replacement must parse, keep its parameters, keep its
  return paths and its final return.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
