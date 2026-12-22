# Pre-registration: Cava Agent self-maintenance gate v295

Frozen 2026-12-22, before the v295 hidden test package is committed and before
any run. v1-v294 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-29 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `16691f8b`.
- Selector: `--replace-region src/atomzero/numeric_router.py:_amount:lines:72:72`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_numeric_router_large_amount_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### numeric_router._amount converts huge finite dollar amounts to float infinity

`_amount` returns `float(text.replace(",", ""))`; a 400-digit dollar amount becomes `inf`, so `route_numeric` budget answers raise `OverflowError: cannot convert float infinity to integer` from `_money`/`int(value)` instead of returning the budget answer.

`_amount` must parse the amount with `decimal.Decimal` (commas removed) and convert `InvalidOperation` into the existing `ValueError` shape, preserving exact huge amounts through `_money`/`_budget_answer` and normal comma/decimal formatting, comparisons, time routing, fallback and invalid-amount behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
