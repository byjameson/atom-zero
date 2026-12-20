# Pre-registration: Cava Agent self-maintenance gate v206

Frozen 2026-12-20, before the v206 hidden test package is committed and
before any run. v1-v205 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `021e8af5` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:dedupe_hits:lines:386:403` (complete statement
  block; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_dedupe_stopword_limit_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.dedupe_hits keeps identical stopword-only chunks and ignores limit <= 0

`dedupe_hits` uses `_query_terms(chunk)` for duplicate checks; stopword-only
chunks have an empty word set so duplicate checks are skipped and identical
copies all return. `limit` is checked only after appending a hit, so
`limit=0`/negative still returns one hit instead of `[]`.

Suppress identical chunks after whitespace/case normalization even when
they contain only stopwords, keep distinct chunks, and return `[]` for
`limit <= 0`, preserving near-duplicate suppression, ordering,
positive/None-limit behavior, and empty input.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
