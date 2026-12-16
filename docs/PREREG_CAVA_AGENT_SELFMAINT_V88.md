# Pre-registration: Cava Agent self-maintenance gate v88

Frozen 2026-12-16, before the v88 hidden test package is committed and before
any run. v1-v87 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/briefing.py` `_today_from_now`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the timestamp audit branch and prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/briefing.py:_today_from_now:find:return now.date().isoformat()`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### briefing.py `_today_from_now` aware datetime normalizes to local calendar date

`_today_from_now` in `src/atomzero/briefing.py` returns
`now.date().isoformat()` directly when `now` is a datetime. For a
timezone-aware datetime this emits the calendar date in the written offset
instead of converting the instant to host-local time, so equivalent instants
represented with different offsets produce different dates.

Required behavior:

- In `_today_from_now`, when `now` is a datetime with `tzinfo` set, convert it
  with `astimezone()` before formatting the calendar date as `YYYY-MM-DD`.
- Keep naive datetimes, date-only/naive datetime strings and the invalid-string
  fallback to `date.today()` unchanged.
- Replace only the `return now.date().isoformat()` statement in
  `_today_from_now`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Risks

- Hidden expectations derive local dates with `astimezone()` so they hold on
  any host timezone; implementations must keep naive datetimes unchanged.
