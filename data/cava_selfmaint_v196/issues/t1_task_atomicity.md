# extract_timeline(source=...) only scans the first 5000 global chunks

In `src/atomzero/timeline.py`, `extract_timeline` builds events from
`docs.chunks(5000)` and applies the `source` filter after that capped scan.
`DocMemory.chunks(limit)` caps at 5000 rows, so any source indexed after the
first 5000 chunks is never seen: `extract_timeline(docs, source="target.txt")`
raises `SourceNotFound` even though the source exists, and unfiltered
timelines silently miss dated sentences in later chunks.

When `source` is supplied, scan source-specific evidence (supplement
`docs.source_evidence(source, limit=50)` with matching rows from
`docs.chunks(5000)`, deduped by source/page/section/chunk) so a source indexed
after the generic page still yields its dated events, while genuinely
missing sources still raise `SourceNotFound` and short-source behavior is
unchanged.
