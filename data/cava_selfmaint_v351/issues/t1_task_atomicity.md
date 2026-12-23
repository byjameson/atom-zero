# doc_ingest._HTMLBlocks.handle_starttag flushes inside skip regions

In `src/atomzero/doc_ingest.py`, doc_ingest._HTMLBlocks.handle_starttag increments the skip counter for script/style/noscript/svg but does not return, so nested headings, block tags or <br> inside skip regions flush the visible buffer and split surrounding text into multiple blocks.

handle_starttag must return immediately when entering or inside a skip region so nested skip content cannot flush or alter parser state, preserving visible text around inline skip regions, hidden skip text, headings, sections, block splitting and svg title isolation.
