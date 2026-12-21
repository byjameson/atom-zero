# Pre-registration: Cava Agent self-maintenance gate v268

Frozen 2026-12-22, before the v268 hidden test package is committed and before
any run. v1-v267 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dee28784`.
- Selector: `--replace-region src/atomzero/cava_agent.py:CavaAgent.respond:lines:101:101`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_cava_cancel_permit_memory_query_precedence_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### CavaAgent.respond lets memory_answer intercept cancel/permit turns

Cancel/permit turns that did not transition fall through to memory_answer and return memory state instead of delegating.

`CavaAgent.respond` must skip memory_answer when the turn was already observed as cancel/permit, delegating to session/context while preserving active transitions, memory queries and plain turns.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
