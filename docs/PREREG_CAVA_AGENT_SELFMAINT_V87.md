# Pre-registration: Cava Agent self-maintenance gate v87

Frozen 2026-12-16, before the v87 hidden test package is committed and before
any run. v1-v86 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/proactive.py` `_parse_due_date`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the timestamp audit branch (`research/timestamp_finder.py`
and the prepared candidate notes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/proactive.py:_parse_due_date:find:return date.fromisoformat(text[:10])`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### proactive.py `_parse_due_date` due strings normalize offset/Z/z to local date

`_parse_due_date` in `src/atomzero/proactive.py` parses string due dates with
`date.fromisoformat(text[:10])` before falling back to the full datetime
parser. For ISO datetime strings carrying numeric offsets or trailing `Z`/`z`,
this returns the written wall-clock date prefix instead of the host-local
calendar date that `_parse_datetime` already computes.

Required behavior:
- In `_parse_due_date`, parse the stripped string through `_parse_datetime(text)`
  first (inside the existing try block) and return `parsed.date()` when it
  yields a datetime.
- Keep date-only/naive parsing, the existing `date.fromisoformat(text[:10])`
  fallback and the invalid-string `None` behavior unchanged.
- Replace only the `return date.fromisoformat(text[:10])` statement in
  `_parse_due_date`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Risks

- Hidden expectations derive local dates with `astimezone()` so they hold on
  any host timezone; implementations must keep date-only strings unchanged.
