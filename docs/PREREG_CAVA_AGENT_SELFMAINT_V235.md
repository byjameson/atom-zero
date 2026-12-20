# Pre-registration: Cava Agent self-maintenance gate v235

Frozen 2026-12-21, before the v235 hidden test package is committed and
before any run. v1-v234 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `88922fe2` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/chat_server.py:chat_prompt:lines:4012:4015` (marker-strip
  comment and single-pass for loop).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_chat_prompt_nested_markers_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_prompt single-pass marker removal can reconstruct nested markers

`chat_prompt` removes markers once per marker; nested markers reconstruct
after removal and bypass sanitization.

`chat_prompt` must strip all control markers (`<|user|>`, `<|assistant|>`,
`<|end|>`) from message content until none can be reconstructed, while
preserving normal prompt formatting, role tags, last-8-turn slicing and empty
fallback.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
