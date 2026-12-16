# Pre-registration: Cava Agent self-maintenance gate v112

Frozen 2026-12-16, before the v112 hidden test package is committed and
before any run. v1-v111 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/relations.py:extract_relations:find:limit = max(1, min(int(limit), 500))`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### extract_relations clamps limit below relation_path's 5000 request

`extract_relations` in `src/atomzero/relations.py` clamps its `limit`
argument to at most 500. However, `relation_path` calls
`extract_relations(docs, limit=5000)` before building its BFS adjacency, so
when the index contains more than 500 explicit relation triples only the first
500 sorted rows are returned and edges sorted after them are silently
unavailable. A valid shortest path can therefore be reported as missing, or
the source/target entity can appear absent even though the relation text is
indexed.

Replace the selected limit-clamp assignment (base line 94, selector needle
`limit = max(1, min(int(limit), 500))`) so the upper bound is 5000. Keep the
minimum of 1, the invalid-value fallback of 100, the default limit of 100,
relation/entity/source filtering, deduplication, sorting, the returned
`limit` and `count` fields, provenance fields, and `weights_changed=False`
unchanged. The selected region is only the limit assignment.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
