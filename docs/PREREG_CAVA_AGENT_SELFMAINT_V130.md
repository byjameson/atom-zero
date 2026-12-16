# Pre-registration: Cava Agent self-maintenance gate v130

Frozen 2026-12-16, before the v130 hidden test package is committed and
before any run. v1-v129 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/memory_ledger.py:MemoryLedger.read:find:entries.append(event)`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### memory-ledger --list crashes on a non-object JSON line

`MemoryLedger.read` in `src/atomzero/memory_ledger.py` parses each non-empty
ledger line and appends it without checking that it is a JSON object. A line
that is valid JSON but not an object (for example `123`) is returned as-is;
`summary()` then calls `.get` on it and `atomzero-memory-ledger --list` exits
with `AttributeError: 'int' object has no attribute 'get'`.

Replace the selected `entries.append(event)` statement so a non-object line
raises `MemoryLedgerError` with the file and line number, matching how invalid
JSON is already reported. Valid events must still be returned unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
