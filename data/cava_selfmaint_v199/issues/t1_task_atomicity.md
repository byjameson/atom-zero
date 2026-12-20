# threshold_report reports a rounded threshold but evaluates acceptance with the exact float

In `src/atomzero/calibrate.py`, `threshold_report` evaluates acceptance with
the exact `threshold` float (line 198) but returns
`"threshold": round(float(threshold), 4)` (line 205). Applying the reported
threshold changes the accepted set, and `recommend_threshold` /
`calibrate_file` can emit a threshold that rejects rows counted as accepted
in the same report. Example: mapping `y=[0.0, 2/3]`, threshold `2/3` reports
`threshold=0.6667, accepted=1, true_positive=1`, but reapplying `0.6667`
accepts 0 rows; `recommend_threshold` similarly returns `0.8889` with
`accepted=10` while `0.8889` accepts only 1 row.

Return the exact threshold used for acceptance evaluation
(`float(threshold)` without 4-decimal rounding) so every reported threshold
(including via `recommend_threshold` and `calibrate_file`) reproduces the
report's `accepted`, `true_positive`, `precision`, and `recall` when
reapplied.
