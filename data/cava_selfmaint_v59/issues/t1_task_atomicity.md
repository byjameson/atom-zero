# KnowledgeGapStore._resolve save failure leaves resolved gap in memory

With gaps._save replaced by a function that raises OSError, gaps.mark_known(gap_id, 'doc') raises and gaps.items equals its pre-call value. Reload from disk (self._reload()) and re-raise; do not swallow. Replace only the self._save() call in _resolve; keep deep-copied return and fields update.
