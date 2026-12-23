# weekly_reports.WeeklyReportArchive.repair non-finite size_bytes overflow

In `src/atomzero/weekly_reports.py`, `repair()` converts the stored size with `old_size = int(entry.get("size_bytes"))` inside try/except `(TypeError, ValueError)`. A persisted JSON index entry with the valid JSON number `1e400` (or `-1e400`) is loaded by Python's `json` as `float('inf')` / `float('-inf')`; `int()` raises `OverflowError`, which escapes `repair()` instead of being treated as absent old metadata.

Add `OverflowError` to the except tuple so non-finite stored sizes are treated as absent old metadata and the entry is repaired.
