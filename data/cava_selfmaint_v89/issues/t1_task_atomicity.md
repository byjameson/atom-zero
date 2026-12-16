# briefing.task_tag_audit_view generated stamp ignores aware offsets

`task_tag_audit_view` in `src/atomzero/briefing.py` formats its `stamp` with
`now.strftime("%Y-%m-%d %H:%M")` whenever `now` is a datetime. For a
timezone-aware datetime this prints the wall clock in the datetime's own
offset instead of converting the instant to host-local time, so equivalent
instants with different offsets produce different `generated` stamps.

In `task_tag_audit_view`, when `now` is an aware datetime, convert it with
`astimezone()` before formatting the existing `%Y-%m-%d %H:%M` stamp; keep
naive datetimes, explicit string `now` values and the default
`time.strftime` path unchanged. Replace only the `stamp = (...)`
assignment statement in `task_tag_audit_view`.
