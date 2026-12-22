# chat_human._parse_due leaks OverflowError/ValueError on huge day offsets

In `src/atomzero/chat_human.py`, `_parse_due` catches only ValueError from `date.fromisoformat`; for an `"in N days"` / `"N days"` value with huge N (e.g. `9999999999` or a 5000-digit number), `int()`/`timedelta` arithmetic raises `OverflowError`/`ValueError`, leaking through `reschedule_task` and chat add/reschedule instead of returning `""` for an unparseable due date.

`_parse_due` must wrap the int conversion/timedelta arithmetic in `try/except (OverflowError, ValueError): return ""`, preserving today/tomorrow/ISO/valid in-N-days parsing, documented `ValueError("due date must be ...")` from `reschedule_task` on unparseable due dates, and graceful chat due-date parse error replies.
