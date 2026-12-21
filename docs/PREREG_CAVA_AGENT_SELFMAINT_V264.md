# Pre-registration: Cava Agent self-maintenance gate v264

Frozen 2026-12-21, before the v264 hidden test package is committed and
before any run. v1-v261 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b58c7ce2` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/audit.py:main:lines:140:158`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_audit_main_invalid_aisc_path_exit_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### audit.main lets invalid --aisc-path SystemExit escape

`main` catches only RuntimeError, so invalid `--aisc-path` escapes as
SystemExit in normal/coverage/json modes.

`audit.main` must convert an invalid --aisc-path checkout into the standard
stderr input error with return code 2 in normal audit and --coverage modes
(including --json), while preserving resolve_aisc_path SystemExit, valid
checkout discovery, runtime-error handling, summary exit codes and coverage
reporting.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
