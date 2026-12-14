# V13-T1 score_task accepts naive now

Repair `score_task(record, *, now=None)` in `src/atomzero/priority.py`.

## Current defect

Passing a naive `datetime` as `now` raises
`TypeError: can't subtract offset-naive and offset-aware datetimes` because
`_age_days` and `_due_bonus` compare against UTC-aware dates.

## Required behavior

- A naive `now` is treated as UTC.
- An aware `now` and the default `now=None` behave as before.
- Overdue/due bonuses and age scoring are unchanged for equal instants.
- `rank_tasks(records, now=naive)` also works through `score_task`.
- Keep the signature, return shape and existing scoring rules.

Run `python -m pytest tests/test_cava_v13_t1.py -q`.
