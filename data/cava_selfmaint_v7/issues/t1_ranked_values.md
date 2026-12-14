# V7-T1 ranked values

Add `ranked_values(records)` to `src/atomzero/priority.py`.

## Behavior

- Use the module's existing `rank_tasks(records)`.
- Return the `value` strings in ranked order.
- Empty input returns `[]`; do not mutate the records.
- Contract: the body must call `rank_tasks(`.

Run `python -m pytest tests/test_cava_v7_t1.py -q`.
