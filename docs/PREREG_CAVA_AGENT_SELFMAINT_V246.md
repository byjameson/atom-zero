# Pre-registration: Cava Agent self-maintenance gate v246

Frozen 2026-12-21, before the v246 hidden test package is committed and
before any run. v1-v245 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `380c1887` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/hf_chat.py:main:lines:74:81` (append user -> reply -> append
  assistant -> trim block).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_hf_chat_history_cap_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### hf_chat REPL sends 13-message history before trimming

`main` trims history only after the reply, so on turn 7 it sends a 13-message
list (including oldest question) to the backend.

`hf_chat.main` must trim interactive history so every `backend.chat` call
receives at most 12 messages, preserving the latest user turn and alternating
roles, while keeping prompt mode, short conversations, exit and EOF behavior
unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
