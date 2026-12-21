# growth_report._load_jsonl splits on Unicode line separators

In `src/atomzero/growth_report.py`, `_load_jsonl` uses `raw.splitlines()`,
which splits on U+2028, U+2029 and U+0085 inside legal JSON string values,
corrupting each record and raising `ValueError: invalid JSON`.

`growth_report._load_jsonl` must split records only on actual newline
characters so valid Unicode line-separator characters inside JSON strings load
unchanged, while preserving blank-line skipping, CRLF handling, stdin BOM
handling and invalid-entry errors.
