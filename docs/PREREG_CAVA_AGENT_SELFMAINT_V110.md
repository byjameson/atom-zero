# Pre-registration: Cava Agent self-maintenance gate v110

Frozen 2026-12-16, before the v110 hidden test package is committed and
before any run. v1-v109 tasks are not reused. This is a **single-region
budget amount order** gate on `src/atomzero/numeric_router.py`
`route_numeric`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/numeric_router.py:route_numeric:find:if _MONEY_ASK_RE.search(last):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### numeric_router.py `route_numeric` finds the budget amount

`route_numeric` in `src/atomzero/numeric_router.py` handles a budget question
with two amounts in the last turn by assuming the first amount is always the
limit and the last amount is always the spend. That is only correct for
phrases such as `My budget is $500, can I spend $300?`. For
`Can I spend $300 if my budget is $500?` the amounts are reversed, so it
answers `No, $500 is over your $300 budget by $200.` The same reversal
affects `Can I spend $300? My budget is $500.` and
`Is $300 okay if my budget is $500?`.

Required behavior:

- Replace the selected budget block (selector needle
  `if _MONEY_ASK_RE.search(last):`) so its single-turn branch locates the
  budget/limit marker with `_MONEY_LIMIT_RE`, searches `_MONEY_RE` from the
  start of that marker, and uses the amount that follows the marker as the
  limit. The other amount is the spend.
- Keep the earlier-turn branch, the limit-first/spend-last fallback when no
  amount follows the marker, the final `_budget_answer` call, the returned
  dict shape and the time branch unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
