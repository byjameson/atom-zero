# Pre-registration: Cava Agent self-maintenance gate v24

Frozen 2026-12-15, before the v24 hidden tests are authored and before any v24
run. v1-v23 tasks are not reused. This is a focused **real-issue** gate on a
long method (`WeeklyReportArchive.list`) using a **region edit** (`stmt:7`)
with the 14B teacher, `MAX_NEW=2048`, retry handling, the explicit-target and
region-import fixes, the task-specific contract, no-op guard, the new
`--guard-attr` unguarded-attribute-call guard, and a purity/isolation test.

## Protocol

- Agent: `research/cava_function_agent.py` with the task graph prompt layer,
  `MAX_NEW=2048`, `--replace-region`, AST/shape guards, `--preserve`,
  `--contract`, `--guard-attr copy`, fixed explicit-target selection and
  region import visibility.
- Base: a detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Hidden tests copied into `tests/test_cava_v24_<task>.py` before the run and
  read-only. The hidden suite includes a purity/isolation test that mutates a
  returned list item's nested `task_counts` mapping and checks the archive's
  in-memory entry is unchanged, plus a non-mapping fallback test.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, a **fresh** pinggy tunnel started immediately before this
  run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and 15 minutes per task. One plan call, one edit per target,
  at most two targeted repair rounds. No human repair after a task starts.

## Task

### V24-T1 weekly report list returns shallow-copied nested task_counts

Repair the `with self._lock:` block (top-level statement 7) of
`WeeklyReportArchive.list(...)` in `src/atomzero/weekly_reports.py` using a
region edit.

Current defect: `item = dict(entry)` copies only the top level. A returned
list item's nested `task_counts` dict still aliases the archive's in-memory
entry, so mutating `items[0]["task_counts"]["open"]` changes
`archive.reports[0]["task_counts"]["open"]`.

Required behavior:

- Returned items must not alias nested mappings/lists in archive entries:
  mutating `items[0]["task_counts"]["open"]` after `list()` must leave
  `archive.reports[0]["task_counts"]["open"]` unchanged.
- A stored entry with a non-mapping `task_counts` value (for example
  `"not-a-mapping"`) must still be returned unchanged and must not raise
  `AttributeError`/`TypeError`.
- Existing filtering, limit, order (`newest`/`oldest`/`largest`), tag,
  `exists` flag, metadata keys and return shape remain unchanged.
- `list()` must not mutate the archive contents or index file.
- Replace only the selected `with self._lock:` region block; keep the method
  signature and return shape. Do not change other methods.

The V24-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `task_counts`, `exists` and
`exported_at`. `--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: after `items = archive.list()` for a recorded
  review with `task_counts == {"open": 1}`, setting
  `items[0]["task_counts"]["open"] = 99` must leave
  `archive.reports[0]["task_counts"]["open"] == 1`.
- Deep-copy entries (or deep-copy their nested values) so returned items are
  independent snapshots. Any copy of a mapping value must be guarded with
  `isinstance(..., dict)` when the stored value may be a non-mapping; never
  call `.copy()` on an unchecked value. Preserve non-mapping values unchanged.
- Only replace the selected `with self._lock:` block; do not alter filters,
  sorting, limit, exists checks, methods or index files.
- Do not mutate the archive. Returning the current block unchanged does not
  fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
