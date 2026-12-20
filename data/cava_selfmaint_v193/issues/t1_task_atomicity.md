# Markdown heading-only documents lose their section and leak raw heading markup

In `src/atomzero/doc_ingest.py`, `_markdown_blocks` parses heading lines into
`section` and omits them from `current`, so a heading-only Markdown document
produces no normal blocks. The fallback then calls `_block(text)` on the raw
original input with no `section`, returning `{'text': '# Only heading',
'section': ''}` instead of a clean block carrying the heading text and
section. HTML and DOCX heading-only documents already return
`text='Only heading', section='Only heading'`.

When Markdown extraction produced no blocks but a heading section was seen,
emit a block from the final heading text with that heading as its section
(without raw `#` markup) before the plain raw fallback, so heading-only
Markdown matches HTML/DOCX behavior. Preserve heading-plus-body and plain
Markdown extraction.
