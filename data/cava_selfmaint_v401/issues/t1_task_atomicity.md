# weekly_reports._next_id oversized stored report ids

In `src/atomzero/weekly_reports.py`, `WeeklyReportArchive._next_id()` converts stored `w<N>` ids with `int()` without protection. A persisted index entry whose id is `w` plus more than Python's 4300-digit integer-string limit makes `int()` raise `ValueError`, so `record()` cannot allocate an id for a new report path and crashes.

`WeeklyReportArchive._next_id()` must ignore numeric ids whose digits overflow/are unusable just like other non-matching ids, so `record()` allocates the next id from valid `w<N>` entries; valid ids keep the existing 4-digit formatting behavior.
