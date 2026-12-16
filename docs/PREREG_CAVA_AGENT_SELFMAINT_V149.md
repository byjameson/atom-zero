# Pre-registration: Cava Agent self-maintenance gate v149

Frozen 2026-12-17, before the v149 hidden test package is committed and
before any run. v1-v148 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/conversation_memory.py:ConversationMemory.add_record:find:record_id = "m_" + uuid.uuid4().hex[:16]`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### add_record consumes a tags iterable twice

`ConversationMemory.add_record` in `src/atomzero/conversation_memory.py`
serializes `tags` with `json.dumps(list(tags))` for the record row and then
passes the same object to `_fts_insert`, which joins it again. For a generator
or any other one-shot iterable the second use is empty, so the record stores
its tags but the full-text index has none of them: `search` cannot find the
record by its tags.

Replace the selected `record_id = ...` statement so the tags iterable is
materialized once before both uses. List tags and the stored JSON must stay
unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
