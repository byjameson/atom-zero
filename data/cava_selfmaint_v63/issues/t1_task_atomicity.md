# WeeklyReportArchive.repair save failure leaves repaired metadata in memory

With archive._save replaced by a function that raises OSError, archive.repair() raises and archive.reports equals its pre-call value. Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the self._save() call in repair; keep the returned summary and entries on success.
