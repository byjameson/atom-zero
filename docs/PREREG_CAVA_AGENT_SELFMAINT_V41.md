# Pre-registration: Cava Agent self-maintenance gate v41

Frozen 2026-12-15, before the v41 hidden tests are authored and before any v41
run. v1-v40 tasks are not reused. This is a **three-region** real-issue gate on
`briefing.overdue_view`, `briefing.due_soon_view` and
`briefing.task_search_view`: each view returns the session's task dicts by
reference (`open_tasks`, `overdue_tasks`, `due_soon_tasks`, `tasks`). The 14B
teacher works with `MAX_NEW=2048`, the hardened parser, strict region
semantics, bounded extra repair round, checkpoints, 600 s budget, preserve
checks, `--guard-attr copy` and a preservation contract.

## Protocol

- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  three `--replace-region` targets, `find:` selectors, shape/preserve guards,
  `--preserve`, `--contract`, `--guard-attr copy`, incremental checkpoints.
- Timeouts: test command 120 s, model request 240 s, two attempts, task budget
  600 s.
- Base: detached worktree of the commit that adds this file; SHA recorded at
  run time.
- Preserve pre-check before freezing the runner: `open_tasks`,
  `overdue_tasks`/`due_soon_tasks` and `tasks`; `search_tasks` and `matches`.
- Hidden tests copied into `tests/test_cava_v41_t1.py` before the run and
  read-only. The suite mutates each view's task entries and checks the session,
  plus filter/count/shape checks for all three views.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, Kaggle T4 x2,
  temperature 0, fresh tunnel started immediately before this run.
- Preflight: `/health` and one short `/generate` call must pass before the
  first task. A preflight failure aborts the run before any task is consumed.
- 12 model calls and the 600 s task budget. One plan call, one edit per region,
  up to two repair rounds under the bounded budget. No human repair after a
  task starts.

## Task

### V41-T1 briefing views return the session's task dicts

Three regions in `src/atomzero/briefing.py`:

1. `overdue_view` — `find:tasks = _open_tasks(session_data)`
2. `due_soon_view` — `find:tasks = _open_tasks(session_data)`
3. `task_search_view` — `find:matches = sort_tasks(search_tasks(`

Current defect: the views build their lists from `_open_tasks`/
`search_tasks`, which return the session task dicts by reference. Mutating a
view entry changes the session; `open_tasks` in the views leaks as well.

Required behavior:

- `open_tasks`, `overdue_tasks`, `due_soon_tasks` and the search `tasks` are
  independent entries; nested values (for example `tags`) are copies too.
- Filtering, sorting, counts (`open_task_count`, `overdue_task_count`,
  `due_soon_count`, `count`) and every other view field keep their values.
- The session data is not mutated by building or mutating a view.
- Replace only those three statements; keep function signatures. Do not change
  other functions.

The V41-T1 change is three statement-region fixes, so the branch-coverage guard
is not applied; `--preserve` is applied for the tokens listed above.
`--guard-attr copy` rejects unguarded `.copy()` calls.

## Task-specific repair contract (also passed via `--contract`)

- Exact failing assertions: `view = overdue_view(session)`;
  `view["open_tasks"][0]["priority"] = "MUT"` and
  `view["overdue_tasks"][0]["priority"] = "MUT"` must not change the session;
  the same for `due_soon_view` and for
  `task_search_view(session, "alpha")["tasks"][0]`.
- Deep-copy the view task lists (for example via JSON round-trip in this
  module). Do not change filtering, sorting, counts or other fields.
- Replace only the three assignments. Returning the current statements
  unchanged does not fix the failing assertions.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

Record the task's pass, trace, wall time and failure mode. Do not reuse this
task after seeing the result.
