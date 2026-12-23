# research_queue._page_row non-finite/bool/negative chunks

In `src/atomzero/research_queue.py`, `_page_row()` converts a fetcher page's `chunks` value with `int()` inside `except (TypeError, ValueError)`. A page carrying `float('inf')`, `-inf` or JSON `1e400` (loaded as `inf`) raises `OverflowError`, escaping `run_approved()` before the item is saved; booleans become 1 and negative counts are stored negative.

`_page_row()` must normalize `chunks` to a non-negative integer: non-finite numbers (inf/-inf/NaN), booleans and non-numeric values count as 0, negative counts clamp to 0, valid counts keep their current conversion, and page source/title/preview handling is unchanged.
