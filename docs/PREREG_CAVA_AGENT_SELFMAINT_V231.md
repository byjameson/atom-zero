# Pre-registration: Cava Agent self-maintenance gate v231

Frozen 2026-12-21, before the v231 hidden test package is committed and
before any run. v1-v230 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e92354ad` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/agent_runtime.py:AgentSession.plan_runs:lines:227:232` (limit
  clamp, runs lookup, list check, and return filtering).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_agent_session_plan_runs_limit_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### AgentSession.plan_runs returns one run for non-positive limit

`AgentSession.plan_runs` clamps `limit` with `max(1, ...)`, so `limit <= 0`
returns the newest plan-run record instead of `[]`.

`AgentSession.plan_runs` must return `[]` for `limit <= 0`, while preserving
positive limits (newest-first, capped at 20), default behavior, non-list store
handling, dict-only filtering, and deep-copied results.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
