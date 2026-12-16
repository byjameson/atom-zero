# WeeklyReportArchive.list largest order ties by UTC instant

`WeeklyReportArchive.list` in `src/atomzero/weekly_reports.py` sorts
`order="largest"` entries by `(size_bytes, str(exported_at))`. Equal-size
entries therefore tie-break lexically on the raw timestamp string instead of
by UTC instant, so valid ISO timestamps with offsets, trailing Z/z or
fractional seconds sort in the wrong order.

In `WeeklyReportArchive.list`'s `sort_key`, when `order == "largest"`, parse
`exported_at` as a full ISO datetime after normalizing trailing Z/z to
`+00:00`, accept offsets and fractional seconds, treat naive values as UTC,
map missing/invalid values before valid timestamps (`-inf`), and return
`(size, moment.timestamp())`. Keep `size_bytes` as the primary descending key
and return `(size, float("-inf"))` for invalid timestamps. Replace only the
`return (size, str(entry.get("exported_at", "")))` statement in the `largest`
branch.
