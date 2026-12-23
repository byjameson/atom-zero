# calibrate.threshold_report bool threshold coercion

In `src/atomzero/calibrate.py`, float(True)/float(False) succeeds, so boolean thresholds silently run with threshold 1.0/0.0 instead of raising ValueError like recommend_threshold.

Reject `isinstance(threshold, bool)` with `ValueError` before the `float()` conversion.
