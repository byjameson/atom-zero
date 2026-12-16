# Pre-registration: Cava Agent self-maintenance gate v108

Frozen 2026-12-16, before the v108 hidden test package is committed and before
any run. v1-v107 tasks are not reused. This is a **single-region CLI input
error** gate on `src/atomzero/plan_audit.py` `main`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/plan_audit.py:main:find:if args.file:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### plan_audit.py `main` handles malformed plan input

`main` in `src/atomzero/plan_audit.py` loads plan JSON from `--file`,
`--steps` or stdin with unguarded `open` and `json.loads` calls. Malformed
JSON raises `json.JSONDecodeError`; a missing or unreadable `--file` raises
`OSError`. The CLI exits with a traceback instead of a clean input error. The
preceding `--session` branch already catches `(OSError, ValueError)`, prints
`atomzero-plan: {exc}` to stderr and returns 2.

Required behavior:

- Replace the selected `if args.file: ... elif args.steps: ... else: ...`
  loading block with the same three branches inside a `try:` block and an
  `except (OSError, ValueError) as exc:` handler that prints
  `atomzero-plan: {exc}` to stderr and returns 2.
- Keep valid `--file`, `--steps` and stdin behavior, the subsequent
  `audit_plan` call and its exit codes unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
