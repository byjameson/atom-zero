# Pre-registration: Cava Agent self-maintenance gate v230

Frozen 2026-12-21, before the v230 hidden test package is committed and
before any run. v1-v229 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `bf8d1014` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/identity_router.py:_turns` (complete 11-line
  top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_identity_router_single_message_dict_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### identity_router._turns iterates a single message dict over its keys

`_turns` iterates a single message mapping by its keys instead of wrapping it
as one message, so `route_identity`/`identity_answer` fail to handle
single-dict user messages.

`_turns` and `route_identity` must accept a single message mapping as a
one-item message list (extracting user content), while preserving string/list
inputs, assistant-turn filtering, follow-up context, and identity answers.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
