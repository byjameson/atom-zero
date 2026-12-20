# WeeklyReportArchive._load silently drops malformed entries

In `src/atomzero/weekly_reports.py`, `WeeklyReportArchive._load` finishes with
`return [item for item in data if isinstance(item, dict)]`. Non-object entries
in the report index list (or inside `{"reports": [...]}`) are silently dropped
instead of raising `WeeklyReportError`, so a corrupt index is accepted and
loses entries on the next save.

`WeeklyReportArchive._load` must reject any non-object entry in the index list
with `WeeklyReportError` (without modifying the file) while preserving loading
of valid object entries, BOM/object-shape tolerance, empty/missing index
handling, and invalid-JSON rejection.
