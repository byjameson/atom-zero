# AnswerabilityGate non-finite thresholds clamp to 1.0/0.0

In `src/atomzero/answerability.py`, Explicit/env/profile thresholds of `nan`, `inf`, `-inf` (or strings) pass through finite conversion and clamp to `1.0`/`0.0` via `max(0.0, min(1.0, value))`; explicit `nan` with valid profile threshold 0.7 still becomes 1.0 instead of falling back to 0.7.

`AnswerabilityGate.__init__` must check `math.isfinite` on explicit/env threshold and profile fallback before clamping, raising inside existing fallback handling so non-finite values fall back to the profile threshold or 0.5 default.
