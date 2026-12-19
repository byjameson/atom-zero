# Pre-registration: Cava Agent self-maintenance gate v170

Frozen 2026-12-19, before the v170 hidden test package is committed and
before any run. v1-v169 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/relations.py:relation_path:find:relations = data.get("relations", [])`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A whole relation type can be dropped by the global relation cap

`relation_path` in `src/atomzero/relations.py` builds its graph from one
unfiltered `extract_relations(docs, limit=5000)` call. The result is sorted by
relation name and then sliced to `limit`, so when more than 5000 relations of
alphabetically earlier types exist (for example `born_in`), every
`capital_of` edge is cut off and `relation_path` reports the source entity as
not found even though the explicit relation exists.

Extract each relation type separately (or otherwise keep every type) so one
crowded type cannot remove the others, while the graph search itself is
unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
