# adapter_candidates._key_copy_rate huge int overflow

In `src/atomzero/adapter_candidates.py`, `_key_copy_rate()` calls `float(value)` unguarded; a huge JSON integer metric (10**400) raises OverflowError out of evaluate_candidate instead of being treated as a missing optional rate (None).

Huge int rates (nested or flat, +/-) must return None without OverflowError; evaluate_candidate must treat them as missing rates and keep pass/fail/min_key_copy behavior; normal/invalid/malformed rate controls stay unchanged.
