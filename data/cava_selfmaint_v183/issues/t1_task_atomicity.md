# threshold_report accepts mismatched/empty inputs and out-of-range thresholds

`threshold_report` in `src/atomzero/calibrate.py` converts scores and labels
but never validates their lengths or emptiness before zipping, so with a
supplied mapping mismatched lists silently truncate or empty inputs return
nonsense. It also accepts thresholds above 1, below 0, NaN/inf, and crashes
with TypeError on non-numeric strings; `recommend_threshold` inherits the
length/empty weakness through `threshold_report`.

Validate equal lengths and non-empty inputs in `threshold_report`, convert
the threshold with `float`, require it to be finite and in 0..1 (raising
`ValueError` otherwise), and keep valid reports unchanged.
