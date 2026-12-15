# V40-T1 task_list_view returns the session's task dicts

Repair the `tasks = sort_tasks(tasks, sort)` assignment inside
`briefing.task_list_view` (`find:tasks = sort_tasks(tasks, sort)`).

## Current defect

After filtering and sorting, the view's `tasks` list contains the original
session task dicts. Mutating a view entry changes the session.

## Required behavior

- `view["tasks"]` entries are independent copies; nested values (for example
  `tags`) are copies too.
- Filtering (`status`, `due`, `priority`, `tag`), sorting, `count`, `heading`,
  `text` and every other view field keep their current values.
- The session data is not mutated by building or mutating the view.
- Replace only that assignment; keep the function signature. Do not change
  other functions.

Run `python -m pytest tests/test_cava_v40_t1.py -q`.
