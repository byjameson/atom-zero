# Research branches (2026-12-15)

These are development branches after the v8-v11 real-issue gates. They are not
agent-capability claims and have not been run against a new pre-registered
gate yet.

## Branch A - task graph prompt layer

- File: `research/task_graph.py`
- Builds a deterministic graph linking issue requirements, test assertions and
  top-level code regions (lexical overlap, no model call).
- `research/cava_function_agent.py` now renders the graph in `<graph>` inside
  the rewrite prompt for both edits and repairs.
- Tests: `tests/test_task_graph.py` (5 passed).

## Branch B - region-based long-method edits

- `--replace-region path:Function|Class.method:selector` with selectors
  `last_return`, `stmt:N`, `return:N`, `if:N`.
- The model returns only replacement statements; the harness indents and
  replaces the AST-selected region, parses the file, applies the shape guard
  and contract checks.
- Full-function/class blocks are rejected for region edits.
- Tests: `tests/test_region_edit.py` (4 passed).

## Branch C - verifier-guided patch search and repair memory

- File: `research/verified_search.py`
- `search_patches(task, model_fn, apply_fn, test_fn, attempts=4)` tries
  candidates until the verifier accepts one and records every attempt.
- `RepairMemory` stores compact, redacted repair summaries as JSONL and ranks
  similar past repairs.
- Deterministic fake-function tests only; no real model call yet.
- Tests: `tests/test_verified_search.py` (12 passed).

## Status

Combined targeted tests for the branches and the product regressions:
**30 passed** (task graph, region edit, verified search, real-issue
regressions). The branches are ready to be wired into the next pre-registered
gate on a new real Atom Zero issue.
