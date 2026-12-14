# Pre-registration: Cava Agent self-maintenance gate v6

Frozen 2026-12-14, before the v6 hidden tests are authored and before any v6
run. v1-v5 tasks are not reused.

## Protocol

- Agent: `research/cava_function_agent.py` with focused test selection,
  previous-body repair feedback, no-change rejection and `--require` contract
  enforcement (a generated body must contain the named existing helper).
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v6_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, a **fresh**
  pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Tasks

### V6-T1 due dates

Add `due_dates(record)` to `src/atomzero/priority.py`.

- Read `record["tags"]`; it may be a list or a JSON-encoded list string.
- A `due:YYYY-MM-DD` tag is valid only when the date parses. Invalid tags are
  ignored.
- Return the sorted unique valid date strings (`YYYY-MM-DD`).
- No tags, malformed JSON or an empty record returns `[]`.
- Contract: the body must call `json.loads`.

### V6-T2 all tags

Add `ConversationMemory.all_tags(session_id)` to
`src/atomzero/conversation_memory.py`.

- Read every record for the session; each record's `tags` is a JSON-encoded
  list string.
- Return the sorted unique tag strings across records.
- An unknown session returns `[]`; other sessions are not included.
- Contract: the body must call `json.loads`.

### V6-T3 green commits

Add `green_commits(runs)` to `src/atomzero/scoreboard.py`.

- Validate the runs with the module's existing `_validate` rules; invalid
  input raises `ValueError` with the validation errors.
- Return the `commit` strings of runs whose `tests_failed` is `0`, sorted by
  `at` and then by `commit`.
- Empty input returns `[]`.
- Contract: the body must call `_validate`.

### V6-T4 status counts

Add `status_counts(registry)` to `src/atomzero/tool_registry.py`.

- Accept a `ToolRegistry`; count its `tools` by `status`.
- Return a dict with exactly the keys `accepted` and `rejected`, including
  zeros. An unknown status is ignored.
- A missing status counts as `accepted`.
- Empty registry returns `{"accepted": 0, "rejected": 0}`.

### V6-T5 hit sources

Add `hit_sources(hits)` to `src/atomzero/doc_memory.py`.

- Return the sorted unique non-empty `source` strings from a list of hit
  dicts.
- Missing, `None` and non-string sources are ignored.
- An empty list returns `[]`.

### V6-T6 last event text

Add `ConversationMemory.last_event_text(session_id)` to
`src/atomzero/conversation_memory.py`.

- Return the text of the most recently inserted event for the session, or
  `None` when there is no event.
- Other sessions are not included.
- Hidden tests: empty, two events, a second session.

## Decision bands

| passes | decision |
|---:|---|
| 5-6 | strong signal for the constrained pipeline |
| 3-4 | meaningful |
| 2 | minimal |
| 0-1 | blocker |

Record every task's pass, trace, wall time and failure mode. Do not reuse this
set after seeing the results.
