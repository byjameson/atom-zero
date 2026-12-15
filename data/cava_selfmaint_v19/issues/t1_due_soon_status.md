# V19-T1 due-soon view drops tasks with default status

Repair `due_soon_view(...)` in `src/atomzero/briefing.py`.

## Current defect

The function builds its open-task pool with `_open_tasks`, which only keeps
records whose explicit `status` is `"open"`. A task record without a `status`
key is treated as `open` elsewhere in the product, but is silently dropped
from both `open_task_count` and `due_soon_tasks`.

## Required behavior

- A missing `status` key defaults to `"open"` in the due-soon pool.
- Explicit `"done"` tasks stay excluded, even when their due date is inside
  the window.
- Out-of-window, overdue, and undated tasks stay excluded.
- Existing day-window, tag, sort, output-key and render behavior is unchanged.
- The function must be pure with respect to `session_data`: it must not mutate
  tasks, tags, or nested structures, and repeated calls must return the same
  result.
- Keep the function signature and return shape. Do not change other
  functions.

Run `python -m pytest tests/test_cava_v19_t1.py -q`.
