# predict() maps NaN to the maximum probability instead of rejecting it

`predict` in `src/atomzero/calibrate.py` calls `_interpolate` directly on the
raw score. For `NaN` every comparison is false, so the function falls through
to `y_values[-1]` and returns maximum confidence; `+/-inf` are silently
clamped too. The rest of the module validates scores through `_as_score`,
which raises `ValueError("score must be finite: ...")` (used by
`fit_isotonic`, `metrics` and `load_csv`).

Validate the score through `_as_score` in `predict` before interpolating;
finite scores must interpolate exactly as before.
