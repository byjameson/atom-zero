# find_by_content_sha accepts 64-character non-hex digests and misses uppercase hex

In `src/atomzero/doc_memory.py`, `DocMemory.find_by_content_sha` validates
only `len(sha) != 64` despite its docstring/error message promising a
"64-character hex digest". Strings like `"g"*64`, `"0"*63+"z"`, `"G"*64`,
or `"!"*64` silently return `[]` instead of raising `ValueError`, and valid
uppercase hex digests return `[]` because stored hashes are lowercase.

Normalize with `strip().lower()` and reject anything not matching 64
lowercase hex characters with
`ValueError("sha must be a 64-character hex digest")`, matching valid hex
digests case-insensitively while preserving unknown-digest empty results and
`exclude_source` behavior.
