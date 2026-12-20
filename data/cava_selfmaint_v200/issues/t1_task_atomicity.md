# calibrate treats explicit falsy mappings as absent

In `src/atomzero/calibrate.py`, `metrics` (line 153), `threshold_report`
(line 195), and `recommend_threshold` (line 219) each start with
`mapping = mapping or fit_isotonic(scores, labels)`. An explicit `{}` (or
any falsy non-dict mapping such as `[]`, `""`, `0`, `set()`) is treated as
if the argument were omitted and a default map is fitted, instead of
reaching `predict()`'s malformed-mapping `ValueError`.

Replace the three `mapping = mapping or fit_isotonic(scores, labels)`
statements with `if mapping is None: mapping = fit_isotonic(scores, labels)`
so only `mapping=None` (or omitted) fits a default map, while explicit
falsy/malformed mappings raise `ValueError` and valid explicit mappings and
malformed non-empty mapping rejection stay intact.
