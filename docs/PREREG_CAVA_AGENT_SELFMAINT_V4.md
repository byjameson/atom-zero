# Pre-registration: Cava Agent self-maintenance gate v4

Frozen 2026-12-14, before the v4 hidden tests are authored and before any v4
run. v1-v3 tasks are not reused.

## Protocol

- Agent: `research/cava_function_agent.py` with targeted repair, class-focused
  prompts, unfenced fallback and safe import placement.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v4_<task>.py` before the run and
  read-only.
- Model: a stable capable endpoint (7B or better), temperature 0. A model or
  tunnel failure counts as a task failure, not a silent retry.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds.
- No human repair after a task starts.

## Tasks

### V4-T1 tool functions

Add `tool_functions(tools=None)` to `src/atomzero/accepted_tools.py`.

- Default loads the packaged registry; a mapping filters to its functions.
- Return the sorted list of function names (strings).
- Hidden tests: eight functions, sorted, subset, empty mapping.

### V4-T2 check targets

Add `check_targets(packet)` to `src/atomzero/agent_bridge.py`.

- Validate checks like the module does.
- Return the sorted target strings (everything after the first `:`).
- Hidden tests: three targets, duplicates collapsed, malformed packet raises.

### V4-T3 active facts

Add `ConversationMemory.active_facts(session_id)` to
`src/atomzero/conversation_memory.py` and
`CavaAgent.active_facts(session_id="default")` to `src/atomzero/cava_agent.py`.

- Return active fact values sorted by record id.
- Superseded facts are excluded.
- Hidden tests: one active, one superseded, ordering, empty, facade.

### V4-T4 worker env

Replace `src/atomzero/sandbox.py::cleaned_env` so it also drops
`HF_HOME`, `TRANSFORMERS_CACHE`, `TORCH_HOME` and `XDG_CACHE_HOME`, while
keeping `PATH` and unrelated keys.

- The existing token-like and proxy removal must continue to work.
- Hidden tests: custom env mapping with cache keys, tokens, proxy and PATH.

### V4-T5 in-progress tasks

Add `in_progress_tasks(records)` to `src/atomzero/priority.py`.

- Return `value` strings for records whose `state` is exactly `in_progress`,
  sorted by record `id`.
- Missing state is not in-progress.
- Hidden tests: mixed states, ordering, empty list.

### V4-T6 shortest claim

Add `shortest_claim(text)` to `src/atomzero/claims.py`.

- Use `extract_claims(text)`; return the text of the claim with the fewest
  characters (ties keep the earlier claim); return `None` when no claim.
- Hidden tests: three sentences, tie order, empty/short input.

## Decision bands

| passes | decision |
|---:|---|
| 5-6 | strong signal for the constrained pipeline |
| 3-4 | meaningful |
| 2 | minimal |
| 0-1 | blocker |

Record every task's pass, trace, wall time and failure mode. Do not reuse this
set after seeing the results.
