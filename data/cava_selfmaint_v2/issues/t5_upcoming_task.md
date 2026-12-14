# V2-T5 - upcoming task

Add `upcoming_tasks(records, now=None)` to `src/atomzero/priority.py` and
`CavaAgent.upcoming_task(session_id="default")` to `src/atomzero/cava_agent.py`.

## Behavior

- Select records with at least one valid `due:YYYY-MM-DD` tag; if a record has
  several, use its earliest valid date.
- Ignore invalid dates; never raise for them.
- Return dictionaries with exactly `record` (a copy), `due` (the chosen
  `YYYY-MM-DD` string) and `days` (float from now; negative when overdue).
- Sort by `due` ascending, then by the record `id`.
- `now` defaults to current UTC; tests pass a fixed aware datetime.
- `CavaAgent.upcoming_task()` returns the first row or `None`.

Run `python -m pytest tests/test_cava_v2_t5.py -q`.
