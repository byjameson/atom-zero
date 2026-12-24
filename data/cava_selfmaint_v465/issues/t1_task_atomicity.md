# doc_memory.DocMemory.chunks non-finite limit overflow

In `src/atomzero/doc_memory.py`, `DocMemory.chunks()` converts `int(limit)` under `except (TypeError, ValueError)` only; inf/-inf raise OverflowError instead of falling back to limit=500 like invalid strings/None/nan.

Non-finite limit must return the chunks list (same as the limit=500 fallback) and never OverflowError; bad strings/None/nan, clamping to 1..5000, provenance, entry shape and empty memory behavior stay unchanged.
