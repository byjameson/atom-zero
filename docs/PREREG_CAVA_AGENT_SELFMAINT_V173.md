# Pre-registration: Cava Agent self-maintenance gate v173

Frozen 2026-12-19, before the v173 hidden test package is committed and
before any run. v1-v172 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/relations.py:extract_relations:find:for item in docs.chunks(5000):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A source beyond the global chunk scan window is reported as not found

`extract_relations` in `src/atomzero/relations.py` scans only
`docs.chunks(5000)`, which `DocMemory.chunks` caps at the first 5000 indexed
chunks. When a `source` filter is requested and the source's chunks lie past
that window, `matched_source` stays false and the function raises
`SourceNotFound`, although the source exists and `DocMemory.source_evidence`
can return its chunks.

When a source is requested and the document store exposes `source_evidence`,
scan that source's evidence chunks; otherwise fall back to the existing
`docs.chunks(5000)` scan. An unknown source must still raise `SourceNotFound`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
