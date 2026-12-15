# V18-T1 task list overdue filter drops tasks with default status

Repair `task_list_view(...)` in `src/atomzero/briefing.py`.

## Current defect

A task record without an explicit `status` key is treated as `open` by the
rest of the product (`str(task.get("status", "open"))`), but the
`due="overdue"` branch checks `task.get("status") == "open"` directly and
silently drops such tasks. With `status="all"` and `due="overdue"` the task is
missing from both the count and the rendered list.

## Required behavior

- A missing `status` key defaults to `"open"` in the `due="overdue"` filter,
  matching the other filters.
- Explicit `"done"` tasks with a past due date remain excluded from overdue.
- Open tasks with future or missing due dates remain excluded.
- Existing status/due/priority/tag/sort filtering, output keys and text shape
  remain unchanged.
- The function must be pure with respect to `session_data`: it must not mutate
  the input tasks, tags, or nested structures, and repeated calls must return
  the same result.
- Keep the function signature and return shape.

Run `python -m pytest tests/test_cava_v18_t1.py -q`.
