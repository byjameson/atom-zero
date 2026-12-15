# Pre-registration: Cava Agent self-maintenance gate v34

Frozen 2026-12-15, before the v34 hidden tests are authored and before any v34
run. v1-v33 tasks are not reused. This is a **two-region** real-issue gate on
`weekly_reports.WeeklyReportArchive.record` and
`weekly_reports.WeeklyReportArchive.get` (both return a shallow `dict(entry)`
that shares the nested `task_counts` dict), using the 14B teacher,
`MAX_NEW=2048`, language-tagged nested-fence parsing, the hardened
last-two-fences block parser, incremental checkpoints, 600 s budget, preserve
pre-checks, `--guard-attr copy`, a full-field contract and nested-dict purity
tests. Both regions must be repaired for the suite to pass.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  two `--replace-region` targets, `find:` selectors, shape/preserve guards,
  `--preserve`, `--contract`, `--guard-attr copy`, incremental trace
  checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `task_counts` and
  `self.reports` in `record`; `report_id` in `get` (verified).
- Hidden tests copied into `tests/test_cava_v34_t1.py` before the run and
  read-only. The suite mutates the returned `task_counts` from both `record()`
  and `get()` and checks the in-memory archive entry after each call.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per
  region, at most one targeted repair round per region. No human repair after
  a task starts.

## Task

### V34-T1 WeeklyReportArchive returns share nested task_counts

Two regions in `src/atomzero/weekly_reports.py`:

1. `WeeklyReportArchive.record` — `find:return dict(entry)`
   The returned dict shares its `task_counts` dict with the entry inserted into
   `self.reports`; a caller mutation changes the archive state and would be
   persisted by the next `_save`.
2. `WeeklyReportArchive.get` — `find:return dict(entry)`
   The returned dict shares nested values with the entry in `self.reports`.

Required behavior:

- `record()` returns an entry whose nested `task_counts` is independent of the
  stored entry; all fields (`id`, `title`, `path`, `name`, `generated`,
  `exported_at`, `period_days`, `tag`, `task_counts`, `pending_gap_count`,
  `recent_source_count`, `entities`, `connections`, `size_bytes`, `sha256`)
  keep their values.
- `get()` returns an independent copy; the not-found error is unchanged.
- Reads never mutate the archive; `self.reports` keeps its stored
  `task_counts` after callers mutate returned values.
- `_save`/`_load` behavior and the index format stay unchanged.
- Replace only the two `return dict(entry)` statements; keep method
  signatures. Do not change other methods.

The V34-T1 change is two statement-region fixes, so the branch-coverage guard
is not applied; `--preserve` is applied for `task_counts`/`self.reports`
(record) and `report_id` (get). `--guard-attr copy` rejects unguarded
`.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: `created = archive.record(path, review)`; then
  `created["task_counts"]["open"] = 99` must not change
  `archive.reports[...]["task_counts"]`; `entry = archive.get(id)`; then
  `entry["task_counts"]["open"] = 99` must not change
  `archive.reports[...]["task_counts"]`.
- Deep-copy the returned entry (for example via JSON round-trip in this
  module). Do not narrow fields, do not drop the not-found error, do not
  change `_save`/`_load`.
- Replace only the two `return dict(entry)` statements. Do not mutate
  `self.reports` while reading. Returning the current statements unchanged
  does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
