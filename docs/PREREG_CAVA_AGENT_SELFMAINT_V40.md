# Pre-registration: Cava Agent self-maintenance gate v40

Frozen 2026-12-15, before the v40 hidden tests are authored and before any v40
run. v1-v39 tasks are not reused. This is a **single-region** real-issue gate on
`briefing.task_list_view`: the returned view's `tasks` list holds the session's
task dicts by reference, so a caller mutation changes the session data. The 14B
teacher works with `MAX_NEW=2048`, the hardened parser, strict region
semantics, the bounded extra repair round, checkpoints, 600 s budget,
preserve checks, `--guard-attr copy` and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target, `find:` selector, shape/preserve guards,
  `--preserve`, `--contract`, `--guard-attr copy`, incremental trace
  checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `sort_tasks` and `tasks` in
  the old `task_list_view` source (verified).
- Hidden tests copied into `tests/test_cava_v40_t1.py` before the run and
  read-only. The suite mutates `view["tasks"][0]` and checks the session data,
  plus filter/sort/shape checks.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one region edit, up
  to two repair rounds under the bounded budget. No human repair after a task
  starts.

## Task

### V40-T1 task_list_view returns the session's task dicts

Repair the `tasks = sort_tasks(tasks, sort)` assignment inside
`briefing.task_list_view` (`find:tasks = sort_tasks(tasks, sort)`).

Current defect: after filtering and sorting, the view's `tasks` list contains
the original session task dicts. Mutating a view entry changes the session.

Required behavior:

- `view["tasks"]` entries are independent copies; nested values (for example
  `tags`) are copies too.
- Filtering (`status`, `due`, `priority`, `tag`), sorting, `count`,
  `heading`, `text` and every other view field keep their current values.
- The session data is not mutated by building or mutating the view.
- Replace only that assignment; keep the function signature. Do not change
  other functions.

The V40-T1 change is a statement-region fix, so the branch-coverage guard is
not applied; `--preserve` is applied for `sort_tasks` and `tasks`.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertion: `view = task_list_view(session)`; then
  `view["tasks"][0]["priority"] = "HIGH"` must not change
  `session["tasks"][0]["priority"]`.
- Deep-copy the filtered/sorted tasks (for example via JSON round-trip in this
  module) before returning them. Do not change filtering, sorting, `count`,
  `heading` or `text`.
- Replace only the `tasks = sort_tasks(tasks, sort)` assignment. Returning the
  current statement unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
