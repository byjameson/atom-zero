# doc_memory.dedupe_hits keeps identical stopword-only chunks and ignores limit <= 0

In `src/atomzero/doc_memory.py`, `dedupe_hits` checks duplicates with
`_query_terms(chunk)`. For chunks containing only stopwords (for example
"the and of"), the word set is empty so duplicate checks are skipped and
every identical copy is returned. The `limit` check happens only after
appending a hit, so `limit=0` or a negative limit still returns one hit
instead of an empty list.

Suppress identical chunks after whitespace/case normalization even when they
contain only stopwords, keep distinct chunks, and return `[]` for
`limit <= 0`, while preserving near-duplicate suppression, ordering,
positive/None-limit behavior, and empty input.
