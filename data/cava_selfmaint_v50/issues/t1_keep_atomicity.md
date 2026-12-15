# V50-T1 WeeklyReportArchive.keep loses entries when saving fails

Repair the `self._save()` call inside `WeeklyReportArchive.keep` in
`src/atomzero/weekly_reports.py` (`find:self._save()` scoped to `keep`).

## Current defect

`keep` replaces `self.reports` with the newest entries and then saves. If
saving raises, the removed entries are lost from memory while the file on disk
still has them.

## Required behavior

- When `_save()` raises, `self.reports` is restored to the on-disk state
  (`self._reload()`) before the original exception propagates.
- Success path unchanged: older entries are removed and the count is returned.
- Replace only the `self._save()` call with a try/except that reloads and
  re-raises. Do not change other methods.

Run `python -m pytest tests/test_cava_v50_t1.py -q`.
