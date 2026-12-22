# ModerationHead.score accepts invalid thresholds (NaN/out-of-range/bool/non-numeric)

In `src/atomzero/ml_safety.py`, `ModerationHead.score` passes the resolved threshold straight into `prob >= threshold`: NaN always refuses, threshold >1 silently never refuses, non-numeric leaks TypeError, booleans coerce; `HybridSafetyFilter` fails to fall back on invalid threshold.

`ModerationHead.score` must reject booleans, convert with `float()` inside a `(TypeError, ValueError, OverflowError)` guard raising `ValueError`, and require `math.isfinite(threshold)` with `0.0 <= threshold <= 1.0`, preserving valid thresholds and fallback behavior.
