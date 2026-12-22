# Pre-registration: Cava Agent self-maintenance gate v279

Frozen 2026-12-22, before the v279 hidden test package is committed and before
any run. v1-v276 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `4c6ab6ac`.
- Selector: `--replace-region src/atomzero/reliability.py:_format_timestamp:lines:95:95`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_reliability_format_timestamp_utc_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### reliability._format_timestamp leaks OverflowError on extreme aware datetimes

astimezone(timezone.utc) raises uncaught OverflowError for extreme aware datetimes/offset strings.

`_format_timestamp` must convert overflow to ValueError, preserving UTC Z formatting and unchanged add_observation ledger on failure.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
