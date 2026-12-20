# Pre-registration: Cava Agent self-maintenance gate v210

Frozen 2026-12-20, before the v210 hidden test package is committed and
before any run. v1-v209 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ffabdbe6` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/doc_memory.py:diverse_hits` (complete
  top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_diverse_hits_limit_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.diverse_hits returns one hit for limit <= 0

`diverse_hits` appends the first hit before checking `len(selected) >= limit`,
so `limit=0` and negative limits return one hit instead of `[]`.

`diverse_hits` must return `[]` when `limit <= 0` while preserving
positive-limit source diversity, duplicate-chunk suppression, `per_source`
caps, ordering, and empty-input behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
