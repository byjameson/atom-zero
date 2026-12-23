# doc_memory.DocMemory.stats distinct source count

In `src/atomzero/doc_memory.py`, `stats()` reports `"sources": len(self.sources())`. Appending a second title for the same source with `add_text(..., replace=False)` reports 2 sources while `integrity()["sources"]` is 1 and `sources()` has 2 title rows.

Count distinct sources in SQL: `SELECT COUNT(DISTINCT source) FROM docs`.
