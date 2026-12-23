# tool_planner.execute_plan infinite persisted task values overflow

In `src/atomzero/tool_planner.py`, Persisted task id or next_task equal to float('inf') makes int(...) raise OverflowError outside the except tuples, crashing preflight and even read-only plans.

Add `OverflowError` to both conversion `except` tuples.
