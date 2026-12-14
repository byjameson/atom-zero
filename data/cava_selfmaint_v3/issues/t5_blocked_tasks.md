# V3-T5 - blocked tasks

Add `blocked_tasks(records)` to `src/atomzero/priority.py`.

## Behavior

- Return the `value` strings of records whose `state` is exactly `blocked`.
- Sort by record `id`.
- A missing state is treated as `open` and is not blocked.
- Return `[]` when no record is blocked.

Run `python -m pytest tests/test_cava_v3_t5.py -q`.
