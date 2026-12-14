# V4-T5 - in-progress tasks

Add `in_progress_tasks(records)` to `src/atomzero/priority.py`.

## Behavior

- Accept a list of record dicts.
- Return the `value` strings for records whose `state` is exactly
  `in_progress`, sorted by record `id`.
- A missing or different state (including different case) is not in-progress.
- An empty list returns `[]`; do not mutate the input.

Run `python -m pytest tests/test_cava_v4_t5.py -q`.
