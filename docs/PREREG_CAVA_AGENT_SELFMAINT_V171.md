# Pre-registration: Cava Agent self-maintenance gate v171

Frozen 2026-12-19, before the v171 hidden test package is committed and
before any run. v1-v170 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/proactive.py:next_tick:find:if ack and decision["due"]:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Acknowledging a message shown with a transient config loses its reason

`next_tick` in `src/atomzero/proactive.py` can be called with a transient
`config` that is not persisted in the session. When it returns a due message
(without `ack=True`) and the caller later acknowledges that message through
`ack(session, proactive_id)`, ack rebuilds the candidate from the persisted
state, gets an empty reason, records `last_reason = ""` and does not suppress
a duplicate tick of the same check-in.

Remember the shown reason by `proactive_id` when a due message is produced,
and let `_reason_for_ack` fall back to that remembered reason when the rebuilt
candidate has none, while an unknown message still yields an empty reason.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
