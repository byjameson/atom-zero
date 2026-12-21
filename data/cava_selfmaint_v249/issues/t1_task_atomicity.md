# JEPAReranker.__init__ coerces invalid lexical_weight values

In `src/atomzero/jepa_rerank.py`, `JEPAReranker.__init__` validates
`lexical_weight` via `0.0 <= float(lexical_weight) <= 1.0`: booleans coerce
(`True -> 1.0`, `False -> 0.0`), numeric strings such as `"0.5"` are accepted,
and non-numeric containers raise raw `TypeError` instead of `ValueError`.

`JEPAReranker.__init__` must accept `lexical_weight` only as `None` or a
non-bool finite numeric value in `[0,1]`, raising `ValueError` for booleans,
strings, non-numeric objects, non-finite values and out-of-range values, while
preserving valid weights and other constructor checks.
