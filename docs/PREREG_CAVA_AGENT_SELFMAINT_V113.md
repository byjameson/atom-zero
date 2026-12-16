# Pre-registration: Cava Agent self-maintenance gate v113

Frozen 2026-12-16, before the v113 hidden test package is committed and
before any run. v1-v112 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/knowledge_graph.py:entity_sources:find:"matched_chunks": len(sources),`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### entity_sources reports the capped source count as matched_chunks

`entity_sources` in `src/atomzero/knowledge_graph.py` scans up to 5000
indexed chunks for a literal case-insensitive entity match, stopping after
`limit` matching chunks have been appended to `sources`. It then reports
`"matched_chunks": len(sources)`. When more than `limit` chunks match the
entity, `sources` is intentionally capped at `limit` but `matched_chunks`
also becomes `limit`, underreporting the total number of matches. For example,
with five matching chunks and `limit=2`, the result reports
`matched_chunks == 2` even though five chunks matched.

Replace the selected return statement (base lines 285-291, selector needle
`"matched_chunks": len(sources),`) with statements that count every matching
chunk in `docs.chunks(5000)` using the same literal case-insensitive match as
the source scan, and return the same dict shape with `matched_chunks` set to
that total while `sources` remains capped at `limit`. Keep `entity`,
`sources`, `connections[:20]` and the `method` string unchanged, and preserve
the existing validation, limit clamp, snippet selection and graph
construction.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
