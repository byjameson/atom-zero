# Pre-registration: Cava Agent self-maintenance gate v48

Frozen 2026-12-15, before the v48 hidden tests are authored and before any v48
run. v1-v47 tasks are not reused. This is a **single-region error-path** gate on
`research_queue.ResearchQueue.add`: when `_save()` raises, the new item stays in
`self.items` while the file on disk is unchanged.

Drafting column note: `gate_author --refine` produced a test that reached
`base-fail` on **round 0** (no repair needed) for this candidate. The draft was
accepted in principle but human-edited: it used the default queue path and a
dict as the topic (`add` expects a string). The final hidden test below uses
`tmp_path`, proper topic strings and success/duplicate/validation checks.
Draft acceptance for v48: **1/1 reach base-fail; 1/1 accepted with edits.**

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  the fixed fence parser, strict region semantics, bounded extra repair round,
  checkpoints, 600 s budget, preserve checks and a contract.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check: `self.items`, `item`, `_save` in the old `add` source.
- Hidden tests copied into `tests/test_cava_v48_t1.py` before the run and
  read-only. The suite injects a `_save` failure with `monkeypatch`, checks
  rollback, and keeps success/duplicate/validation behaviour.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task; a preflight failure aborts before any task is consumed.
- 12 model calls and the 600 s budget. One plan call, one region edit, up to
  two repair rounds. No human repair after a task starts.
- The run is launched through `research/gate_loop.py --validate` then `--run`.

## Task

### V48-T1 ResearchQueue.add keeps a phantom item when saving fails

Repair the `self._save()` call inside `ResearchQueue.add` in
`src/atomzero/research_queue.py` (`find:self._save()` scoped to `add`).

Current defect: the item is appended to `self.items` before `_save()`; if
saving raises, the exception propagates but memory keeps the new item while the
file is unchanged.

Required behavior:

- When `_save()` raises, `self.items` is restored to the on-disk state
  (`self._reload()`) before the original exception propagates.
- Success path unchanged: the item is persisted and returned as a deep copy;
  duplicate detection, validation and id generation stay the same.
- Replace only the `self._save()` call with a try/except that reloads and
  re-raises. Do not change other methods.

The change is a statement-region fix, so the branch-coverage guard is not
applied; `--preserve` is applied for `self.items`, `item` and `_save`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract

- Exact failing assertion: with `queue._save` replaced by a function that
  raises `OSError`, `queue.add(...)` raises and `queue.items` equals its
  pre-call value.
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
