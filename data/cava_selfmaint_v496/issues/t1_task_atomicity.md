# doc_memory.DocMemory.add_blocks_result non-finite page

In `src/atomzero/doc_memory.py`, `add_blocks_result()` converts `page` with `int(page)` while only catching `(TypeError, ValueError)`; non-finite floats or Decimal Infinity raise OverflowError and abort the transaction instead of treating the page as missing.

Non-finite `page` values (float inf/-inf/nan, Decimal Infinity/NaN, and string forms such as 'inf'/'nan') must be treated as `page=None` and stored; booleans and ordinary numeric strings keep existing int conversion; out-of-range integers like 10**30 must still raise sqlite3.OverflowError with the transaction rolled back; block/row behavior stays unchanged.
