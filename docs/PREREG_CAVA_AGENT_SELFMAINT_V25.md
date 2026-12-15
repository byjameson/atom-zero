# Pre-registration: Cava Agent self-maintenance gate v25

Frozen 2026-12-15, before the v25 hidden tests are authored and before any v25
run. v1-v24 tasks are not reused. This is a focused **real-issue** gate on a
long function (`doc_memory.rerank_hits`) using a **region edit** (`stmt:2`)
with the 14B teacher, `MAX_NEW=2048`, retry handling, the explicit-target and
region-import fixes, a task-specific contract covering safe copy/fallback
rules, the `--guard-attr copy` guard, and a purity/isolation test.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=2048`, `--replace-region`, AST/shape guards, `--preserve`,
  `--contract`, `--guard-attr copy`, fixed explicit-target selection and
  region import visibility.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check (performed before freezing the runner): every
  `--preserve` token is verified against the old target function source.
- Hidden tests copied into `tests/test_cava_v25_<task>.py` before the run and
  read-only. The hidden suite includes a purity/isolation test that mutates a
  returned hit and checks the caller's input list is unchanged.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V25-T1 rerank_hits returns aliased input dicts when the query has no terms

Repair the `if not terms or not hits: return hits[:k]` statement (top-level
statement 2) of `rerank_hits(...)` in `src/atomzero/doc_memory.py` using a
region edit.

Current defect: when the query yields no content terms (for example
`"the of"`), the early return returns `hits[:k]` directly. The returned
dictionaries are the caller's input dictionaries, so mutating a result item
also mutates the caller's `hits` list.

Required behavior:

- With a query that has no content terms, the function returns independent
  dict copies (up to `k`) preserving the original hit fields and order.
- Mutating `result[0]["title"]` or another field must not change the caller's
  `hits[0]`.
- Empty `hits`, `k=0`, and the normal scored/reranked path keep their current
  behavior and return values.
- Do not mutate the input `hits` list or its dicts in any path.
- Replace only the selected `if` statement region; keep the function
  signature and return shape. Do not change other functions.

The V25-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `rerank_score`, `embedding_score` and
`scored` (all verified present in the old function). `--guard-attr copy`
rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: for `hits` with a title, calling
  `rerank_hits("the of", hits, k=1)` and then mutating the returned item's
  title must leave `hits[0]["title"]` unchanged.
- Return copies of the candidate dicts (for example `[dict(hit) for hit in
  hits[:k]]`). Do not copy a value with an unguarded `.copy()`/attribute call;
  if a copied value could be a non-mapping, preserve it or guard with
  `isinstance(..., dict)` instead of calling `.copy()` on unchecked values.
- Preserve non-mapping values unchanged; do not fallback to dropping fields.
- Only replace the selected `if` statement; do not alter scoring, sorting,
  `k` handling or other functions. Do not mutate `hits`.
- Returning the current statement unchanged does not fix the failing
  assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
