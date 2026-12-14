# T5 - priority due list

Add `due_tasks(records, now=None)` to `src/atomzero/priority.py` and
`CavaAgent.due_tasks(session_id="default")` to `src/atomzero/cava_agent.py`.

## Behavior

- Select records that carry at least one valid `due:YYYY-MM-DD` tag.
- If a record has several due tags, use its earliest valid date.
- Ignore invalid dates; never raise for them.
- Return a list of dictionaries with exactly:
  - `record`: a copy of the input record dictionary
  - `due`: the chosen `YYYY-MM-DD` string
  - `days`: float days from `now` to the due date (negative when overdue)
- Sort by `due` ascending, then by the record's `id`.
- `now` defaults to the current UTC time; tests pass a fixed aware datetime.
- `CavaAgent.due_tasks()` applies this to the session's task records.

Run `python -m pytest tests/test_cava_t5.py -q`.
