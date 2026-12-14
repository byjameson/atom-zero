# V8-T1 scoreboard validation count

Repair `_validate(runs)` in `src/atomzero/scoreboard.py`.

## Current defects

- `valid.append(entry)` runs only when the global `errors` list is empty, so
  after the first invalid entry no later valid entry is ever recorded.
- The function returns `(errors, runs)`, not `(errors, valid)`, so
  `verify_runs(...)[\"entries\"]` reports the input length.

## Required behavior

- Keep an entry in `valid` when that entry added no errors of its own, even if
  an earlier entry was invalid.
- Return `(errors, valid)`.
- Keep all existing validation rules and the public record shape.
- `verify_runs` must report the number of valid entries; `summarize_runs` must
  still raise `ValueError` on invalid input.

Run `python -m pytest tests/test_cava_v8_t1.py -q`.
