# priority._age_days extreme timezone OverflowError

In `src/atomzero/priority.py`, `_age_days()` calls `astimezone(timezone.utc)` inside a try that catches only ValueError; boundary aware dates such as 0001-01-01T00:00:00+23:59 raise OverflowError instead of returning 0.0.

Boundary offsets that overflow UTC conversion must return 0.0; normal dates, naive UTC dates, future dates, invalid strings and valid extreme dates keep their existing age calculations.
