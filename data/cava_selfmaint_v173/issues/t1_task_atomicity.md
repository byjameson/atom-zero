# A source beyond the global chunk scan window is reported as not found

`extract_relations` in `src/atomzero/relations.py` scans only
`docs.chunks(5000)`, which `DocMemory.chunks` caps at the first 5000 indexed
chunks. When a `source` filter is requested and the source's chunks lie past
that window, `matched_source` stays false and the function raises
`SourceNotFound`, although the source exists and `DocMemory.source_evidence`
can return its chunks.

When a source is requested and the document store exposes `source_evidence`,
scan that source's evidence chunks; otherwise fall back to the existing
`docs.chunks(5000)` scan. An unknown source must still raise `SourceNotFound`.
