# Pre-registration: Cava Agent self-maintenance gate v233

Frozen 2026-12-21, before the v233 hidden test package is committed and
before any run. v1-v232 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `2f4f6610` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/context_budget.py:plan_hits:lines:33:34` (max_chars/max_items
  clamp statements).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_context_budget_plan_bounds_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### context_budget.plan_hits coerces and clamps non-positive bounds

`plan_hits` uses `max(1, int(...))` for max_chars/max_items, coercing bools/
floats/strings and clamping zero/negative bounds to 1 instead of rejecting.

`plan_hits` must require positive integer `max_chars` and `max_items`
(rejecting bool, float, string, and non-positive values with `ValueError`)
while preserving valid budget selection, first-hit retention, dropped reasons,
and token estimates.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
