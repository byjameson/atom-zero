# jepa.fit_linear_map ridge invalid values

In `src/atomzero/jepa.py`, fit_linear_map accepts NaN/Inf/bool/string/None ridge values, returning non-finite maps or leaking TypeError instead of ValueError.

Require ridge to be a finite non-negative real number excluding bool; raise ValueError for NaN, Inf, bool, strings, None and negative values; preserve 0.0 and positive ridge fitting results.
