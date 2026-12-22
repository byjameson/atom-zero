# web_research.html_to_text drops buffered EOF data (no parser close)

In `src/atomzero/web_research.py`, html_to_text feeds HTMLParser but never closes it; buffered trailing data or a title ending in an incomplete character reference at EOF is silently dropped instead of being flushed.

html_to_text must call parser.close() after parser.feed(...) so EOF buffered data is flushed, preserving title/body extraction, entities, skipped elements, block joining, whitespace and empty/complete HTML behavior.
