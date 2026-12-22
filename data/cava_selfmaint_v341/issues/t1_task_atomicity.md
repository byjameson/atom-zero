# doc_ingest._HTMLBlocks._flush inserts spurious spaces around inline tags

In `src/atomzero/doc_ingest.py`, _flush joins buffered text chunks with spaces so '<p>The code is <b>W-7781</b>.</p>' extracts as 'The code is W-7781 .' instead of 'The code is W-7781.'; same for code/a/em/strong inline elements.

_HTMLBlocks._flush must preserve source whitespace between buffered data chunks rather than inserting spaces, preserving block/heading/title/skip/entity/markdown behavior.
