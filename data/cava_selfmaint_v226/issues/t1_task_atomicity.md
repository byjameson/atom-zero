# adapter_candidates.promote_candidate ignores key-copy gate thresholds

In `src/atomzero/adapter_candidates.py`, `promote_candidate` only checks
`min_exact_match`/`adapter_exact_match` with raw float comparison and ignores
`min_key_copy_rate`/`adapter_key_copy_rate`. NaN/Infinity/out-of-range exact
rates, NaN thresholds, missing key-copy rates, and key-copy rates below
threshold still promote an adapter and write the active registry.

`promote_candidate` must validate both exact-match and key-copy rate
thresholds/values as finite numbers in `[0,1]`, rejecting non-finite/
out-of-range/missing/below-threshold values with `ValueError` without writing
the active registry, while preserving optional thresholds, boundary equality,
existing gate checks, and valid promotion records.
