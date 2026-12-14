# Pre-registration: Cava Agent self-maintenance gate v5

Frozen 2026-12-14, before the v5 hidden tests are authored and before any v5
run. v1-v4 tasks are not reused.

## Protocol

- Agent: `research/cava_function_agent.py` with focused test selection (the
  hidden test named by the task command, not every test in the repo), the
  previous rejected body in repair prompts, the exact-contract block, and
  no-change edit rejection.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v5_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, stable endpoint.
  A model or tunnel failure counts as a task failure, not a silent retry.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds.
- No human repair after a task starts.

## Tasks

### V5-T1 overdue tasks

Add `overdue_tasks(records, now)` to `src/atomzero/priority.py`.

- `records` is a list of record dicts with `id`, `value`, `state` and optional
  `tags` (a list or a JSON string).
- A `due:YYYY-MM-DD` tag marks a due date. Invalid due tags are ignored.
- Return the `value` strings of records whose earliest due date is strictly
  before the date of `now`, sorted by due date and then by record `id`.
- A due date equal to `now`'s date is not overdue. Empty input returns `[]`.

### V5-T2 agent overdue tasks

Add `CavaAgent.overdue_tasks(session_id="default", now=None)` to
`src/atomzero/cava_agent.py`.

- Read the session's `task` records from `self.memory`.
- Apply the same due-date rule as V5-T1 without importing a helper that this
  worktree does not contain.
- Return the values sorted by due date and then by record `id`.
- Hidden tests cover ordering, a due date equal to `now`, an invalid tag and an
  empty session.

### V5-T3 event count

Add `ConversationMemory.event_count(session_id)` to
`src/atomzero/conversation_memory.py`.

- Return the number of stored events for that session as an `int`.
- An unknown session returns `0`; other sessions are not counted.
- Hidden tests: empty, two turns, a second session.

### V5-T4 sensitive key

Add `is_sensitive_key(key)` to `src/atomzero/sandbox.py`.

- Return `True` when the key matches the module's existing token-like pattern
  (`_SENSITIVE_KEY_RE`), else `False`.
- The check is case-insensitive and accepts non-string keys by converting them
  to text.
- Hidden tests: token, secret, API key, cloud key, `PATH`, an unrelated key.

### V5-T5 source pages

Add `source_pages(hits)` to `src/atomzero/doc_memory.py`.

- Return the sorted unique integer `page` values from a list of hit dicts.
- Missing, `None`, boolean and non-integer pages are ignored.
- Hidden tests: duplicates, unsorted pages, mixed types, empty list.

### V5-T6 claim spans

Add `claim_spans(text)` to `src/atomzero/claims.py`.

- Use `extract_claims(text)`; return a list of `[start, end]` integer pairs in
  source order.
- `text[start:end]` must equal the claim text.
- Empty or too-short text returns `[]`.

## Decision bands

| passes | decision |
|---:|---|
| 5-6 | strong signal for the constrained pipeline |
| 3-4 | meaningful |
| 2 | minimal |
| 0-1 | blocker |

Record every task's pass, trace, wall time and failure mode. Do not reuse this
set after seeing the results.
