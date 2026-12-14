# Pre-registration: Cava Agent self-maintenance gate v8

Frozen 2026-12-14, before the v8 hidden tests are authored and before any v8
run. v1-v7 tasks are not reused. This is a focused **real-issue** gate: two
existing Atom Zero functions are repaired, not new helpers added.

## Protocol

- Agent: `research/cava_function_agent.py` with focused test selection,
  previous-body repair feedback, no-change rejection, method-focused prompts
  (the exact method source, not the whole class) and the required-helper
  source block.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v8_<task>.py` before the run and
  read-only.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, temperature 0, a **fresh**
  pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Tasks

### V8-T1 scoreboard validation count

Repair `_validate(runs)` in `src/atomzero/scoreboard.py`.

Current defects:

- the `valid` list is appended only while the global `errors` list is empty,
  so after the first invalid entry no later valid entry is ever recorded;
- the function returns `(errors, runs)` instead of `(errors, valid)`, so
  `verify_runs(...)[\"entries\"]` reports the input length instead of the
  number of valid entries.

Required behavior:

- Validate each entry with the existing rules and keep every entry that has no
  errors of its own in `valid`, regardless of earlier invalid entries.
- Return `(errors, valid)`.
- `verify_runs` must report the valid-entry count; `summarize_runs` must keep
  raising on invalid input.
- Do not change the validation rules or the public record shape.

### V8-T2 memory record order

Repair `ConversationMemory.records(...)` in
`src/atomzero/conversation_memory.py`.

Current defect: the query orders only by `valid_from DESC`. `valid_from` has
one-second precision, so records written in the same second tie and SQLite
returns insertion order (oldest first), violating the newest-first intent.

Required behavior:

- Add `rowid DESC` as the tie-break after `valid_from DESC`.
- Keep the existing type/state filters and return shape.
- Same-second records must be returned newest first; older records must still
  come first by `valid_from` when the timestamps differ.

## Decision bands

This set has two real fixes, so it does not use the six-task bands:

| passes | decision |
|---:|---|
| 2 | both real fixes pass |
| 1 | partial |
| 0 | blocker |

Record every task's pass, trace, wall time and failure mode. Do not reuse this
set after seeing the results.
