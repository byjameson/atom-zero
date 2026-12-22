# calibrate._as_score leaks OverflowError on huge integers

In `src/atomzero/calibrate.py`, `_as_score` calls `float(value)` and catches only `(TypeError, ValueError)`, so `10**400` or `-(10**400)` leaks `OverflowError: int too large to convert to float` through `fit_isotonic`, `predict`, `metrics`, `threshold_report`, `recommend_threshold` and `calibrate`.

`_as_score` must catch `OverflowError` alongside `(TypeError, ValueError)` and raise the existing `ValueError` for invalid scores, preserving valid numeric/string and non-finite behavior.
