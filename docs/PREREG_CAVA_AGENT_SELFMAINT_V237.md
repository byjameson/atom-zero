# Pre-registration: Cava Agent self-maintenance gate v237

Frozen 2026-12-21, before the v237 hidden test package is committed and
before any run. v1-v236 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `bf70df25` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/hf_backend.py:normalize_messages:lines:42:43` (`out` init and
  `for item in messages or []` loop header).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_normalize_messages_top_level_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### hf_backend.normalize_messages iterates top-level single messages

`normalize_messages` iterates a top-level string/dict/pair by characters,
keys or tuple elements instead of wrapping it as one message, and misses
content-parts lists in a top-level dict.

`normalize_messages` must treat a top-level string, message dict or
`(role, content)` pair as one message instead of iterating its characters,
keys or tuple elements, while preserving list-based normalization and empty
input handling.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
