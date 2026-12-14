# Pre-registration: Cava Agent self-maintenance gate v7

Frozen 2026-12-14, before the v7 hidden tests are authored and before any v7
run. v1-v6 tasks are not reused.

## Protocol

- Agent: `research/cava_function_agent.py` with focused test selection,
  previous-body repair feedback, no-change rejection, `--require` contract
  checks and the **required-helper source block** (the helper's return shape is
  visible in the prompt).
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v7_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, a **fresh**
  pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Tasks

### V7-T1 ranked values

Add `ranked_values(records)` to `src/atomzero/priority.py`.

- Use the module's existing `rank_tasks(records)`.
- Return the `value` strings in ranked order.
- Empty input returns `[]`; do not mutate the records.
- Contract: the body must call `rank_tasks(`.

### V7-T2 superseded values

Add `ConversationMemory.superseded_values(session_id)` to
`src/atomzero/conversation_memory.py`.

- Return the `value` strings of records whose state is exactly `superseded`,
  sorted by record `id`.
- Active records and other sessions are excluded.
- An unknown session returns `[]`.

### V7-T3 hit titles

Add `hit_titles(hits)` to `src/atomzero/doc_memory.py`.

- Return the sorted unique non-empty `title` strings from a list of hit dicts.
- Missing, `None` and non-string titles are ignored.
- An empty list returns `[]`.

### V7-T4 claim count

Add `claim_count(text)` to `src/atomzero/claims.py`.

- Use the existing `extract_claims(text)`.
- Return the number of claims as an `int`.
- Empty or too-short text returns `0`.

### V7-T5 names by status

Add `names_by_status(registry, status)` to `src/atomzero/tool_registry.py`.

- Accept a `ToolRegistry` and a status string.
- Return the sorted tool `name` strings whose `status` equals the argument.
- A missing status counts as `accepted`; an unknown status returns `[]`.
- An empty registry returns `[]`.

### V7-T6 event texts

Add `ConversationMemory.event_texts(session_id)` to
`src/atomzero/conversation_memory.py`.

- Return the event texts in insertion order (the event table's `rowid`).
- Other sessions are excluded; an unknown session returns `[]`.

## Decision bands

| passes | decision |
|---:|---|
| 5-6 | strong signal for the constrained pipeline |
| 3-4 | meaningful |
| 2 | minimal |
| 0-1 | blocker |

Record every task's pass, trace, wall time and failure mode. Do not reuse this
set after seeing the results.
