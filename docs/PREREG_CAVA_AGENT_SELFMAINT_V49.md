# Pre-registration: Cava Agent self-maintenance gate v49

Frozen 2026-12-15, before the v49 hidden tests are authored and before any v49
run. v1-v48 tasks are not reused. This is a **single-region error-path** gate on
`weekly_reports.WeeklyReportArchive.delete`: when `_save()` raises, the deleted
entry stays gone from `self.reports` while the file on disk still has it.

Drafting column note: after the prompt was tightened with `tmp_path` isolation,
the constructor line, the exact signature and a test sketch,
`gate_author --refine` produced a test that reached `base-fail` on **round 0**
(no repair). The draft was accepted and human-strengthened: the rollback check
now compares the full entry list, and success/not-found tests were added.
Cumulative acceptance: **2/6 base-fail; 1/6 unchanged** (v47 rejected, v48
edited, v49 draft accepted with strengthening, v49-v51 batch 0/3 before the
prompt fix).

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  fixed fence parser, strict region semantics, bounded extra repair round,
  checkpoints, 600 s budget, preserve checks and a contract.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check: `self.reports`, `deleted`, `_save` in the old `delete`
  source.
- Hidden tests copied into `tests/test_cava_v49_t1.py` before the run and
  read-only. The suite injects a `_save` failure, compares the full list,
  checks reload, success removal and the not-found error.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task; a preflight failure aborts before any task is consumed.
- 12 model calls and the 600 s budget. One plan call, one region edit, up to
  two repair rounds. No human repair after a task starts.
- The run is launched through `research/gate_loop.py --validate` then `--run`.

## Task

### V49-T1 WeeklyReportArchive.delete keeps the entry when saving fails

Repair the `self._save()` call inside `WeeklyReportArchive.delete` in
`src/atomzero/weekly_reports.py` (`find:self._save()` scoped to `delete`).

Current defect: `delete` removes the matching entry from `self.reports` and
then saves. If saving raises, the entry is lost from memory while the file on
disk still has it.

Required behavior:

- When `_save()` raises, `self.reports` is restored to the on-disk state
  (`self._reload()`) before the original exception propagates.
- Success path unchanged: the entry is removed and returned; a missing id
  still raises.
- Replace only the `self._save()` call with a try/except that reloads and
  re-raises. Do not change other methods.

The change is a statement-region fix, so the branch-coverage guard is not
applied; `--preserve` is applied for `self.reports`, `deleted` and `_save`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract

- Exact failing assertion: with `archive._save` replaced by a function that
  raises `OSError`, `archive.delete(report_id)` raises and `archive.reports`
  equals its pre-call value (also after `_reload`).
- Reload from disk and re-raise the original exception; do not swallow it.
- Replace only the `self._save()` call. Returning the current statement
  unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
