# ResearchQueue.run_approved fetcher-error save rolls back on save failure

When the fetcher raises and the second self._save() raises OSError, queue.run_approved(object(), fetcher=failing_fetcher) must raise and queue.items must equal the reloaded disk state (status running, error empty). Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the error-path self._save() call in run_approved.
