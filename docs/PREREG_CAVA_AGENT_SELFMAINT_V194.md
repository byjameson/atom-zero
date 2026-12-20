# Pre-registration: Cava Agent self-maintenance gate v194

Frozen 2026-12-20, before the v194 hidden test package is committed and
before any run. v1-v193 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `f4e9728e` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/memory_ledger.py:MemoryLedger.read:lines:104:110`
  (complete statements: filter checks and object-type validation order;
  region span verified `(104, 110)` on current HEAD).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_memory_ledger_read_filter_validation_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### MemoryLedger.read crashes on non-object ledger entries when filters are supplied

`MemoryLedger.read` checks `op` and `scope` filters via `event.get(...)`
before validating that the parsed JSON line is a dict. For valid JSON
non-object lines (`[1, 2]`, `"text"`, `123`, `null`), `read()` without filters
raises `MemoryLedgerError(... ledger entry must be a JSON object)`, but
filtered `read(op=...)` or `read(scope=...)` raises an uncaught
`AttributeError`.

Validate that every parsed ledger line is a JSON object before applying the
`op`/`scope` filters, raising `MemoryLedgerError` with line number for any
non-object entry regardless of filters, while preserving valid filtered reads
and existing malformed-JSON handling.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
