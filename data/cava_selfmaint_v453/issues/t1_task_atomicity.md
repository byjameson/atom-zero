# adapter_candidates._number huge metric overflow

In `src/atomzero/adapter_candidates.py`, `_number()` passes any `(int, float)` to `float(value)` without guarding OverflowError; a huge integer metric (e.g. `10**400`) raises raw `OverflowError` that escapes `evaluate_candidate()` instead of the documented `ValueError` and `status='invalid'` block.

Huge positive/negative integer metrics must raise the documented `ValueError` ('must be finite and non-negative') so `evaluate_candidate()` returns the invalid result with an `invalid_comparison` reason; normal numbers, non-finite/negative/bool/type rejections and valid comparisons stay unchanged.
