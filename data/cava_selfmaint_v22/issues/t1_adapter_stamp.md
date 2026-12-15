# V22-T1 adapter promotion datetime stamp is not JSON serializable

Repair the `stamp` statement (top-level statement 24) of `promote_candidate(...)`
in `src/atomzero/adapter_candidates.py` with a region edit.

## Current defect

`stamp = now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())` preserves
a `datetime` object when the caller passes `now=datetime(...)`. The returned
and written `promoted_at` is a `datetime`, and `json.dumps(record)` fails with
`TypeError: Object of type datetime is not JSON serializable`.

## Required behavior

- With `now=datetime(2026, 12, 15, 10, 0)`: promotion succeeds, the returned
  `promoted_at` is `"2026-12-15T10:00:00Z"`, and the active-adapter JSON file
  contains the same string.
- With a string `now`, keep that exact string; with `now=None`, keep the
  current `time.gmtime` `%Y-%m-%dT%H:%M:%SZ` behavior and return a string.
- Gate validation, required reasons, candidate id checks, `previous`
  preservation, output keys and the written record structure remain
  unchanged.
- The function must be pure with respect to the candidate and gate inputs: no
  mutation of either mapping.
- Replace only the selected statement region; keep the function signature and
  return shape. Do not change other functions.

Run `python -m pytest tests/test_cava_v22_t1.py -q`.
