# Pre-registration: Cava Agent self-maintenance gate v151

Frozen 2026-12-18, before the v151 hidden test package is committed and
before any run. v1-v150 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/knowledge_graph.py:entity_sources:find:graph = build_graph(docs, limit_chunks=1000, max_entities=200)`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### entity_sources builds connections from a different chunk window

`entity_sources` in `src/atomzero/knowledge_graph.py` scans up to 5000 chunks
for matching sources but builds its co-occurrence graph from only the first
1000 (`build_graph(docs, limit_chunks=1000, max_entities=200)`). An entity
whose only chunk appears after chunk 1000 is reported with sources and a
non-zero `matched_chunks` but zero `connections`, even though the same graph
over 5000 chunks contains its edges.

Replace the selected graph statement so the connections use the same chunk
window as the source scan. The graph parameters (`min_edge`, `max_entities`)
and the rest of the result must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
