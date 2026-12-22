# weekly_reports.WeeklyReportArchive.__init__ leaks OverflowError for infinite max_entries

In `src/atomzero/weekly_reports.py`, `WeeklyReportArchive.__init__` catches `(TypeError, ValueError)` around the `int(max_entries)` clamp, but `float("inf")`/`float("-inf")` raise `OverflowError` from `int()`, crashing archive construction instead of falling back to the documented default 50.

`WeeklyReportArchive.__init__` must catch `OverflowError` together with `TypeError`/`ValueError` and use default 50, preserving valid clamping 1..500, huge-int clamp to 500, other invalid fallbacks, and record/list/count behavior.
