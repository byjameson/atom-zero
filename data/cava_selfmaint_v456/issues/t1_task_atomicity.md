# doc_memory.DocMemory.source_evidence non-finite limit/page

In `src/atomzero/doc_memory.py`, `DocMemory.source_evidence()` guards `int(limit)` and `int(page)` with `except (TypeError, ValueError)` only; non-finite floats (inf/-inf) raise OverflowError instead of the documented ValueError('limit/page must be an integer'), escaping source_evidence.

Non-finite limit/page must raise the documented ValueError ('limit/page must be an integer') and never OverflowError; nan/bad strings/types, page bounds, valid evidence queries, integral float coercion, limit clamping and source validation stay unchanged.
