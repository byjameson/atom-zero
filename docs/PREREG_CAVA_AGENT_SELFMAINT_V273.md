# Pre-registration: Cava Agent self-maintenance gate v273

Frozen 2026-12-22, before the v273 hidden test package is committed and before
any run. v1-v270 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `87f1f013`.
- Selector: `--replace-region src/atomzero/agent_runtime.py:AgentSession._chat:lines:2086:2097`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_agent_runtime_tag_audit_unicode_digits_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### AgentSession tag-audit accepts Unicode isdigit-only tokens then crashes

`.isdigit()` accepts superscript/circled digits that `int()` rejects, leaking ValueError.

The tag-audit parser in AgentSession.chat must use decimal-digit validation, returning existing error replies for isdigit-only characters while preserving valid tag audit and other routes.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
