# Pre-registration: Cava Agent self-maintenance gate v215

Frozen 2026-12-20, before the v215 hidden test package is committed and
before any run. v1-v214 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `0d6f6c08` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/feedback.py:FeedbackStore.add:lines:92:95` (the four-line
  `try: rating = int(rating) except ...` block).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_feedback_rating_integer_validation_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### FeedbackStore.add accepts non-integer ratings via int coercion

`FeedbackStore.add` calls `int(rating)`, so booleans, floats, and numeric
strings are silently accepted and coerced instead of rejected as non-integer.

`FeedbackStore.add` must reject non-integer ratings (bool, float, numeric
string, etc.) with `FeedbackError` without creating an item, while preserving
valid `-1/0/1` ratings, duplicate detection, and approval rules.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
