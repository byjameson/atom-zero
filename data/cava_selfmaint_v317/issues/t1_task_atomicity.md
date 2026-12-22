# KnowledgeGapStore.stats status='total' overwrites aggregate total

In `src/atomzero/knowledge_gaps.py`, `stats()` expands status counts into the returned dict and a persisted gap with status `"total"` overwrites the aggregate `total` key: statuses `["total", "pending", "pending"]` return `{"total": 1, "pending": 2}` instead of `{"total": 3, "pending": 2}`.

`stats()` must keep the aggregate `total` field as the number of stored gaps; status expansion must not overwrite `total` (reserve/skip `"total"` status key or reapply aggregate), preserving all normal status counts.
