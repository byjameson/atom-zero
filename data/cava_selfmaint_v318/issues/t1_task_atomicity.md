# briefing.set_task_priority leaks OverflowError on infinite task IDs

In `src/atomzero/briefing.py`, `set_task_priority(data, float("inf"), "high")` and `float("-inf")` raise `OverflowError: cannot convert float infinity to integer` instead of `ValueError("task ID must be an integer")`, including before priority validation.

`set_task_priority` must catch `OverflowError` alongside `(TypeError, ValueError)` around task ID conversion and raise `ValueError("task ID must be an integer")`, preserving all valid/invalid priority and task behaviors.
