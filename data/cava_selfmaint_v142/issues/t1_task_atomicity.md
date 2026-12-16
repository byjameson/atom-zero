# markdown leaks UnicodeDecodeError for a non-UTF-8 report file

`WeeklyReportArchive.markdown` in `src/atomzero/weekly_reports.py` reads the
indexed report file with `read_text(encoding="utf-8-sig")` and only converts
`OSError` into `WeeklyReportError`. A report file that is not valid UTF-8 (for
example a file saved as UTF-16 or a binary export) makes the read raise
`UnicodeDecodeError`, which escapes as an internal traceback instead of the
module's own error.

Replace the selected `try/except` statement so a decoding failure is reported
as `WeeklyReportError` with the same message, while a UTF-8 report keeps
returning `(entry, text)` unchanged.
