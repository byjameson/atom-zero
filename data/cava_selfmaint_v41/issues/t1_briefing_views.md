# V41-T1 briefing views return the session's task dicts

Repair three statements in `src/atomzero/briefing.py`:

1. `overdue_view` — `find:tasks = _open_tasks(session_data)`
2. `due_soon_view` — `find:tasks = _open_tasks(session_data)`
3. `task_search_view` — `find:matches = sort_tasks(search_tasks(`

## Current defect

The views build their lists from `_open_tasks`/`search_tasks`, which return the
session task dicts by reference. Mutating a view entry changes the session;
`open_tasks` in the views leaks as well.

## Required behavior

- `open_tasks`, `overdue_tasks`, `due_soon_tasks` and the search `tasks` are
  independent entries; nested values (for example `tags`) are copies too.
- Filtering, sorting, counts (`open_task_count`, `overdue_task_count`,
  `due_soon_count`, `count`) and every other view field keep their values.
- The session data is not mutated by building or mutating a view.
- Replace only those three statements; keep function signatures. Do not change
  other functions.

Run `python -m pytest tests/test_cava_v41_t1.py -q`.
