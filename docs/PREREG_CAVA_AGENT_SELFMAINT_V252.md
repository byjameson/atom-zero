# Pre-registration: Cava Agent self-maintenance gate v252

Frozen 2026-12-21, before the v252 hidden test package is committed and
before any run. v1-v249 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e2a765dd` (product HEAD before this
  package).
- Selector: `--replace-region src/atomzero/hungry.py:run_hungry:lines:173:177`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_hungry_run_hungry_string_topics_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### hungry.run_hungry iterates string topics character by character

`run_hungry` iterates `topics or []` directly, so a string `topics` argument
is split into characters.

`run_hungry` must treat a single string `topics` argument as one topic rather
than iterating its characters, while preserving list/tuple topic handling,
deduplication, dry-run/budget behavior and empty-topic handling.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
