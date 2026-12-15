# temporal.parse_date resolves offset/Z ISO datetime strings to the local calendar date

`parse_date` in `src/atomzero/temporal.py` calls `.date()` on the parsed ISO
datetime without converting aware values, so offset, trailing-Z, and
fractional timestamps resolve to the date written in their own offset instead
of the host-local calendar date.

In the ISO string branch, normalize trailing Z/z to `+00:00`, parse with
`datetime.fromisoformat`, convert aware values with `astimezone()`, and return
the host-local calendar date. Keep date-only strings, naive datetime strings,
and invalid-value `ValueError` behavior unchanged. Replace only the
`return datetime.fromisoformat(text.replace("Z", "+00:00")).date()` statement
in `parse_date`.
