# ResearchQueue.run_approved done save rolls back on save failure

When the fetcher returns [] and the final self._save() raises OSError, queue.run_approved(object(), fetcher=empty_fetcher) must raise and queue.items must equal the reloaded disk state (status running, error empty). Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the final self._save() call in run_approved.
