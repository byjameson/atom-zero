# Pre-registration: Cava Agent self-maintenance gate v202

Frozen 2026-12-20, before the v202 hidden test package is committed and
before any run. v1-v201 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ed179270` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/conversation_memory.py:ConversationMemory.search:lines:455:481`
  (complete try/except + if/elif block; class method).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_conversation_memory_lexical_no_match_fallback_t1.py`
  before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### ConversationMemory lexical search returns unrelated recent records on zero matches

`ConversationMemory.search` sets `rows = []` on FTS5 query failure, and
`elif not rows:` treats every empty FTS result as an FTS failure and runs
`SELECT * FROM records ... ORDER BY valid_from DESC ... LIMIT ?`. A working
lexical query with zero matches therefore returns newest unrelated session
records, and `context(session_id, query)` lists them under RELEVANT.

Return `[]` when a working lexical FTS5 query matches zero records, restrict
the latest-record SQL fallback to an actual `sqlite3.OperationalError`
(track with `fts_failed`), and preserve matching lexical results, hybrid/
neural reranking, empty-query behavior, and context behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
