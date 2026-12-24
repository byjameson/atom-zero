# doc_ingest._HTMLBlocks.finish unclosed heading

In `src/atomzero/doc_ingest.py`, `_HTMLBlocks.finish()` flushes only the paragraph buffer and ignores `_heading_parts`; an unclosed heading at EOF is dropped, so heading-only HTML raises DocumentExtractError.

At EOF an unclosed heading must be normalized and committed as `_section` (heading-only HTML yields a block with text/section and extracts without DocumentExtractError); closed headings, paragraphs, titles, skipped elements, whitespace-only/empty inputs and trailing-heading behavior stay unchanged.
