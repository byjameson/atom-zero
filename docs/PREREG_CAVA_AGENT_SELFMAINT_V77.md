# Pre-registration: Cava Agent self-maintenance gate v77

Frozen 2026-12-16, before the v77 hidden test package is committed and before any
run. v1-v74 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/freshness.py` `_resolve_now`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:return datetime.fromisoformat(candidate).date()`.
- Hidden tests copied into `tests/test_cava_v77_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### freshness.py `_resolve_now` returns the date in the supplied offset for offset/Z ISO now strings instead of converting to the host-local calendar date with astimezone()

Repair `freshness._resolve_now` in `src/atomzero/freshness.py`.

Current defect: freshness.py `_resolve_now` returns the date in the supplied offset for offset/Z ISO now strings instead of converting to the host-local calendar date with astimezone().

Required behavior:

- In the ISO string branch, convert the parsed datetime with astimezone() before taking .date() so offset/Z/fractional strings resolve to the host-local calendar date.
- Date-only, naive datetime strings and invalid-string ValueError behavior stay unchanged.
- Replace only the return datetime.fromisoformat(candidate).date() line in _resolve_now.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
