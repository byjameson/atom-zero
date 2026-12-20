# tool_planner.execute_plan leaves partial task mutations on bad task_complete

In `src/atomzero/tool_planner.py`, `execute_plan` preflights `evidence` docs
but not `task_complete` target IDs. A confirmed plan containing `task_add`
followed by `task_complete` for a nonexistent task returns `status="error"`
after earlier steps already ran, leaving the added task applied.

`execute_plan` must reject up front (error, `results: []`, no task changes)
when a `task_complete` target is neither already present nor allocated by an
earlier `task_add` in the same plan, while preserving valid add-then-complete
plans, existing-task completion, missing-task errors, evidence preflight, and
confirmation-required behavior.
