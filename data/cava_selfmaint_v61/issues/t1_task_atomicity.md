# ResearchQueue.recover_stale_running save failure leaves items approved in memory

With queue._save replaced by a function that raises OSError, queue.recover_stale_running(60) raises and queue.items equals its pre-call value. Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the self._save() call in recover_stale_running; preserve return list behavior.
