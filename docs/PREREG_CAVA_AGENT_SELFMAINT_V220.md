# Pre-registration: Cava Agent self-maintenance gate v220

Frozen 2026-12-20, before the v220 hidden test package is committed and
before any run. v1-v219 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `c6d63c3f` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/scoreboard.py:_stamp` (complete top-level
  function, lines 150-156).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_scoreboard_stamp_timestamp_validation_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### scoreboard._stamp accepts/coerces invalid and falsy timestamps

`_stamp` treats falsy non-timestamps as missing and stringifies invalid truthy
values, letting `record_run` append entries rejected by `verify_runs`.

`_stamp` must accept only `None`, `datetime` (naive treated as UTC), and valid
ISO-8601 strings, raising `ValueError` for all other values/falsy
non-timestamps/invalid ISO strings without appending to `runs`, while
preserving valid timestamp formatting and existing record validation.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
