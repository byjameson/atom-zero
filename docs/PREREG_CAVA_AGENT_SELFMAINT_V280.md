# Pre-registration: Cava Agent self-maintenance gate v280

Frozen 2026-12-22, before the v280 hidden test package is committed and before
any run. v1-v279 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-24 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `46d3d91c`.
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.integrity:lines:2070:2074`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_integrity_transaction_lock_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.DocMemory.integrity leaves an open write transaction/lock

The FTS5 `INSERT INTO docs(docs) VALUES('integrity-check')` statement starts a write transaction that `integrity()` never commits or rolls back, so a clean check leaves `in_transaction=True` and holds a write lock that blocks other connections.

`DocMemory.integrity` must leave the connection's transaction state unchanged after its FTS5 integrity check (using a savepoint/rollback that preserves any caller-owned outer transaction), so a clean check leaves `in_transaction` false and does not block an independent writer, while still reporting orphan rows and FTS errors and keeping index row counts unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
