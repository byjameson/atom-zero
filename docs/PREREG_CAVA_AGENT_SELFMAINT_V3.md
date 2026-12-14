# Pre-registration: Cava Agent self-maintenance gate v3

Frozen 2026-12-14, before the v3 hidden tests are authored and before any v3
run. v1 and v2 tasks are not reused.

## Protocol

- Agent: `research/cava_function_agent.py` with targeted repair (repairs only
  the functions/methods named in the failure output; assertions repeated).
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v3_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, temperature 0, stable SSH tunnel. A model
  5xx/tunnel failure counts as a task failure, not a silent retry.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds.
- No human repair after a task starts.

## Tasks

### V3-T1 tool versions

Add `tool_versions(tools=None)` to `src/atomzero/accepted_tools.py`.

- Default loads the packaged registry; a mapping filters to its functions.
- Return a dict mapping `int version` to `int count`, in ascending version
  order.
- Hidden tests: packaged registry has `{9: 8}`; subset counts; `{}` for an
  empty mapping.

### V3-T2 check kinds

Add `check_kinds(packet)` to `src/atomzero/agent_bridge.py` and show it in
`render_markdown`.

- Validate checks like the module does.
- Return the sorted unique kinds, e.g. `["aisc", "manual", "pytest"]`.
- Markdown contains a `Check kinds` line listing the same kinds.
- Hidden tests: mixed packet, malformed packet raises, markdown line.

### V3-T3 pending constraints

Add `ConversationMemory.pending_constraints(session_id)` to
`src/atomzero/conversation_memory.py` and
`CavaAgent.pending_constraints(session_id="default")` to
`src/atomzero/cava_agent.py`.

- Return the `value` strings of active constraints, sorted by record `id`.
- Superseded constraints are excluded.
- Hidden tests: one active, one superseded; ordering; empty session; facade.

### V3-T4 command duration

Replace `src/atomzero/sandbox.py::run_command` so every result includes
`duration_ms` (int, >= 0) in addition to `elapsed_seconds`.

- A fast command reports a small non-negative int.
- A command past the timeout reports `timed_out: True` and `duration_ms` at
  least 900.
- Hidden tests: field type, fast case, timeout case.

### V3-T5 blocked tasks

Add `blocked_tasks(records)` to `src/atomzero/priority.py`.

- Return the `value` strings of records whose `state` is `blocked`, sorted by
  record `id`.
- Missing state is treated as `open`, not blocked.
- Hidden tests: mixed states, ordering, empty list, missing state.

### V3-T6 claim sentences

Add `claim_sentences(text)` to `src/atomzero/claims.py`.

- Return the `text` strings from `extract_claims(text)`, in source order.
- Empty or too-short input returns `[]`.
- Hidden tests: three sentences in order, empty text, short fragment.

## Decision bands

| passes | decision |
|---:|---|
| 5-6 | strong signal for the constrained pipeline |
| 3-4 | meaningful |
| 2 | minimal |
| 0-1 | blocker |

Record every task's pass, trace, wall time and failure mode. Do not reuse this
set after seeing the results.
