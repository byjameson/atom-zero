# JobReceipt.validate accepts spec_digest with trailing newline

In `src/atomzero/jobs.py`, `JobReceipt(spec_digest='a'*64 + '\n', ...).validate()` returns [] instead of `['spec_digest must be 64 lowercase hex chars']`; uppercase/mixed-hex digests with trailing newline pass too because `HEX64_RE.match` accepts a newline before end.

`JobReceipt.validate` must use `HEX64_RE.fullmatch(self.spec_digest.lower())` so a single trailing newline no longer satisfies the digest contract, preserving uppercase normalization and all other validations.
