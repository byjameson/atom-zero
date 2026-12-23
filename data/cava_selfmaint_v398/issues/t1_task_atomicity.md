# briefing._task_list_label null/empty status overdue

In `src/atomzero/briefing.py`, `_task_list_label()` computes open status with `task.get("status", "open") == "open"`. A task whose status key is present but null or empty is treated as open everywhere else in briefing.py (`str(task.get("status", "open") or "open")`), but the rendered task-list label omits `, overdue` for those tasks.

Use `str(task.get("status", "open") or "open") == "open"` for `is_open`.
