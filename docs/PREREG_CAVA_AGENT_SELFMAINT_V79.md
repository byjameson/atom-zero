# Pre-registration: Cava Agent self-maintenance gate v79

Frozen 2026-12-16, before the v79 hidden test package is committed and before any
run. v1-v78 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/briefing.py` `_today_from_now`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:return date.fromisoformat(text[:10]).isoformat()`.
- Hidden tests copied into `tests/test_cava_v79_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to one repair round.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### briefing.py `_today_from_now` returns the date in the supplied offset for offset/Z ISO now strings instead of converting to the host-local calendar date

Repair `briefing._today_from_now` in `src/atomzero/briefing.py`.

Current defect: the ISO string branch slices the first 10 characters
(`date.fromisoformat(text[:10]).isoformat()`), so offset/Z/fractional
timestamps resolve to the written offset's calendar date instead of the
host-local calendar date.

Required behavior:

- In the ISO string branch, parse full ISO datetime strings with
  `datetime.fromisoformat` after normalizing trailing `Z`/`z` to `+00:00`,
  convert aware values with `astimezone()`, and return the host-local calendar
  date as `YYYY-MM-DD`.
- Date-only strings, naive datetime strings, and the invalid-string fallback
  to `date.today()` stay unchanged.
- Replace only the `return date.fromisoformat(text[:10]).isoformat()`
  statement in `_today_from_now`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
