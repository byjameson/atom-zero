# briefing._today_from_now resolves offset/Z ISO now strings to the local calendar date

`_today_from_now` in `src/atomzero/briefing.py` extracts `text[:10]` from ISO
now strings, so offset, trailing-Z, and fractional timestamps are interpreted
in their written offset instead of the host-local calendar date.

In the ISO string branch, parse full ISO datetime strings with
`datetime.fromisoformat` after normalizing trailing Z/z to `+00:00`, convert
aware values with `astimezone()`, and return the host-local calendar date as
`YYYY-MM-DD`. Keep date-only strings, naive datetime strings, and the
invalid-string fallback to `date.today()` unchanged. Replace only the
`return date.fromisoformat(text[:10]).isoformat()` statement in
`_today_from_now`.
