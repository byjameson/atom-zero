# Pre-registration: Cava Agent self-maintenance gate v150

Frozen 2026-12-17, before the v150 hidden test package is committed and
before any run. v1-v149 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/conversation_memory.py:ConversationMemory.add_record:find:if state not in ALLOWED[type]:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### add_record accepts a terminal initial state and leaves a zombie record

`ConversationMemory.add_record` in `src/atomzero/conversation_memory.py`
validates that the requested state is a known state of the type, but not that
it can be an *initial* state. Creating a record with `state="revoked"` (or a
task with `state="done"`) writes a record whose `valid_to` stays NULL even
though the state is terminal. The record is invisible to active views, cannot
be transitioned out (terminal states have no transitions), permanently blocks
new records with the same key through `_active_by_key`, and a later
`add_turn` raises `ValueError: invalid transition ...` after the event has
already been committed.

Replace the selected `if state not in ALLOWED[type]:` statement so a terminal
state is rejected at creation with a clear `ValueError` (the design rule is
that terminal states keep `valid_to` and a transition history). Initial states
such as `active` and the task `open` state must keep working.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
