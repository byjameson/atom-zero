# V49-T1 WeeklyReportArchive.delete keeps the entry when saving fails

Repair the `self._save()` call inside `WeeklyReportArchive.delete` in
`src/atomzero/weekly_reports.py` (`find:self._save()` scoped to `delete`).

## Current defect

`delete` removes the matching entry from `self.reports` and then saves. If
saving raises, the entry is lost from memory while the file on disk still has
it.

## Required behavior

- When `_save()` raises, `self.reports` is restored to the on-disk state
  (`self._reload()`) before the original exception propagates.
- Success path unchanged: the entry is removed and returned; a missing id
  still raises.
- Replace only the `self._save()` call with a try/except that reloads and
  re-raises. Do not change other methods.

Run `python -m pytest tests/test_cava_v49_t1.py -q`.
