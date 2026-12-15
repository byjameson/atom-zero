# Pre-registration: Cava Agent self-maintenance gate v26

Frozen 2026-12-15, before the v26 hidden tests are authored and before any v26
run. v1-v25 tasks are not reused. This is a focused **real-issue** gate on a
long method (`claims.link_evidence`) using a **region edit** (`stmt:5`) with
the 14B teacher, `MAX_NEW=2048`, retry handling, fixed explicit-target
selection and region imports, a task-specific contract, no-op guard,
`--guard-attr copy`, and a purity/isolation test.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, AST/shape guards, `--preserve`, `--contract`,
  `--guard-attr copy`, and `MODEL_ATTEMPTS=3` with bounded backoff.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `claim_id`, `support`,
  `status`, `evidence` all exist in the old `link_evidence` function source.
- Hidden tests copied into `tests/test_cava_v26_<task>.py` before the run and
  read-only. The hidden suite includes a purity/isolation test that mutates a
  returned item's nested lists and checks the caller's claim is unchanged.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V26-T1 link_evidence aliases nested claim lists

Repair the claim loop (top-level statement 5) of `link_evidence(...)` in
`src/atomzero/claims.py` using a region edit.

Current defect: `item = dict(claim)` copies only the top level. Nested fields
such as `terms`, `numbers`, `measures`, `dates`, `codes`, `entities` and
`topic_terms` remain the same list objects as the caller's claim. Mutating a
returned linked item's nested list therefore mutates the caller's claim.

Required behavior:

- The returned linked items are independent snapshots: mutating a returned
  item's nested lists must not change the caller's claim.
- Claim statuses, support scores, evidence snippets, claim IDs and all existing
  linking behavior remain unchanged.
- Non-mapping claims keep the existing `{"text": text}` fallback and must not
  raise.
- Empty `claims`/`hits` behavior is unchanged.
- Replace only the selected claim loop region; keep the function signature and
  return shape. Do not change other functions.

The V26-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `claim_id`, `support`, `status` and
`evidence` (all verified present in the old function). `--guard-attr copy`
rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: for a claim with `terms == ["alpha"]`, calling
  `link_evidence([claim], [], min_coverage=0.45)` and then appending to the
  returned item's `terms` must leave `claim["terms"] == ["alpha"]`.
- Deep-copy the claim mapping before adding `claim_id`, `text`, `support`,
  `status` and `evidence` (for example via JSON round-trip in this module), or
  copy every nested mutable field. Do not copy with an unguarded
  `.copy()`/attribute call; guard non-mapping values with
  `isinstance(..., dict)` or preserve them unchanged.
- Preserve non-mapping claims with the existing `{"text": text}` fallback.
- Only replace the selected claim loop; do not alter scoring, evidence
  selection, statuses, IDs, or other functions. Do not mutate the input
  claims.
- Returning the current loop unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
