# WeeklyReportArchive.prune save failure drops entries from memory

With archive._save replaced by a function that raises OSError, archive.prune() raises and archive.reports equals its pre-call value. Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the self._save() call in prune; keep the removed count return.
