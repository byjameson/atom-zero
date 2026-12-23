# jobs.JobReceipt.validate output hash trailing newline

In `src/atomzero/jobs.py`, HEX64_RE.match accepts a 64-hex output hash followed by a trailing newline, so validate() returns [] for malformed receipts.

Use `HEX64_RE.fullmatch(value.lower())` on the output hash check.
