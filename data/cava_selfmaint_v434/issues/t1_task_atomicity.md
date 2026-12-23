# memory_extractor.MemoryExtractor max_items validation

In `src/atomzero/memory_extractor.py`, `MemoryExtractor.__init__()` blindly does `int(max_items)`: bools are accepted, fractional/negative/zero limits truncate or disable extraction, numeric strings are accepted, and `inf` raises `OverflowError` instead of `ValueError`.

`max_items` must be a positive non-bool integer (`ValueError` otherwise, including float/string/None/non-finite); valid positive limits, prompt formatting, `propose()` cap and direct `parse_proposals(max_items=...)` behavior stay unchanged.
