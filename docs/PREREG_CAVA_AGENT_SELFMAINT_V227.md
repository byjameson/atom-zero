# Pre-registration: Cava Agent self-maintenance gate v227

Frozen 2026-12-21, before the v227 hidden test package is committed and
before any run. v1-v226 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `485a3c98` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/tool_planner.py:execute_plan:lines:272:284` (results init,
  evidence preflight, and `for step in plan:` loop header).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_tool_planner_plan_atomicity_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### tool_planner.execute_plan leaves partial task mutations on bad task_complete

`execute_plan` preflights evidence docs but not task_complete target IDs, so a
plan with `task_add` then `task_complete` for a missing task returns error
after the add was already applied.

`execute_plan` must reject up front (error, `results: []`, no task changes)
when a `task_complete` target is neither already present nor allocated by an
earlier `task_add` in the same plan, while preserving valid add-then-complete
plans, existing-task completion, missing-task errors, evidence preflight, and
confirmation-required behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
