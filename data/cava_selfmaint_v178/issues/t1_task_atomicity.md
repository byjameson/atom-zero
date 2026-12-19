# negative sign dropped for numbers and measures in contradictions

`_numbers_and_measures` in `src/atomzero/contradictions.py` matches
`MEASURE_RE` from the first digit, so a leading minus sign is never captured.
`-5%` and `5%` both become `percent:5`, and `-1,500 dollars` and `1,500
dollars` both become `1500`; `compare_sources` therefore reports no
`numeric_mismatch` for them.

Preserve a leading minus sign (`-` or Unicode minus, optionally after a
currency symbol) when extracting numbers and measures so opposite-sign values
conflict, while dates, ranges, and identifiers such as `W-7781` or `3-5` stay
unchanged.
