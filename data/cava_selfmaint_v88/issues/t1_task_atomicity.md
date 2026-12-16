# briefing._today_from_now aware datetime ignores local calendar date

`_today_from_now` in `src/atomzero/briefing.py` returns
`now.date().isoformat()` directly when `now` is a datetime. For a
timezone-aware datetime this emits the calendar date in the written offset
instead of converting the instant to host-local time, so equivalent instants
represented with different offsets produce different dates.

In `_today_from_now`, when `now` is a datetime with `tzinfo` set, convert it
with `astimezone()` before formatting the calendar date as `YYYY-MM-DD`; keep
naive datetimes, date-only/naive datetime strings and the invalid-string
fallback to `date.today()` unchanged. Replace only the
`return now.date().isoformat()` statement in `_today_from_now`.
