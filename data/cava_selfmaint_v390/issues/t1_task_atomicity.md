# briefing._task_due_label null/empty status overdue marker

In `src/atomzero/briefing.py`, `_task_due_label` checks `task.get("status", "open") == "open"`. A task with `"status": None` or `"status": ""` is open elsewhere but its overdue label omits ` [overdue]` (and the rendered task search view omits it too).

Normalize with `str(task.get("status", "open") or "open") == "open"`.
