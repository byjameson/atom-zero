# Pre-registration: Cava Agent self-maintenance gate v1

Frozen 2026-12-14, before any task run. Six additive maintenance tasks on the
Atom Zero repository, each with hidden tests. This gate measures repo-level
autonomous implementation, not chat quality or benchmark scores.

## Protocol

- Base: a clean git worktree of the commit that adds this file; the exact SHA
  is recorded in the run manifest.
- Agent: `research/cava_repo_agent.py`, model `Qwen2.5-Coder-7B-Instruct`
  through the `/generate` endpoint, temperature 0, 14 model calls maximum per
  task, 20 minutes wall clock per task.
- The agent receives the issue text, the failing baseline tests and traced
  source files. It may read any repository file and patch source files.
- Tests are read-only. Hidden tests are copied into the worktree only after the
  agent finishes; the harness then runs the task command.
- A task passes only if the hidden tests pass and the existing targeted tests
  still pass. A `finish` claim without a passing run is rejected by the harness.
- No task is repaired by a human after the run starts. Failures are recorded.
- No internet is used by the agent.

## Tasks

### T1 - tool registry description

Add `describe_tools(tools=None)` to `src/atomzero/accepted_tools.py`.

- With no argument, load the packaged registry.
- Return a list of dicts sorted by tool name with exactly:
  `name`, `function`, `version`, `code_sha256`.
- `code_sha256` must equal `tool_registry.code_sha256(code)` for the same
  registry entry.
- Hidden tests: eight entries, sorted names, hash equality, explicit path.

### T2 - packet check summary

Add `check_summary(packet)` to `src/atomzero/agent_bridge.py` and show the
summary in `render_markdown`.

- Return `{"total": n, "pytest": x, "aisc": y, "manual": z}`.
- Reject malformed packets the same way `render_markdown` does.
- Hidden tests: mixed packet counts, zero counts, markdown contains a
  `Check summary` line with the same counts.

### T3 - Cava memory snapshot

Add `CavaAgent.snapshot()` and `ConversationMemory.counts(session_id)`.

- `snapshot()` returns `session_id`, per-type counts, the current views and the
  ranked task list.
- Superseded records are excluded from active views; raw counts include them.
- Hidden tests: observe a constraint, supersede it, add a task; check counts,
  active views and ranking.

### T4 - sandbox timing

Extend `sandbox.run_tests` results with `duration_seconds` (float, >= 0) and
`timed_out` (bool). Propagate `timed_out` through
`research/structured_controller.py::ToolSession.run_tests`.

- A fast command reports `timed_out: false`.
- A command that sleeps past the timeout reports `timed_out: true` and a
  non-zero return code.
- Hidden tests: both cases and field types.

### T5 - priority due list

Add `due_tasks(records, now=None)` to `src/atomzero/priority.py` and
`CavaAgent.due_tasks()`.

- Select records carrying a valid `due:YYYY-MM-DD` tag.
- Return dicts with the record, the parsed due date and days remaining, sorted
  by due date then record id.
- Invalid or missing dates are ignored, not errors.
- Hidden tests: ordering, invalid dates, days remaining, Cava facade.

### T6 - claims export

Add `export_claims(path)` to `src/atomzero/claims.py`.

- Write a JSON array of claims sorted by claim id, with stable keys and no
  internal objects.
- Return the number of claims written.
- An empty ledger writes `[]` and returns 0.
- Hidden tests: round-trip JSON, ordering, count, empty case.

## Decision bands

| passes | decision |
|---:|---|
| 5-6 | strong repo-level signal for this scaffold; still not an ASI/RSI claim |
| 3-4 | meaningful: the multi-file loop works on simple additive tasks |
| 2 | minimal: only the easiest task shape transfers |
| 0-1 | blocker: the 7B free-form loop is not a repo agent; next step is a stronger planner or a different model |

Record every task's reward, trace, failing test output and wall time. A timeout
or harness error counts as a failure, not a retry. This subset is not reused
for a second claim after tuning.

## Spec clarifications before the run

No task had been run when these interfaces were pinned down; the behavior and
bands are unchanged.

- T1: `describe_tools(tools=None)` takes an optional `load_tools()` mapping and
  filters to its functions; `None` uses the packaged registry.
- T3: `counts` is `{type: {"total": int, "active": int}}` for the five record
  types; `snapshot` returns exactly `session_id`, `counts`, `views`, `ranked`.
- T5: one record with several valid due tags uses its earliest date; `days` is
  a float and may be negative.
- T6: the call is `export_claims(claims, path)`; claims are supplied by the
  caller, so the function does not guess a ledger source.

