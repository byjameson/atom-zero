# Pre-registration: Cava Agent self-maintenance gate v39

Frozen 2026-12-15, before the v39 hidden tests are authored and before any v39
run. v1-v38 tasks are not reused. This is a **single-region** real-issue gate on
`weekly_reports.WeeklyReportArchive.keep_preview`: the returned entries are
shallow `dict(item)` copies whose nested `task_counts` still belong to the
archive. The 14B teacher works with `MAX_NEW=2048`, the hardened parser, strict
region semantics, the new bounded extra repair round (when a repair applies but
tests fail), checkpoints, 600 s budget, preserve checks, `--guard-attr copy`
and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, shape/preserve guards,
  `--preserve`, `--contract`, `--guard-attr copy`, incremental trace
  checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `removed` and `_keep_split`
  in the old `keep_preview` method source (verified).
- Hidden tests copied into `tests/test_cava_v39_t1.py` before the run and
  read-only. The suite mutates the preview's `task_counts` and checks
  `archive.reports`, plus shape and no-removal checks.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, up
  to two repair rounds under the new bounded budget. No human repair after a
  task starts.

## Task

### V39-T1 keep_preview returns share nested task_counts

Repair the `return` statement inside `WeeklyReportArchive.keep_preview` in
`src/atomzero/weekly_reports.py`
(`find:return [dict(item) for item in removed]`).

Current defect: the entries are shallow copies of the archive's removed
entries; mutating a preview's `task_counts` changes `self.reports` (and the
next `_save` would persist it).

Required behavior:

- `keep_preview(limit)` returns independent entries; nested `task_counts` is a
  copy.
- Every field (`id`, `title`, `path`, `name`, `generated`, `exported_at`,
  `period_days`, `tag`, `task_counts`, `pending_gap_count`,
  `recent_source_count`, `entities`, `connections`, `size_bytes`, `sha256`)
  keeps its value.
- The preview still reports the entries `keep(limit)` would remove, newest
  first; it does not remove anything.
- Replace only the `return` statement; keep the method signature. Do not
  change `_keep_split`, `keep` or other methods.

The V39-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `removed` and `_keep_split`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `preview = archive.keep_preview(1)`; then
  `preview[0]["task_counts"]["open"] = 99` must not change the matching entry
  in `archive.reports`.
- Deep-copy the returned entries (for example via JSON round-trip in this
  module). Do not narrow fields and do not remove entries.
- Replace only the `return` statement; do not change `_keep_split`/`keep`.
  Returning the current statement unchanged does not fix the failing
  assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
