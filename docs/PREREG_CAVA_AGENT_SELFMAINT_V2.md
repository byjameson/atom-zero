# Pre-registration: Cava Agent self-maintenance gate v2

Frozen 2026-12-14, before the v2 hidden tests are authored and before any v2
run. v1 tasks are not reused: T1-T5 were seen and failed, T6 passed.

## Protocol

- Agent: `research/cava_function_agent.py` (constrained plan + per-function
  rewrite). Targets are supplied by task metadata; the model writes one
  complete function or method at a time. Tests decide success.
- Base: a detached worktree of the commit that adds this file; exact SHA
  recorded at run time.
- Hidden tests are copied into `tests/test_cava_v2_<task>.py` before the run
  and are read-only.
- Model: Qwen2.5-Coder-7B-Instruct, temperature 0, a stable endpoint without a
  100 s tunnel cap. If the endpoint returns 5xx twice, the task is recorded as
  an infrastructure failure, not silently retried.
- 12 model calls and 15 minutes per task. The pipeline uses one plan call plus
  one rewrite call per target and at most two repair rounds.
- No human repair after a task starts. Failures are recorded.

## Tasks

### V2-T1 tool manifest

Add `tool_manifest(tools=None)` to `src/atomzero/accepted_tools.py`.

- Default loads the packaged registry; a mapping filters to its functions.
- Return dicts sorted by name with exactly `name` and `version`.
- Hidden tests: eight entries, sorted, versions match the JSON, subset and
  empty mapping.

### V2-T2 check breakdown

Add `check_breakdown(packet)` to `src/atomzero/agent_bridge.py` and show it in
`render_markdown`.

- Validate checks like the module does; return exactly
  `{"total", "pytest", "aisc", "manual"}`.
- Markdown contains a `Check breakdown` line with the same counts.
- Hidden tests: mixed packet, malformed packet raises, markdown line.

### V2-T3 memory summary

Add `ConversationMemory.type_totals(session_id)` and
`CavaAgent.memory_summary(session_id="default")`.

- `type_totals` returns `{type: {"total", "active"}}` for the five record
  types.
- `memory_summary` returns exactly `session_id`, `totals`, `views`, `ranked`.
- Hidden tests: two observations leave a superseded constraint and an active
  decision; summary counts, views and ranking; empty session.

### V2-T4 sandbox wall clock

Replace `sandbox.run_tests` so its result includes `wall_seconds` (float,
>= 0) and propagate `wall_seconds` plus `timed_out` through
`research/structured_controller.py::ToolSession.run_tests`.

- Fast command: `timed_out: False`.
- Sleep past the timeout: `timed_out: True` and `wall_seconds >= timeout`.
- Hidden tests: both cases and the ToolSession fields.

### V2-T5 upcoming task

Add `priority.upcoming_tasks(records, now=None)` and
`CavaAgent.upcoming_task(session_id="default")`.

- Select tasks with a valid `due:YYYY-MM-DD` tag; use the earliest due per
  record.
- Return dicts with `record`, `due`, `days`, sorted by due then id.
- `upcoming_task` returns the first row or `None`.
- Hidden tests: ordering, invalid dates, overdue `days`, Cava facade.

### V2-T6 claim ids export

Add `claims.export_claim_ids(claims, path)`.

- Write a JSON array of `claim_id` strings sorted ascending.
- Return the count; empty input writes `[]` and returns 0; create the parent
  directory.
- Hidden tests: round-trip, ordering, deduplication is not required (input
  order is irrelevant), empty case.

## Decision bands

| passes | decision |
|---:|---|
| 5-6 | strong signal for the constrained pipeline; still not an ASI/RSI claim |
| 3-4 | meaningful: per-function rewrite works on this task mix |
| 2 | minimal |
| 0-1 | blocker: the constrained pipeline is not enough with the 7B model |

Record every task's pass, trace, wall time and failure mode. A timeout or
model 5xx counts as a failure. This task set is not reused after seeing the
results.
