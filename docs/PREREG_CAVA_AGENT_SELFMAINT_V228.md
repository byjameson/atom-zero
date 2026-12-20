# Pre-registration: Cava Agent self-maintenance gate v228

Frozen 2026-12-21, before the v228 hidden test package is committed and
before any run. v1-v227 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `2c76d1f2` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/escalation.py:_event_fields:lines:356:358` (version check
  statement).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_escalation_event_version_integer_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### escalation._event_fields accepts float version 1.0

`_event_fields` lets float `1.0` pass the version check (`1.0 == 1`), so
growth summaries, recording, and CLI accept non-integer version events.

`_event_fields` must require `version` to be a non-bool integer equal to
`VERSION`, raising `ValueError` for float `1.0` as well as booleans/other
versions, while preserving valid integer events, summaries, recording, and
CLI behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
