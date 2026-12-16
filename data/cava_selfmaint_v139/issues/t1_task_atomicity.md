# rename_task_tag changes tasks and then reports that the tag is not used

`rename_task_tag` in `src/atomzero/briefing.py` renames the tag on every task
that uses it, and only afterwards converts the task id to count the update.
A task whose `id` is missing or not an integer is renamed anyway but skipped
in the count, so when no task has a valid id the function raises
`ValueError: tag 'work' is not used` even though it just renamed the tag:
the session data is left mutated after a reported failure.

Replace the selected `task["tags"] = replaced` statement so a task without an
integer id is skipped before it is modified. Valid tasks must keep the same
rename result and the returned `task_ids` must stay unchanged.
