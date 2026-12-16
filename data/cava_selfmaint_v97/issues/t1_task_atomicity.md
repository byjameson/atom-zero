# briefing build_weekly_review generated stamp ignores aware datetime offsets

`build_weekly_review` in `src/atomzero/briefing.py` computes its review window
anchor with host-local conversion for a timezone-aware `now`, but its
`generated` stamp is still built with `now.strftime("%Y-%m-%d %H:%M")` whenever
`now` is a `datetime`. For an aware datetime this formats the wall clock in the
datetime's own written offset instead of converting the instant to host-local
time, so equivalent instants written as `-12:00`, UTC and `+03:00` produce three
different `generated` stamps and the title stamp can disagree with the
already-localized `anchor` used for recent-task and source cutoffs.

In `build_weekly_review` replace only the `stamp = (...)` assignment statement
(the three-line expression `stamp = (now.strftime("%Y-%m-%d %H:%M") if
isinstance(now, datetime) else str(now or time.strftime("%Y-%m-%d %H:%M")))`)
so that an aware `datetime` is converted with `now.astimezone()` before
formatting `%Y-%m-%d %H:%M`. Preserve naive datetimes, explicit string `now`
values, the `time.strftime` fallback, the `days` clamping fallback, and all
other weekly review fields, filtering, sorting and text output.
