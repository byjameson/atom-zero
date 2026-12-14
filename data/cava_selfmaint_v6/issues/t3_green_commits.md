# V6-T3 - green commits

Add `green_commits(runs)` to `src/atomzero/scoreboard.py`.

## Behavior

- Validate the runs with the module's existing `_validate` rules. Invalid
  input raises `ValueError` with the validation errors.
- Return the `commit` strings of runs whose `tests_failed` is `0`.
- Sort by `at`, then by `commit`.
- Empty input returns `[]`.
- Contract: the body must call `_validate`.

Run `python -m pytest tests/test_cava_v6_t3.py -q`.
