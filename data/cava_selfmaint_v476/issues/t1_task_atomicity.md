# doc_ingest _HTMLBlocks.handle_data skip title leak

In `src/atomzero/doc_ingest.py`, `_HTMLBlocks.handle_data()` checks `self._in_title` before `self._skip`, so text of skipped tags (script/style/noscript/svg) nested inside `<title>` is appended to the document title (e.g. title 'Goodevil()End').

Skipped-tag text must never leak into the title even inside `<title>`; plain titles/entities, body skip regions, headings/sections and inline markup extraction stay unchanged.
