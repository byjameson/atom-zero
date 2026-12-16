# Pre-registration: Cava Agent self-maintenance gate v85

Frozen 2026-12-16, before the v85 hidden test package is committed and before any
run. v1-v84 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/freshness.py` `_resolve_now`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the timestamp audit and issue_finder branch
(`research/issue_finder.py`).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/freshness.py:_resolve_now:find:return now.date()`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### freshness.py `_resolve_now` converts aware datetime objects to the host-local calendar date

`_resolve_now` in `src/atomzero/freshness.py` returns `now.date()` directly
when `now` is a `datetime` instance. For timezone-aware datetimes this keeps
the calendar date written in the timestamp's own offset instead of converting
the instant to the host-local calendar date with `astimezone()`. Equivalent
instants with different offsets therefore produce different dates, unlike the
ISO string branch already fixed in v77.

Required behavior:

- Replace only the `return now.date()` statement in the
  `isinstance(now, datetime)` branch so timezone-aware objects return
  `now.astimezone().date()` while naive datetimes keep returning
  `now.date()`.
- Keep `date` objects, ISO date/datetime strings, the `None` fallback and
  invalid-string `ValueError` behavior unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
