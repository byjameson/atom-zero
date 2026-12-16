# briefing.build_briefing formats aware `now` in its written offset instead of host-local time

`build_briefing` in `src/atomzero/briefing.py` builds its `generated` stamp with
`now.strftime("%Y-%m-%d %H:%M")` whenever `now` is a `datetime`. For a
timezone-aware `datetime`, that formats the written wall clock in its own UTC
offset instead of converting to the host-local timezone. Equivalent instants
written as `-12:00`, UTC and `+03:00` therefore produce three different
`generated` stamps, and the `generated` stamp can even disagree with the local
calendar date already computed by `_today_from_now(now)` and used for overdue
and due-soon filtering. The sibling view stamps in this module already convert
aware datetimes with `astimezone()`.

In `build_briefing`, replace only the `stamp` assignment statement (the
three-line `stamp = (now.strftime("%Y-%m-%d %H:%M") if isinstance(now,
datetime) else str(now or time.strftime("%Y-%m-%d %H:%M")))` expression) so
that an aware `datetime` is converted with `now.astimezone()` before
formatting `%Y-%m-%d %H:%M`. Preserve naive datetimes, explicit string `now`
values, the `time.strftime` fallback, and all other brief fields, filtering,
sorting and text output.
