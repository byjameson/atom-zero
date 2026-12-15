# KnowledgeGapStore.add save failure leaves phantom or updated gap in memory

With gaps._save replaced by a function that raises OSError, gaps.add('what is x') and a duplicate add both raise and gaps.items equals its pre-call value. Reload from disk (self._reload()) and re-raise; do not swallow. Both self._save() call sites in add must be wrapped; keep deep-copied returns.
