# Pre-registration: Cava Agent self-maintenance gate v207

Frozen 2026-12-20, before the v207 hidden test package is committed and
before any run. v1-v206 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `d743bf2e` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/improvement.py:verify_ledger:lines:899:901` (complete
  statement block; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_improvement_verify_ledger_int_version_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### improvement.verify_ledger accepts float version 1.0

`verify_ledger` checks ledger record version with equality, so float
`version: 1.0` passes because `1.0 == 1`; `verify_ledger` returns `ok: True`
and `summarize_ledger` accepts it even though the schema requires integer
version 1.

Require version to be a real non-bool integer equal to 1 (reject float
`1.0`, booleans, strings and other values), preserving valid records and
all other ledger validation/error reporting.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
