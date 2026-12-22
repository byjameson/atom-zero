# reliability._format_timestamp leaks OverflowError on extreme aware datetimes

In `src/atomzero/reliability.py`, `_format_timestamp` calls astimezone(timezone.utc) without catching overflow, so extreme aware datetime/offset strings leak OverflowError instead of ValueError.

`_format_timestamp` must raise ValueError (not OverflowError) when an aware datetime or offset ISO string overflows UTC conversion, while preserving canonical UTC Z formatting and leaving add_observation ledgers unchanged on failure.
