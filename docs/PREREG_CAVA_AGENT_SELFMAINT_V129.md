# Pre-registration: Cava Agent self-maintenance gate v129

Frozen 2026-12-16, before the v129 hidden test package is committed and
before any run. v1-v128 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/memory_ledger.py:MemoryLedger.verify:find:missing = REQUIRED_KEYS - set(event)`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### memory-ledger --verify crashes on a non-object JSON line

`MemoryLedger.verify` in `src/atomzero/memory_ledger.py` assumes every
non-empty line of the ledger is a JSON object. A line that is valid JSON but
not an object (for example `123` or `null`) reaches
`REQUIRED_KEYS - set(event)` and raises
`TypeError: 'int' object is not iterable` instead of reporting the corruption.
`atomzero-memory-ledger --verify` therefore exits with a traceback.

Replace the selected `missing = ...` statement so a non-object line is recorded
as a verification error with its line number and the scan continues; valid
events must still be checked exactly as before.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
