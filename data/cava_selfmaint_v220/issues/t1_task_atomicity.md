# scoreboard._stamp accepts/coerces invalid and falsy timestamps

In `src/atomzero/scoreboard.py`, `_stamp` uses `moment = now or
datetime.now(timezone.utc)`, so falsy non-timestamps (`0`, `""`, `[]`) are
treated as missing and replaced with the current time, while invalid truthy
values (`123 -> "123"`, `True -> "True"`, `"yesterday"`, invalid ISO dates)
are stringified and accepted. `record_run` can then append entries that its
own `verify_runs` rejects.

`_stamp` must accept only `None`, `datetime` (naive treated as UTC), and valid
ISO-8601 strings, raising `ValueError` for all other values/falsy
non-timestamps/invalid ISO strings without appending to `runs`, while
preserving valid timestamp formatting and existing record validation.
