# improvement._format_timestamp leaks OverflowError on extreme aware datetimes

In `src/atomzero/improvement.py`, `_format_timestamp` converts to UTC with `astimezone()`; extreme aware datetimes or ISO strings with extreme offsets raise OverflowError out of record_decision/record_gated_decision.

`_format_timestamp` must format supported values in canonical UTC Z form and raise ValueError (not OverflowError) for out-of-range aware datetimes/offset strings, leaving decision ledgers unchanged on failure.
