# claims.link_evidence clamps non-finite min_coverage instead of fallback

In `src/atomzero/claims.py`, `link_evidence` computes
`float(min_coverage)` without a finiteness check. `NaN`/`Infinity` pass the
`except` clause, and clamping turns `NaN`/+Inf into threshold `1.0` and -Inf
into `0.0`, silently flipping evidence status instead of using
`DEFAULT_MIN_COVERAGE`.

`link_evidence` must fall back to `DEFAULT_MIN_COVERAGE` for non-finite
`min_coverage` values (NaN/Infinity) while preserving valid finite threshold
clamping and supported/weak/unsupported behavior.
