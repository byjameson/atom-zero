# Pre-registration: Cava Agent self-maintenance gate v212

Frozen 2026-12-20, before the v212 hidden test package is committed and
before any run. v1-v211 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `4b4a282f` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/knowledge_gaps.py:_clean_query` (complete
  top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_knowledge_gaps_clean_query_type_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### knowledge_gaps._clean_query silently coerces non-string queries

`_clean_query` wraps any truthy non-string query in `str(...)` and stores it
instead of rejecting the invalid type.

`_clean_query` must reject non-string queries (null, ints, floats, bools,
lists, dicts, tuples) with `KnowledgeGapError` while preserving whitespace
normalization, length/NUL checks, valid strings, and dedupe/counting.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
