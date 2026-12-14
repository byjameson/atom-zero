# Pre-registration: Cava Agent self-maintenance gate v12

Frozen 2026-12-15, before the v12 hidden tests are authored and before any v12
run. v1-v11 tasks are not reused. This is a focused **real-issue** gate on a
long method, using the new task graph and region-based edit path.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  method-focused prompts, `--replace-region`, `--require-new`, and the
  AST/shape completeness guard.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v12_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, a **fresh**
  pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V12-T1 legacy document kind filter

Repair the kind-filter region of `DocMemory.search(...)` in
`src/atomzero/doc_memory.py` (target selector `stmt:24`, the `if kind:` block).

Current defect: the SQL kind filter requires a matching `doc_meta` row. A
legacy document without a `doc_meta` row is excluded from
`search(kind="document")`, while the rest of the module treats a missing
`doc_meta.kind` as `"document"`.

Required behavior:

- A document with no `doc_meta` row must be treated as kind `"document"` in
  `DocMemory.search`, including when `kind="document"` is passed.
- A non-default kind such as `"teacher"` must still exclude that legacy
  document.
- Normal search, source/source_prefix filters and the return shape stay
  unchanged.
- The region replacement must be valid statements for the selected block;
  the whole method must keep its parameters, return paths and final return.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
