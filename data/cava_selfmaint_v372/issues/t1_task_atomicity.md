# briefing.sort_tasks infinite task ID overflow

In `src/atomzero/briefing.py`, int(float('inf')) raises OverflowError outside the except (TypeError, ValueError) guard, escaping priority sorting for tasks with infinite IDs.

Add `OverflowError` to the task ID conversion `except` tuple.
