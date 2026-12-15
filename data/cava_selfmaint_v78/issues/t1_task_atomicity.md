# WeeklyReportArchive._keep_split keeps newest exported_at entries by UTC instant

`WeeklyReportArchive._keep_split` in `src/atomzero/weekly_reports.py` sorts
stored reports by raw `exported_at` strings, so offset, trailing-Z, and
fractional ISO timestamps select the wrong entries for `keep(limit)` and
`keep_preview(limit)`.

Sort reports for retention by the UTC instant parsed from `exported_at`:
normalize trailing Z/z, accept offsets and fractional seconds, treat naive
values as UTC, and map missing or invalid values before valid ones so they are
removed first. Keep canonical naive timestamps and the `(kept, removed)` return
shape working. Replace only the `ordered = sorted(...)` statement in
`_keep_split`; do not change `list`, `keep`, `keep_preview`, or other methods.
