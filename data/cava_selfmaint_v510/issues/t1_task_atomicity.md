# weekly_reports.WeeklyReportArchive.list nonfinite limit

In `src/atomzero/weekly_reports.py`, `WeeklyReportArchive.list()` clamps limit with int(limit) but catches only (TypeError, ValueError); float inf/-inf and Decimal Infinity raise raw OverflowError instead of falling back to 10.

Non-finite limit values must fall back to 10 and return filtered reports; finite limits clamp to 1..100 and query/order/tag listing behavior stays unchanged.
