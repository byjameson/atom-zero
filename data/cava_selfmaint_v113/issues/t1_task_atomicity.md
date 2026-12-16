# entity_sources reports the capped source count as matched_chunks

`entity_sources` in `src/atomzero/knowledge_graph.py` scans up to 5000
indexed chunks for a literal case-insensitive entity match, stopping after
`limit` matching chunks have been appended to `sources`. It then reports
`"matched_chunks": len(sources)`. When more than `limit` chunks match the
entity, `sources` is intentionally capped at `limit` but `matched_chunks`
also becomes `limit`, underreporting the total number of matches. For example,
with five matching chunks and `limit=2`, the result reports
`matched_chunks == 2` even though five chunks matched.

Replace the selected return statement (base lines 285-291, selector needle
`"matched_chunks": len(sources),`) with statements that count every matching
chunk in `docs.chunks(5000)` using the same literal case-insensitive match as
the source scan, and return the same dict shape with `matched_chunks` set to
that total while `sources` remains capped at `limit`. Keep `entity`,
`sources`, `connections[:20]` and the `method` string unchanged, and preserve
the existing validation, limit clamp, snippet selection and graph
construction.
