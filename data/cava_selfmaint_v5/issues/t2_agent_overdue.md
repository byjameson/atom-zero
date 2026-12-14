# V5-T2 - agent overdue tasks

Add `CavaAgent.overdue_tasks(session_id="default", now=None)` to
`src/atomzero/cava_agent.py`.

## Behavior

- Read the session's `task` records from `self.memory`.
- Use the same rule as the priority task: a `due:YYYY-MM-DD` tag, ignore invalid
  dates, strictly before the date of `now`, a due date equal to `now` is not
  overdue.
- Return the values sorted by due date, then by record `id`.
- Compute the rule inside the method. Do not import a helper that this
  worktree does not contain.
- An empty or unknown session returns `[]`.

Run `python -m pytest tests/test_cava_v5_t2.py -q`.
