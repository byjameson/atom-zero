# V6-T1 - due dates

Add `due_dates(record)` to `src/atomzero/priority.py`.

## Behavior

- Read `record["tags"]`; it may be a list or a JSON-encoded list string.
- A tag of the form `due:YYYY-MM-DD` is valid only when the date parses with
  `datetime.strptime(value, "%Y-%m-%d")`.
- Return the sorted unique valid date strings (`YYYY-MM-DD`).
- No tags, malformed JSON, a non-list value or an empty record returns `[]`.
- Contract: the body must call `json.loads`.

Run `python -m pytest tests/test_cava_v6_t1.py -q`.
