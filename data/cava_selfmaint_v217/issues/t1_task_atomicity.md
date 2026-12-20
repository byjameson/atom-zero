# answerability._normalize_profile accepts non-finite profile values

In `src/atomzero/answerability.py`, `_normalize_profile` converts the
coefficients, intercept, and calibration x/y values with `float(...)` without
checking finiteness. JSON `NaN`/`Infinity` values are accepted, so
`load_profile` succeeds and `AnswerabilityGate` becomes enabled with reason
`ready` using corrupted probabilities.

`_normalize_profile` must reject non-finite coefficients, intercept, and
calibration x/y values with `ValueError` (making `load_profile` raise and
`AnswerabilityGate` report `invalid_profile`), while preserving valid
profiles, calibration ordering/length checks, prevalence/method validation,
and probability math.
