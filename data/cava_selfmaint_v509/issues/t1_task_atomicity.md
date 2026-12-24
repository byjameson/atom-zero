# contradictions.compare_sources nonfinite max_claims

In `src/atomzero/contradictions.py`, `compare_sources()` converts max_claims with int(max_claims) but catches only (TypeError, ValueError); float inf/-inf and Decimal Infinity raise raw OverflowError instead of falling back to 200.

Non-finite max_claims values (float inf/-inf, overflowing floats, Decimal Infinity/-Infinity) must fall back to 200 and return the normal report; finite values clamp as before and invalid types still fall back.
