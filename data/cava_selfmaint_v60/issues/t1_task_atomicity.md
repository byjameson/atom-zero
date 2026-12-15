# KnowledgeGapStore.dismiss save failure leaves dismissed gap in memory

With gaps._save replaced by a function that raises OSError, gaps.dismiss(gap_id) raises and gaps.items equals its pre-call value. Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the self._save() call in dismiss; keep deep-copied return.
