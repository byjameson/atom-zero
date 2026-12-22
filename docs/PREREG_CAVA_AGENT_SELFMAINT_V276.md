# Pre-registration: Cava Agent self-maintenance gate v276

Frozen 2026-12-22, before the v276 hidden test package is committed and before
any run. v1-v273 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `52a245a6`.
- Selector: `--replace-region src/atomzero/improvement.py:_format_timestamp:lines:745:748`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_improvement_format_timestamp_utc_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### improvement._format_timestamp leaks OverflowError on extreme aware datetimes

astimezone conversion raises OverflowError for extreme aware datetimes/offset strings.

`_format_timestamp` must raise ValueError for UTC-range overflow, preserving canonical UTC Z formatting and unchanged ledgers on failure.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
