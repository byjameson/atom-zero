# Pre-registration: Cava Agent self-maintenance gate v219

Frozen 2026-12-20, before the v219 hidden test package is committed and
before any run. v1-v218 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ee2a0a14` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/research_queue.py:_clean_pages` (complete
  8-line top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_research_queue_clean_pages_integer_type_t1.py` before
  the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### research_queue._clean_pages accepts non-integer page counts

`_clean_pages` calls `int(pages)`, accepting bools, floats, and numeric
strings and storing them as the queue item's `max_pages` instead of rejecting
non-integer page counts.

`_clean_pages` must accept only actual `int` values in `1..5` and reject
bools, floats, numeric strings, `None`/others with `ResearchQueueError`
without writing a queue item, while preserving valid integer pages and range
errors.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
