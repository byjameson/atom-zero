# adapter_candidates._load_examples splits on Unicode separators

In `src/atomzero/adapter_candidates.py`, `_load_examples` uses `splitlines()`,
splitting valid JSONL strings/keys containing U+2028/U+2029/U+0085 and raising
`ValueError: invalid JSON`.

`adapter_candidates._load_examples` (used by `load_examples`) must split JSONL
records only on actual LF newlines so U+2028/U+2029/U+0085 inside JSON strings
and keys are preserved for files and stdin, while keeping UTF-8 BOM handling,
blank-line skipping, CRLF/no-trailing-newline support, malformed-JSON/non-object
`ValueError`, and empty-file `[]`.
