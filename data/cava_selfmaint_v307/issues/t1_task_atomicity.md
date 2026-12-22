# escalation._format_timestamp leaks OverflowError on extreme UTC conversions

In `src/atomzero/escalation.py`, `_format_timestamp` calls `stamp.astimezone(timezone.utc)` without catching `OverflowError`/`OSError`; inputs like `0001-01-01T00:00:00+14:00`, `9999-12-31T23:59:59-14:00` and aware datetimes with +14:00 offset raise `OverflowError: date value out of range` instead of `ValueError`, including through `record_escalation`.

`_format_timestamp` must wrap `stamp.astimezone(timezone.utc)` in `try/except (OSError, OverflowError)` and raise `ValueError("now is outside the supported UTC date range")`, preserving canonical UTC output for valid aware/naive/ISO inputs and existing ValueError behavior.
