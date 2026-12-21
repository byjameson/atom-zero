# evaluation.load_archive splits on Unicode line separators

In `src/atomzero/evaluation.py`, `load_archive` uses `splitlines()`, which
splits valid JSONL records containing U+2028/U+2029/U+0085 inside values or
keys and raises `ValueError: invalid JSON`.

`evaluation.load_archive` must split gate-archive JSONL records only on actual
LF newlines so U+2028/U+2029/U+0085 inside JSON strings and keys are preserved,
while keeping missing-file empty list, blank-line skipping, CRLF handling, and
malformed-JSON/non-object `ValueError` behavior.
