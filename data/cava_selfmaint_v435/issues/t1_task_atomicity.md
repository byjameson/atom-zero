# weekly_reports.verify non-finite size overflow

In `src/atomzero/weekly_reports.py`, `WeeklyReportArchive.verify()` parses stored `size_bytes` with `int(stored_size)` inside `except (TypeError, ValueError)`; a persisted JSON `1e400`/`-1e400` loads as `float('inf')`/`float('-inf')` and `int()` raises `OverflowError`, escaping `verify()` instead of reporting a size mismatch.

Non-finite stored sizes must not raise: `verify()` treats them as invalid metadata and reports a `size_mismatch` failure while preserving actual size/hash, missing-file, hash-mismatch, empty index and valid-entry behavior.
