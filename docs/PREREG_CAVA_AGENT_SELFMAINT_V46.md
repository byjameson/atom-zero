# Pre-registration: Cava Agent self-maintenance gate v46

Frozen 2026-12-15, before the v46 hidden tests are authored and before any v46
run. v1-v45 tasks are not reused. This is a **single-region error-path** gate
on `weekly_reports.WeeklyReportArchive.record`: when `_save()` raises, the
method leaves the new entry in `self.reports` while the file on disk is
unchanged, so memory and disk diverge. The 14B teacher works with
`MAX_NEW=2048`, the fixed fence parser (longest fenced body), strict region
semantics, bounded extra repair round, checkpoints, 600 s budget, preserve
checks and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, shape/preserve guards,
  `--preserve`, `--contract`, incremental checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `self.reports`, `entry` and
  `_save` in the old `record` source (verified).
- Hidden tests copied into `tests/test_cava_v46_t1.py` before the run and
  read-only. The suite injects a `_save` failure with `monkeypatch`, checks
  rollback, and keeps the success/reload/id-reuse behaviour.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, up
  to two repair rounds. No human repair after a task starts.
- The run is launched through `research/gate_loop.py --validate` then
  `--run` after the package is frozen.

## Task

### V46-T1 record keeps a phantom entry when saving fails

Repair the `self._save()` call inside `WeeklyReportArchive.record` in
`src/atomzero/weekly_reports.py` (`find:self._save()` scoped to `record`).

Current defect: the entry is inserted into `self.reports` before `_save()`;
if `_save()` raises (disk full, permission error), the exception propagates
but the in-memory list still holds the new entry while the file is unchanged.

Required behavior:

- When `_save()` raises, `self.reports` is restored to the on-disk state
  (reload) before the exception propagates.
- The successful path is unchanged: the entry is persisted, ids are reused for
  the same path, and `max_entries` trimming still applies.
- Replace only the `self._save()` call with a bounded try/except that reloads
  and re-raises. Do not change the insertion, trimming, id logic or other
  methods.

The V46-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `self.reports`, `entry` and `_save`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: with `archive._save` replaced by a function that
  raises `OSError`, `archive.record(...)` raises and `archive.reports` must
  equal its pre-call value (empty for a fresh archive).
- Reload from disk on failure (`self._reload()`) and re-raise the original
  exception; do not swallow it.
- Replace only the `self._save()` call. Returning the current statement
  unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
