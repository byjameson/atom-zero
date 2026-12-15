# Pre-registration: Cava Agent self-maintenance gate v28

Frozen 2026-12-15, before the v28 hidden tests are authored and before any v28
run. v1-v27 tasks are not reused. This is a focused **real-issue** gate on a
long method (`WeeklyReportArchive.compare`) using two **region edits**
(`stmt:1` and `stmt:2`) with the 14B teacher, `MAX_NEW=2048`, nested-fence
extraction, retry handling, a task contract, no-op guard,
`--guard-attr copy`, and purity tests for nested dicts and lists.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, AST/shape guards, `--preserve`, `--contract`,
  `--guard-attr copy`, fixed explicit-target selection and region imports.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `task_counts=True`,
  `delta=True`, `sha256=True` in the old `compare` method source.
- Hidden tests copied into `tests/test_cava_v28_<task>.py` before the run and
  read-only. The hidden suite includes purity tests for mutation of nested
  dict and list fields on both returned sides.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh pinggy tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V28-T1 WeeklyReportArchive.compare aliases nested task_counts

Repair the first two statements (`left = self.get(left_id)` and
`right = self.get(right_id)`) of `WeeklyReportArchive.compare(...)` in
`src/atomzero/weekly_reports.py` using two region edits.

Current defect: `get()` returns a top-level copy of an archive entry, but the
nested `task_counts` dict (and other nested values) remains the same object as
the archive's in-memory entry. `compare()` stores those shallow copies as
`left`/`right`; mutating `comparison["left"]["task_counts"]["open"]` or
`comparison["right"]["task_counts"]` changes the archive.

Required behavior:

- Both returned sides are independent snapshots: mutating nested dicts or
  lists in `comparison["left"]`/`comparison["right"]` must not change
  `archive.reports` entries.
- A stored non-mapping `task_counts` value is preserved and must not raise
  `AttributeError`/`TypeError`.
- Existing metrics, deltas, hash comparison, metadata keys and output shape
  remain unchanged.
- `compare()` must not mutate the archive or index file.
- Replace only the two `self.get(...)` assignment statements; keep the method
  signature and return shape. Do not change other methods.

The V28-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `task_counts`, `delta` and `sha256`
(all verified present in the old method). `--guard-attr copy` rejects
unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: with two recorded reports, `comparison =
  archive.compare(left_id, right_id)`; setting
  `comparison["left"]["task_counts"]["open"] = 99` and
  `comparison["right"]["task_counts"]["open"] = 99` must leave both archive
  entries' nested counts unchanged.
- Deep-copy both `self.get(...)` results before storing them as `left`/`right`
  (for example via JSON round-trip in this module). Do not call
  `.copy()`/attribute methods on unchecked non-mapping values; preserve
  non-mapping nested values unchanged.
- Only replace the two assignment statements; do not alter metrics, deltas,
  hashes, metadata or other methods. Do not mutate the archive.
- Returning the current statements unchanged does not fix the failing
  assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
