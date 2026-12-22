# proactive._parse_datetime leaks OverflowError on extreme timezone offsets

In `src/atomzero/proactive.py`, `_parse_datetime` catches only `ValueError` around `_as_local(datetime.fromisoformat(candidate))`, so timestamps like `0001-01-01T00:00:00+05:00` or `9999-12-31T23:59:59-05:00` leak `OverflowError: date value out of range` through `_last_at`, `_has_timing`, `_count_today` and `should_initiate`.

`_parse_datetime` must catch `(ValueError, OSError, OverflowError)` around `_as_local(datetime.fromisoformat(candidate))` so out-of-range offsets fall through to existing fallbacks/None, preserving normal timestamps/objects/numbers.
