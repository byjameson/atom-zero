# V5-T1 - overdue tasks

Add `overdue_tasks(records, now)` to `src/atomzero/priority.py`.

## Behavior

- `records` is a list of dicts with `id`, `value`, `state` and optional `tags`.
  `tags` may be a list or a JSON-encoded list string.
- A tag of the form `due:YYYY-MM-DD` marks a due date. Ignore invalid tags.
- A record is overdue when its earliest due date is strictly before the date of
  `now`. A due date equal to `now`'s date is not overdue.
- Return the `value` strings sorted by due date, then by record `id`.
- Empty input returns `[]`. Do not mutate the records.

Run `python -m pytest tests/test_cava_v5_t1.py -q`.
