# DocMemory.search(kind="document") starves documents behind teacher notes

In `src/atomzero/doc_memory.py`, `DocMemory.search` pushes the `kind` filter
into the SQL query for every kind except `"document"`:
`if kind and kind != "document": ...`. With `kind="document"`, the FTS query
fills its candidate window with teacher notes, and the later post-filter
`allowed()` removes them, so an indexed document is never returned. The
existing test only uses two matching chunks and misses the starvation; when
many higher-ranked teacher notes fill the candidate window, a real document
disappears even though it is present and matches.

Apply the document-kind filter in SQL before the FTS candidate limit so
`kind="document"` returns the document even when many teacher notes match,
while preserving teacher-kind filtering and legacy documents without
`doc_meta` entries being treated as documents.
