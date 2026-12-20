# Pre-registration: Cava Agent self-maintenance gate v225

Frozen 2026-12-21, before the v225 hidden test package is committed and
before any run. v1-v224 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `c3338d64` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/agent_bridge.py:build_task_packet`
  (complete top-level function, lines 78-127).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_agent_bridge_action_field_types_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### agent_bridge.build_task_packet coerces non-string action fields

`build_task_packet` applies `str()` to action fields, accepting non-string
values and emitting corrupted handoff packets.

`build_task_packet` must require `action_id`, `kind`, `title`, `detail`, and
`acceptance` to be strings (allowing omitted/`None` optional `title`/`detail`
defaults) and reject non-string values with `ValueError`, while preserving
trimming, defaults, `requires_human`, path/check validation, and custom
constraints.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
