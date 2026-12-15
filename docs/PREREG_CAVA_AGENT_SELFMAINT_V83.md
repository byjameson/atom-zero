# Pre-registration: Cava Agent self-maintenance gate v83

Frozen 2026-12-16, before the v83 hidden test package is committed and before any
run. v1-v82 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/aisc_spec.py`
`_default_generated_on`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/aisc_spec.py:_default_generated_on:find:return date.fromisoformat(candidate).isoformat()`.
- Hidden tests copied into `tests/test_cava_v83_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to one repair round.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### aisc_spec.py `_default_generated_on` resolves offset/Z `created` timestamps to the local calendar date

`_default_generated_on` in `src/atomzero/aisc_spec.py` slices `created[:10]`
from the evidence profile, so offset, trailing-Z and fractional timestamps are
interpreted in their written offset instead of the host-local calendar date.

Required behavior:

- In `_default_generated_on`, parse the profile `created` string as a full ISO
  datetime after normalizing trailing Z/z to `+00:00`, accept offsets and
  fractional seconds, convert aware values with `astimezone()`, and return the
  host-local calendar date as `YYYY-MM-DD`.
- Keep date-only strings, naive datetime strings, and invalid/missing
  `created` fallback to `calibration_date` unchanged.
- Replace only the `return date.fromisoformat(candidate).isoformat()`
  statement.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
