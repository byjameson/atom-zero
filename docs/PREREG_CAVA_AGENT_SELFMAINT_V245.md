# Pre-registration: Cava Agent self-maintenance gate v245

Frozen 2026-12-21, before the v245 hidden test package is committed and
before any run. v1-v244 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `229aa648` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/trend.py:_load_ledger:lines:29:30` (the `splitlines()` loop
  lines).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_trend_load_ledger_separators_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### trend._load_ledger splits on Unicode line separators

`_load_ledger` uses `splitlines()`, splitting U+2028/U+2029/U+0085 inside JSON
string values and raising invalid JSON for valid records.

`trend._load_ledger` must split records only on actual newline characters so
valid Unicode line-separator characters inside JSON strings load unchanged,
while preserving blank-line skipping, CRLF, BOM, missing-file and invalid-entry
behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
