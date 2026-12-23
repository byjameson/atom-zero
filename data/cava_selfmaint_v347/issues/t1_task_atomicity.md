# briefing._task_overdue misclassifies null/empty status tasks

In `src/atomzero/briefing.py`, briefing._task_overdue treats status None or empty as not open while the rest of briefing.py normalizes missing/null/empty status to 'open', so overdue tasks with null status are missed in CSV/Markdown views.

_task_overdue must treat missing/null/empty status as 'open', keeping explicit 'open' overdue, 'done' not overdue, and today/future/undated tasks not overdue, in direct checks and CSV/Markdown rendering.
