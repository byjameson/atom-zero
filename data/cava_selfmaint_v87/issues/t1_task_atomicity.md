# proactive._parse_due_date ignores offsets and trailing Z/z in due strings

`_parse_due_date` in `src/atomzero/proactive.py` parses string due dates with
`date.fromisoformat(text[:10])` before falling back to the full datetime
parser. For ISO datetime strings carrying numeric offsets or trailing `Z`/`z`,
this returns the written wall-clock date prefix instead of the host-local
calendar date that `_parse_datetime` already computes.

In `_parse_due_date`, parse the stripped string through `_parse_datetime(text)`
first and return `parsed.date()` when it yields a datetime, so aware strings
normalize to the host-local calendar date; keep date-only/naive parsing and
the existing invalid-string `None` behavior. Replace only the
`return date.fromisoformat(text[:10])` statement in `_parse_due_date`.
