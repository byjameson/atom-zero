# freshness._resolve_now converts aware datetime objects to local date

`_resolve_now` in `src/atomzero/freshness.py` returns `now.date()` directly
when `now` is a `datetime` instance. For timezone-aware datetimes this keeps
the calendar date written in the timestamp's own offset instead of converting
the instant to the host-local calendar date with `astimezone()`. Equivalent
instants with different offsets therefore produce different dates, unlike the
ISO string branch already fixed in v77.

In `_resolve_now`, replace only the `return now.date()` statement in the
`isinstance(now, datetime)` branch so timezone-aware objects return
`now.astimezone().date()` while naive datetimes keep returning `now.date()`.
Keep `date` objects, ISO date/datetime strings, the `None` fallback and
invalid-string `ValueError` behavior unchanged.
