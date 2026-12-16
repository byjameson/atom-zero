# temporal.parse_date aware datetime uses written-offset date instead of local date

`parse_date` in `src/atomzero/temporal.py` returns `value.date()` for any
`datetime` input. For a timezone-aware datetime this uses the wall date of the
datetime's own offset instead of converting the instant to the host-local
calendar date, so equivalent instants with different offsets can return
different dates. The ISO string branch already normalizes aware values with
`astimezone()`.

In `parse_date`, when `value` is a `datetime` instance with `tzinfo` set,
convert the instant to host-local time with `value.astimezone()` before
returning `value.date()`; keep naive datetime behavior unchanged. Keep `date`
instances and ISO date/datetime strings, including invalid-value `ValueError`
behavior, unchanged. Replace only the `return value.date()` statement in
`parse_date`.
