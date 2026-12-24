# briefing.due_soon_tasks non-finite days overflow

In `src/atomzero/briefing.py`, `due_soon_tasks()` converts days via `int(days)` inside `except (TypeError, ValueError)`; non-finite floats (+/-inf or JSON 1e400) raise OverflowError and crash instead of falling back to 7 days like nan/malformed strings.

`due_soon_tasks()` must treat non-finite `days` as invalid and fall back to 7; valid/clamped days, nan/bad/None fallback, open-task status filtering, today handling and empty sessions stay unchanged.
