# ResearchQueue.run_approved selection save rolls back on save failure

With queue._save replaced by a function that raises OSError, queue.run_approved(object()) must raise and queue.items must equal its pre-call value, and the fetcher must not be called. Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the first self._save() call (after the selection loop) in run_approved; keep the success path behavior.
