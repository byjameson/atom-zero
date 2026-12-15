# Pre-registration: Cava Agent self-maintenance gate v27

Frozen 2026-12-15, before the v27 hidden tests are authored and before any v27
run. v1-v26 tasks are not reused. This is a focused **real-issue** gate on a
long method (`CitationGate.filter`) using a **region edit** (`stmt:8`) with
the 14B teacher, `MAX_NEW=2048`, retry handling, fixed explicit-target
selection and region imports, a task contract, no-op guard,
`--guard-attr copy`, and purity tests covering both nested dicts and lists.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, AST/shape guards, `--preserve`, `--contract`,
  `--guard-attr copy`, and `MODEL_ATTEMPTS=3` with bounded backoff.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `accepted`,
  `probabilities`, `citation_probability` all exist in the old `filter`
  method source.
- Hidden tests copied into `tests/test_cava_v27_<task>.py` before the run and
  read-only. The hidden suite includes purity tests for nested dict and nested
  list mutation isolation.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V27-T1 CitationGate.filter aliases nested hit dicts and lists

Repair the accepted-hit loop (top-level statement 8) of
`CitationGate.filter(...)` in `src/atomzero/citation_gate.py` using a region
edit.

Current defect: `item = dict(hit)` copies only the top level. Nested dicts
(for example `meta`) and lists (for example `tags`) remain aliased to the
caller's hit. Mutating `accepted[0]["meta"]` or `accepted[0]["tags"]` after
filtering mutates the caller's hit.

Required behavior:

- Returned accepted hits are independent snapshots: mutating nested dicts or
  lists on an accepted hit must not change the caller's input hit.
- All existing gate behavior stays unchanged: identity/threshold decisions,
  shadow/off/no-rerank behavior, accepted/dropped counts, probabilities,
  metadata fields and `citation_probability`/`citation_threshold` annotations.
- Non-mapping nested values are preserved unchanged rather than dropped or
  mutated.
- `filter` must not mutate the caller's `hits` list or hit dicts.
- Replace only the selected accepted-hit loop region; keep the method
  signature and return shape. Do not change other methods.

The V27-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `accepted`, `probabilities` and
`citation_probability` (all verified present in the old method source).
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: for a hit with `meta == {"k": 1}` and
  `tags == ["a"]` and `rerank_score == 0.9`, `accepted, _ =
  gate.filter([hit])`; setting `accepted[0]["meta"]["k"] = 99` and appending
  to `accepted[0]["tags"]` must leave `hit["meta"] == {"k": 1}` and
  `hit["tags"] == ["a"]`.
- Deep-copy each accepted hit into a new snapshot (for example via JSON
  round-trip in this module) before adding citation annotations. Do not call
  `.copy()`/attribute methods on unchecked non-mapping values; preserve
  non-mapping nested values unchanged.
- Only replace the selected accepted-hit loop; do not alter threshold/probability
  logic, metadata keys, or other methods. Do not mutate `hits`.
- Returning the current loop unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
