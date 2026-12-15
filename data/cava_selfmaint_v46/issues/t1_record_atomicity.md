# V46-T1 record keeps a phantom entry when saving fails

Repair the `self._save()` call inside `WeeklyReportArchive.record` in
`src/atomzero/weekly_reports.py` (`find:self._save()` scoped to `record`).

## Current defect

The entry is inserted into `self.reports` before `_save()`; if `_save()`
raises (disk full, permission error), the exception propagates but the
in-memory list still holds the new entry while the file is unchanged.

## Required behavior

- When `_save()` raises, `self.reports` is restored to the on-disk state
  (reload) before the exception propagates.
- The success path is unchanged: persisted entry, id reuse for the same path,
  `max_entries` trimming.
- Replace only the `self._save()` call with a bounded try/except that reloads
  and re-raises. Do not change the insertion, trimming, id logic or other
  methods.

Run `python -m pytest tests/test_cava_v46_t1.py -q`.
