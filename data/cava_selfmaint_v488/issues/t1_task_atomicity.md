# doc_memory.format_citation invalid page values

In `src/atomzero/doc_memory.py`, `format_citation()` only excludes `None`/empty strings from the page suffix, so `False`, `True`, `0`, negative ints, non-numeric strings, non-ASCII digits, floats and objects render literally as `(p. False)`/`(p. 0)`/`(p. bad)` instead of being omitted.

Only positive integer pages (excluding bool) and ASCII decimal digit strings (whitespace-stripped, normalized to int) may render `(p. N)`; invalid page values (None, empty, bool, 0, negative, floats, non-ASCII digits, objects, non-digit strings) are omitted without raising; source_url precedence, section labels, other fields and input immutability stay unchanged.
