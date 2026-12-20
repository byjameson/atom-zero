# Pre-registration: Cava Agent self-maintenance gate v187

Frozen 2026-12-20, before the v187 hidden test package is committed and
before any run. v1-v186 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e76c844f` (the prereg commit that adds this
  package).
- Selector: `src/atomzero/conversation_memory.py:ConversationMemory.add_record:lines:234:240`
  (region replacement; the selected merge update block).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_conversation_memory_add_record_value_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### conversation_memory.add_record merge drops the new value

In `ConversationMemory.add_record` (`src/atomzero/conversation_memory.py`),
when an active record already exists for the same `(session_id, type, key)`,
the merge path updates `evidence`, `confidence` and `tags` but never stores
the incoming `value`. The FTS row is only refreshed when a tag was added and
is rebuilt from `existing["value"]`, so both `records.value` and
`records_fts.value` keep the old text; two distinct constraints sharing the
first-8-token key prefix collide and the newer value is silently lost from
records, FTS search and context.

Replace the merge update block so the incoming `value` is persisted and the
FTS row is refreshed when the value changed (as well as when a new tag was
added), while preserving evidence/confidence/tag merging and returning the
existing record id.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
