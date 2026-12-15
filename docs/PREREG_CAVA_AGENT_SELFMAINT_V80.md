# Pre-registration: Cava Agent self-maintenance gate v80

Frozen 2026-12-16, before the v80 hidden test package is committed and before any
run. v1-v79 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/temporal.py` `parse_date`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:return datetime.fromisoformat(text.replace("Z", "+00:00")).date()`.
- Hidden tests copied into `tests/test_cava_v80_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to one repair round.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### temporal.py `parse_date` returns the date in the supplied offset for offset/Z datetime strings instead of converting to the host-local calendar date

Repair `temporal.parse_date` in `src/atomzero/temporal.py`.

Current defect: `parse_date` returns
`datetime.fromisoformat(text.replace("Z", "+00:00")).date()` without
converting aware datetimes with `astimezone()`, so offset/Z/fractional
timestamps resolve to the written offset's calendar date instead of the
host-local calendar date.

Required behavior:

- In the ISO string branch, normalize trailing `Z`/`z` to `+00:00`, parse
  with `datetime.fromisoformat`, convert aware values with `astimezone()`,
  and return the host-local calendar date.
- Date-only strings, naive datetime strings, and invalid-value `ValueError`
  behavior stay unchanged.
- Replace only the
  `return datetime.fromisoformat(text.replace("Z", "+00:00")).date()`
  statement in `parse_date`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
