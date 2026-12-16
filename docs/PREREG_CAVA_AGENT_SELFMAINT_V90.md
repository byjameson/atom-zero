# Pre-registration: Cava Agent self-maintenance gate v90

Frozen 2026-12-16, before the v90 hidden test package is committed and before
any run. v1-v89 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/temporal.py` `parse_date`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/temporal.py:parse_date:find:return value.date()`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### temporal.py `parse_date` aware datetime resolves to host-local calendar date

`parse_date` in `src/atomzero/temporal.py` returns `value.date()` for any
`datetime` input. For a timezone-aware datetime this uses the wall date of the
datetime's own offset instead of converting the instant to the host-local
calendar date, so equivalent instants with different offsets can return
different dates. The ISO string branch already normalizes aware values with
`astimezone()`.

Required behavior:

- In `parse_date`, when `value` is a `datetime` instance with `tzinfo` set,
  convert the instant to host-local time with `value.astimezone()` before
  returning the calendar date.
- Keep naive datetime behavior, `date` instances and ISO date/datetime strings
  including invalid-value `ValueError` behavior unchanged.
- Replace only the `return value.date()` statement in `parse_date`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
