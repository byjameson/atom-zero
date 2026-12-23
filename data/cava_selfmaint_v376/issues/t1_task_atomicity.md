# weekly_reports.WeeklyReportArchive.compare non-finite metric overflow

In `src/atomzero/weekly_reports.py`, int(entry.get(key, 0) or 0) raises OverflowError for persisted float('inf')/float('-inf') metrics because the except tuple omits OverflowError.

Add `OverflowError` to the `number()` helper's conversion `except` tuple.
