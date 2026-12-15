# WeeklyReportArchive.list orders exported_at by UTC instant

Sort entries for order='newest' and order='oldest' by the UTC instant parsed from exported_at: normalize trailing Z/z, accept offsets and fractional seconds, treat naive values as UTC, and map missing/invalid values before valid ones. Keep the largest order by size and canonical naive timestamps working. Replace only the return str(entry.get('exported_at', '')) statement in the list sort_key.
