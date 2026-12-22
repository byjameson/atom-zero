# jobs.JobSpec.validate accepts 64-hex input hashes with trailing newline

In `src/atomzero/jobs.py`, `JobSpec.validate` checks `HEX64_RE.match(value.lower())` where `HEX64_RE` uses `^...$`; Python's `$` matches before a final newline, so `"a"*64 + "\n"` and `"A"*64 + "\n"` are accepted and `verify_receipt` reports ok for a malformed spec.

`JobSpec.validate` must use `HEX64_RE.fullmatch(value.lower())` so only exactly 64 hex characters are accepted (case-insensitive as before), while preserving unsafe path/duplicate output rejection and valid spec behavior.
