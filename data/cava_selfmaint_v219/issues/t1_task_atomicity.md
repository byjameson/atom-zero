# research_queue._clean_pages accepts non-integer page counts

In `src/atomzero/research_queue.py`, `_clean_pages` uses `int(pages)`, so
`True -> 1`, `1.9 -> 1`, `2.0 -> 2`, `"2" -> 2`, `" 3 " -> 3`, and `5.0 -> 5`
are silently accepted and stored as `max_pages` instead of rejecting
non-integer page counts.

`_clean_pages` must accept only actual `int` values in `1..5` and reject
bools, floats, numeric strings, `None`/others with `ResearchQueueError`
without writing a queue item, while preserving valid integer pages and range
errors.
