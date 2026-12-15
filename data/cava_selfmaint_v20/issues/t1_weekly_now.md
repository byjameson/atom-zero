# V20-T1 weekly review ignores the now anchor for recency

Repair `build_weekly_review(...)` in `src/atomzero/briefing.py`.

## Current defect

`now` controls the report stamp, due/overdue calculations and the weekly
window end, but the "recent" cutoffs for completed tasks and recently indexed
sources are computed from the real wall clock:

```python
cutoff = datetime.now() - timedelta(days=days)
cutoff_ts = time.time() - days * 86400
```

A review evaluated as of `2026-11-22` therefore drops a task completed on
`2026-11-18` (it is within the last 7 days of that anchor), and drops a source
created on `2026-11-18`, because the real current date is later.

## Required behavior

- `now` is the anchor for `cutoff` and `cutoff_ts`, for both completed-task and
  recent-source calculations.
- A naive `now` is used as-is; an aware `now` is converted to local naive time
  consistently with the existing helper comparisons.
- `now=None` keeps the current wall-clock behavior.
- The boundaries of the existing helpers stay inclusive
  (`completed >= cutoff`, `created >= cutoff_ts`).
- Due/overdue/due-soon windows, tags, sorting, output keys and text remain
  unchanged.
- The function must be pure with respect to `session_data` and the docs source
  list: no mutation and repeated calls must return the same result.
- Keep the function signature and return shape.

The helpers `_task_recent` and `_source_recent` are passed into the prompt with
`--helper` so their comparison semantics are visible. The V20-T1 change is a
cutoff fix, so the branch-coverage guard (`--require-changed-returns`) is not
applied.

Run `python -m pytest tests/test_cava_v20_t1.py -q`.
