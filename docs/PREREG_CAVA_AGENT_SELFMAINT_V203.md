# Pre-registration: Cava Agent self-maintenance gate v203

Frozen 2026-12-20, before the v203 hidden test package is committed and
before any run. v1-v202 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `660d5aca` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/improvement.py:_render_plan:lines:1034:1036` (complete
  `lines.append` statement; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_improvement_render_plan_large_priority_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### improvement._render_plan overflows and loses precision on integer priorities

`_render_plan` renders action priority with `f"{action['priority']:g}"`. For
Python ints, `:g` converts to float: `10**400` raises uncaught `OverflowError`
and `2**53 + 1` renders as `9.0072e+15`, losing exact precision even though
`build_plan` explicitly preserves exact integer priorities.

Render integer action priorities exactly with `str()` without float
conversion/overflow (including `10**400`, `-(10**400)`, and `2**53 + 1`)
while preserving float `:g` formatting, headers, acceptance/approval lines,
and normal/empty plans.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
