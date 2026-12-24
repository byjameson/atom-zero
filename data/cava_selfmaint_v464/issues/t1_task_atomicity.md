# adapter_candidates._exact_match_rate huge-int overflow

In `src/atomzero/adapter_candidates.py`, `_exact_match_rate()` calls `float(value)` unguarded; a huge integer rate (10**400) raises OverflowError, escaping `evaluate_candidate()` instead of returning None for an unusable optional rate.

Huge positive/negative integer exact_match values (direct and `{'rate': ...}` form) must return None and never OverflowError through evaluate_candidate (baseline/adapter/models); valid rates, thresholds, invalid/bool/string/non-finite/out-of-range None results and normal comparisons stay unchanged.
