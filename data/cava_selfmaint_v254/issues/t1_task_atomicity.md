# scoreboard.load_jsonl splits on Unicode line separators

In `src/atomzero/scoreboard.py`, `load_jsonl` uses
`read_text(...).splitlines()`, which splits on U+2028/U+2029/U+0085 inside a
valid JSON string or key and raises `ValueError: invalid JSON` or splits
records incorrectly.

`scoreboard.load_jsonl` must split JSONL records only on actual LF newlines
so U+2028/U+2029/U+0085 inside JSON strings and keys are preserved, while
keeping missing-file empty list, blank-line skipping, CRLF handling, and
malformed-JSON/non-object `ValueError` behavior.
