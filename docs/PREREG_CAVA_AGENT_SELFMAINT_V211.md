# Pre-registration: Cava Agent self-maintenance gate v211

Frozen 2026-12-20, before the v211 hidden test package is committed and
before any run. v1-v210 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `3620313b` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/memory_ledger.py:MemoryLedger.read:last_return` (single
  "return entries..." statement, line 112).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_memory_ledger_read_limit_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### MemoryLedger.read returns one event for limit <= 0

`MemoryLedger.read` clamps `limit` with `max(1, int(limit))`, so `limit=0` and
negative limits return the newest event instead of `[]`.

`MemoryLedger.read` must return `[]` for `limit <= 0` (including with `op`/
`scope` filters) while preserving newest-first ordering, positive/default
limits, filtering, and malformed-line validation.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
