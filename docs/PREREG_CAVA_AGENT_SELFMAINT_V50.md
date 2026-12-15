# Pre-registration: Cava Agent self-maintenance gate v50

Frozen 2026-12-15, before the v50 hidden tests are authored and before any v50
run. v1-v49 tasks are not reused. This is a **single-region error-path** gate on
`weekly_reports.WeeklyReportArchive.keep`: when `_save()` raises, the removed
entries stay gone from `self.reports` while the file on disk still has them.

Drafting column note: with the tightened prompt, `gate_author --refine`
produced a `base-fail` test on **round 0**; the draft was accepted as-is in
substance and a success-path test was added by the human review. Scale batch:
4/5 drafts reached base-fail (one model timeout).

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  fixed fence parser, strict region semantics, bounded extra repair round,
  checkpoints, 600 s budget, preserve checks and a contract.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check: `self.reports`, `kept`, `_save` in the old `keep`
  source.
- Hidden tests copied into `tests/test_cava_v50_t1.py` before the run and
  read-only. The suite injects a `_save` failure, compares the full list,
  checks reload, and keeps the success count/removal behaviour.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task; a preflight failure aborts before any task is consumed.
- 12 model calls and the 600 s budget. One plan call, one region edit, up to
  two repair rounds. No human repair after a task starts.
- The run is launched through `research/unattended_loop.py`, which calls
  `gate_loop.validate` and then `gate_loop.run_gate` (first real scheduled run).

## Task

### V50-T1 WeeklyReportArchive.keep loses entries when saving fails

Repair the `self._save()` call inside `WeeklyReportArchive.keep` in
`src/atomzero/weekly_reports.py` (`find:self._save()` scoped to `keep`).

Current defect: `keep` replaces `self.reports` with the newest entries and then
saves. If saving raises, the removed entries are lost from memory while the
file on disk still has them.

Required behavior:

- When `_save()` raises, `self.reports` is restored to the on-disk state
  (`self._reload()`) before the original exception propagates.
- Success path unchanged: older entries are removed and the count is returned.
- Replace only the `self._save()` call with a try/except that reloads and
  re-raises. Do not change other methods.

The change is a statement-region fix, so the branch-coverage guard is not
applied; `--preserve` is applied for `self.reports`, `kept` and `_save`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract

- Exact failing assertion: with `archive._save` replaced by a function that
  raises `OSError`, `archive.keep(1)` raises and `archive.reports` equals its
  pre-call value (also after `_reload`).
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
