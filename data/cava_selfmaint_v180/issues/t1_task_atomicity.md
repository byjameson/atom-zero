# predict accepts malformed isotonic mappings and leaks IndexError/KeyError

`predict` in `src/atomzero/calibrate.py` indexes `mapping["x_thresholds"]`
and `mapping["y_thresholds"]` without validation. Mismatched lengths or empty
mappings raise `IndexError`, missing keys raise `KeyError`, and unsorted or
non-monotonic thresholds silently interpolate nonsense; `metrics`,
`threshold_report` and `recommend_threshold` all delegate to `predict` and
inherit the behavior.

Validate the mapping shape in `predict`: it must be a dict with numeric
`x_thresholds` and `y_thresholds` of equal length >= 2, finite, sorted x,
non-decreasing y in 0..1; invalid mappings must raise `ValueError` while valid
mappings keep interpolating and clamping scores.
