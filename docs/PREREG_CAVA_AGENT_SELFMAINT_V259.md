# Pre-registration: Cava Agent self-maintenance gate v259

Frozen 2026-12-21, before the v259 hidden test package is committed and
before any run. v1-v258 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e5bd6176` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/sandbox.py:run_tests:lines:223:225`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_sandbox_run_tests_temp_home_cleanup_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### sandbox.run_tests leaves temporary HOME directories behind

`run_tests` creates a default temp home via `sanitized_env` inline and never
removes it on success/failure/timeout/invalid worktree.

`run_tests` must remove the temporary `atomzero-sandbox-home-*` directory it
creates for default-env runs on success, failed commands, timeouts and invalid
worktrees, while preserving explicit `env` passthrough, pytest summary
parsing, result fields and `sanitized_env` caller ownership.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
