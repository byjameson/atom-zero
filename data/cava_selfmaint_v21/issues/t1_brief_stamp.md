# V21-T1 daily brief datetime stamp formatting

Repair the `stamp` statement (top-level statement 31) of `build_briefing(...)`
in `src/atomzero/briefing.py` with a region edit.

## Current defect

`stamp = (now or time.strftime("%Y-%m-%d %H:%M"))` preserves a `datetime`
object when the caller passes `now=datetime(...)`. The returned `generated`
field is then a `datetime` instead of a string, and the title renders seconds
(`Daily brief - 2026-11-22 09:00:00`) unlike the other views, which format
`YYYY-MM-DD HH:MM`.

## Required behavior

- With `now=datetime(2026, 11, 22, 9, 0)`: `generated == "2026-11-22 09:00"`
  and the title line is `Daily brief - 2026-11-22 09:00` (no seconds).
- With a string `now`, keep the exact string; with `now=None`, keep the current
  `time.strftime` behavior and return a string.
- Due/overdue/due-soon windows, tags, sorting, focus, actions, output keys and
  all other behavior remain unchanged.
- The function must be pure with respect to `session_data` and docs inputs: no
  mutation and repeated calls must return the same result.
- Replace only the selected statement region; keep the function signature and
  return shape.

Run `python -m pytest tests/test_cava_v21_t1.py -q`.
