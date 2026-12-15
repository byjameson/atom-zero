# V17-T1 scoreboard chronological ordering with timezone offsets

Repair `summarize_runs(...)` in `src/atomzero/scoreboard.py`.

## Current defect

Runs are ordered by the raw `(at, commit)` tuple. ISO-8601 timestamps with
timezone offsets or fractional seconds therefore sort lexicographically instead
of chronologically; for example `2026-11-23T12:00:00+02:00` (10:00 UTC) is
treated as newer than `2026-11-23T11:00:00Z` (11:00 UTC), so latest/previous
and the delta are wrong.

## Required behavior

- Order entries chronologically by their `at` timestamp, interpreting
  ISO-8601 offsets (including `Z`) and fractional seconds as instants in UTC.
- Equal instants are broken by `commit` ascending (the existing tie-break).
- Plain UTC `Z` timestamps keep their existing ordering and behavior.
- Keep validation (`_validate`), output keys, `green`, `weights_changed` and
  `method` unchanged.
- Keep the function signature and return shape.

Run `python -m pytest tests/test_cava_v17_t1.py -q`.
