# weekly_reports.WeeklyReportArchive.verify missing SHA-256 bypass

In `src/atomzero/weekly_reports.py`, `if stored_sha and actual_sha != stored_sha` skips the hash check when `sha256` is missing, null or empty. A recorded report whose `sha256` is removed verifies as `ok: True`, `status: "ok"`, `problems: []`, while `repair()` reports `repaired`.

Flag a missing stored hash as a mismatch: `if not stored_sha or actual_sha != stored_sha:` append `hash_mismatch`.
