# extract_claims only scans the capped first 5000 chunks

In `src/atomzero/contradictions.py`, `extract_claims` builds `chunks` from
`docs.chunks(5000)` and filters by `source` afterwards. `DocMemory.chunks`
caps at the first 5000 rows ordered by rowid, so a source indexed after 5000
other chunks raises `ValueError("source not found: <source>")` even though
the source exists; `compare_sources(..., against=late_source)` also fails
through this call.

For `extract_claims(docs, source)`, fetch source-specific evidence via
`docs.source_evidence(source, limit=50)["data"]` first and supplement it with
matching rows still present in `docs.chunks(5000)`, deduped by
(source, page, section, chunk), preserving the old scan path for fake stores
without `source_evidence`, missing-source error, and short-source behavior.
