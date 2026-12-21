# Pre-registration: Cava Agent self-maintenance gate v269

Frozen 2026-12-22, before the v269 hidden test package is committed and before
any run. v1-v267 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dee28784`.
- Selector: `--replace-region src/atomzero/aisc_spec.py:main:lines:314:322`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_aisc_spec_main_error_exit_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### aisc_spec.main leaks SystemExit/OverflowError on invalid input

`main` calls parser.exit (SystemExit) and does not catch OverflowError on huge metrics.

`aisc_spec.main` must return code 2 with stderr `error: ...` for missing/malformed profile, invalid metrics including huge ints, and invalid generated-on values, preserving valid check/write/json exit codes and output.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
